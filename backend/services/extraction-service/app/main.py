from fastapi import FastAPI
from pydantic import BaseModel
from dotenv import load_dotenv
import os
import uvicorn
from .agent import DataExtractionCrew

load_dotenv()

app = FastAPI(title="extraction-service")
EXTRACTION_SERVICE_PORT = os.getenv("EXTRACTION_SERVICE_PORT", 8001)

class ExtractionRequest(BaseModel):
    topic: str
    document_paths: list[str] = []
    scraped_items: list[dict] = []
    company_or_topic: str | None = None

class ExtractionResponse(BaseModel):
    job_id: str
    status: str
    result: dict | None = None

# @app.post("/extract", response_model=ExtractionResponse)
# async def run_extraction(req: ExtractionRequest):

@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=EXTRACTION_SERVICE_PORT, reload=True)