from fastapi import FastAPI
from pydantic import BaseModel
from dotenv import load_dotenv
import os
import json
import uvicorn
from .agent import ReportCrew

load_dotenv()

app = FastAPI(title="report-service")
REPORT_SERVICE_PORT = int(os.getenv("REPORT_SERVICE_PORT", 8003))
MAX_REVISION_CYCLES = int(os.getenv("MAX_REVISION_CYCLES", 2))

REQUIRED_INPUTS = {"topic", "industry", "trends_data", "gaps_data"}


class ReportRequest(BaseModel):
    topic: str
    industry: str = "general"
    trends_data: str
    gaps_data: str


class ReportResponse(BaseModel):
    status: str
    result: dict | list | str | None = None
    revision_cycles: int = 0


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/generate-report", response_model=ReportResponse)
async def generate_report(req: ReportRequest):
    base_inputs = {
        "topic": req.topic,
        "industry": req.industry,
        "trends_data": req.trends_data,
        "gaps_data": req.gaps_data,
    }

    missing = REQUIRED_INPUTS - base_inputs.keys()
    if missing:
        return ReportResponse(status="error", result=f"Missing inputs: {missing}")

    revision_feedback = ""
    last_result = None

    try:
        for cycle in range(MAX_REVISION_CYCLES + 1):
            inputs = {**base_inputs, "revision_feedback": revision_feedback}
            crew_result = ReportCrew().crew().kickoff(inputs=inputs)

            draft_raw = crew_result.tasks_output[0].raw
            review_raw = crew_result.tasks_output[1].raw
            last_result = draft_raw

            try:
                review = json.loads(review_raw)
            except json.JSONDecodeError:
                return ReportResponse(
                    status="error",
                    result=f"QA review output was not valid JSON: {review_raw}",
                    revision_cycles=cycle,
                )

            if review.get("status") == "approved":
                return ReportResponse(
                    status="success",
                    result={"report": draft_raw, "review": review},
                    revision_cycles=cycle,
                )

            revision_feedback = json.dumps(review.get("revision_points", []))

        return ReportResponse(
            status="max_revisions_reached",
            result={"last_draft": last_result, "last_review": review},
            revision_cycles=MAX_REVISION_CYCLES,
        )

    except Exception as e:
        return ReportResponse(status="error", result=str(e))


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=REPORT_SERVICE_PORT, reload=True)