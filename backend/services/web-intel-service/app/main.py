from fastapi import FastAPI
from pydantic import BaseModel
from dotenv import load_dotenv
import os
import uvicorn
from .agent import WebIntelCrew

load_dotenv()

app = FastAPI(title="web-intel-service")
WEB_INTEL_SERVICE_PORT = int(os.getenv("WEB_INTEL_SERVICE_PORT", 8001))


class ResearchRequest(BaseModel):
    topic: str
    timeframe: str = "12 months"
    industry: str = "general"


class ResearchResponse(BaseModel):
    status: str
    result: dict | list | str | None = None


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/research", response_model=ResearchResponse)
async def run_research(req: ResearchRequest):
    try:
        crew_result = WebIntelCrew().crew().kickoff(inputs={
            "topic": req.topic,
            "timeframe": req.timeframe,
            "industry": req.industry,
        })
        return ResearchResponse(status="success", result=crew_result.raw)
    except Exception as e:
        return ResearchResponse(status="error", result=str(e))


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=WEB_INTEL_SERVICE_PORT, reload=True)