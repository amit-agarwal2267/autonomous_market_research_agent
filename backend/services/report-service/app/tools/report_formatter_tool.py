from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from typing import Type, ClassVar
import json


class ReportFormatterInput(BaseModel):
    report_json: str = Field(..., description="Raw JSON string of the compiled report to validate/format")


class ReportFormatterTool(BaseTool):
    name: str = "report_formatter"
    description: str = (
        "Validates that a draft report JSON matches the required schema "
        "(executive_summary, key_findings, competitive_landscape, "
        "risks_gaps_unresolved, recommendations) and returns a cleanly "
        "formatted version. Flags missing or malformed sections instead "
        "of silently accepting incomplete reports."
    )
    args_schema: Type[BaseModel] = ReportFormatterInput

    REQUIRED_KEYS: ClassVar[set] = {
        "executive_summary",
        "key_findings",
        "competitive_landscape",
        "risks_gaps_unresolved",
        "recommendations",
    }

    def _run(self, report_json: str) -> str:
        try:
            data = json.loads(report_json)
        except json.JSONDecodeError as e:
            return f"ERROR: Report is not valid JSON: {str(e)}"

        if not isinstance(data, dict):
            return "ERROR: Report JSON must be an object, not a list or primitive"

        missing = self.REQUIRED_KEYS - data.keys()
        if missing:
            return f"ERROR: Report is missing required section(s): {sorted(missing)}"

        # basic structural checks
        issues = []
        if not isinstance(data.get("key_findings"), list) or len(data["key_findings"]) == 0:
            issues.append("key_findings must be a non-empty list")

        for i, finding in enumerate(data.get("key_findings", [])):
            if "confidence" not in finding:
                issues.append(f"key_findings[{i}] missing 'confidence'")
            if not finding.get("supporting_data"):
                issues.append(f"key_findings[{i}] missing 'supporting_data'")

        if not isinstance(data.get("recommendations"), list):
            issues.append("recommendations must be a list")

        for i, rec in enumerate(data.get("recommendations", [])):
            if not rec.get("based_on"):
                issues.append(f"recommendations[{i}] missing 'based_on' finding references")

        if issues:
            return "ERROR: Report failed structural validation: " + "; ".join(issues)

        return json.dumps(data, indent=2)