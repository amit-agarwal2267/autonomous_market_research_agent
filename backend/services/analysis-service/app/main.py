from fastapi import FastAPI
from pydantic import BaseModel
from dotenv import load_dotenv
import os
import uvicorn
from .agent import AnalysisCrew

load_dotenv()

app = FastAPI(title="analysis-service")
ANALYSIS_SERVICE_PORT = int(os.getenv("ANALYSIS_SERVICE_PORT", 8002))

REQUIRED_INPUTS = {"topic", "industry", "extracted_data"}


class AnalysisRequest(BaseModel):
    topic: str
    industry: str = "general"
    extracted_data: str


class AnalysisResponse(BaseModel):
    status: str
    result: dict | list | str | None = None


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/analyze", response_model=AnalysisResponse)
async def run_analysis(req: AnalysisRequest):
    inputs = {
        "topic": req.topic,
        "industry": req.industry,
        "extracted_data": req.extracted_data,
    }

    missing = REQUIRED_INPUTS - inputs.keys()
    if missing:
        return AnalysisResponse(status="error", result=f"Missing inputs: {missing}")

    try:
        crew_result = AnalysisCrew().crew().kickoff(inputs=inputs)
        return AnalysisResponse(
            status="success",
            result={
                "trends": crew_result.tasks_output[0].raw,
                "gaps_and_contradictions": crew_result.tasks_output[1].raw,
            },
        )
    except Exception as e:
        return AnalysisResponse(status="error", result=str(e))


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=ANALYSIS_SERVICE_PORT, reload=True)