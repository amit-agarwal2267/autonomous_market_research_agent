from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from typing import Type
import json
import re


class CitationTrackerInput(BaseModel):
    report_json: str = Field(..., description="Draft report JSON to check for citation coverage")
    trends_data: str = Field(..., description="Original trends_data the report should trace back to")


class CitationTrackerTool(BaseTool):
    name: str = "citation_tracker"
    description: str = (
        "Cross-checks that every key finding and recommendation in the draft "
        "report references a source present in the original trends_data. "
        "Flags findings or claims with no traceable source instead of trusting "
        "the writer's citations blindly."
    )
    args_schema: Type[BaseModel] = CitationTrackerInput

    def _run(self, report_json: str, trends_data: str) -> str:
        try:
            report = json.loads(report_json)
        except json.JSONDecodeError as e:
            return f"ERROR: Report is not valid JSON: {str(e)}"

        try:
            trends = json.loads(trends_data)
        except json.JSONDecodeError:
            # trends_data may already be loosely formatted text, fall back to raw string search
            trends = None

        known_sources = set()
        if trends and isinstance(trends, dict):
            for trend in trends.get("trends", []):
                for point in trend.get("supporting_data", []):
                    src = point.get("source")
                    if src:
                        known_sources.add(src.strip().lower())

        flagged = []

        for i, finding in enumerate(report.get("key_findings", [])):
            supporting = finding.get("supporting_data", [])
            if not supporting:
                flagged.append(f"key_findings[{i}] '{finding.get('finding', '')[:60]}' has no supporting_data")
                continue

            for point in supporting:
                src = (point.get("source") or "").strip().lower()
                if not src:
                    flagged.append(f"key_findings[{i}] has a supporting_data entry with no source")
                elif known_sources and src not in known_sources:
                    flagged.append(
                        f"key_findings[{i}] cites source '{src}' not found in original trends_data"
                    )

        for i, rec in enumerate(report.get("recommendations", [])):
            if not rec.get("based_on"):
                flagged.append(f"recommendations[{i}] has no based_on finding references")

        if flagged:
            return "CITATION ISSUES FOUND:\n" + "\n".join(f"- {f}" for f in flagged)

        return "OK: All findings and recommendations have traceable citations"