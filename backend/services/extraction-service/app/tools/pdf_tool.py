from crewai.tools import BaseTool
from pydantic import BaseModel, Field
import httpx
import pdfplumber
import tempfile
import os
from pathlib import Path

class PDFExtractionInput(BaseModel):
    file_url: str = Field(..., description="URL of the uploaded PDF to extract from")

class PDFExtractionTool(BaseTool):
    name: str = "pdf_data_extractor"
    description: str = (
        "Downloads a PDF from a URL and extracts text and tables page by page, tagging each chunk with its page number."
    )
    args_schema: type[BaseModel] = PDFExtractionInput

    def _run(self, file_url: str) -> str:
        tmp_path = None
        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.get(file_url)
                response.raise_for_status()

            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                tmp.write(response.content)
                tmp_path = tmp.name

            extracted_pages = []
            with pdfplumber.open(tmp_path) as pdf:
                for page_num, page in enumerate(pdf.pages, start=1):
                    text = page.extract_text() or ""
                    tables = page.extract_tables()

                    page_data = {
                        "page_number": page_num,
                        "text": text.strip(),
                        "tables": tables if tables else [],
                    }
                    extracted_pages.append(page_data)

            if not extracted_pages:
                return f"ERROR: No extractable content found in PDF at {file_url}"

            output_lines = [f"Source: {file_url}", ""]
            for page in extracted_pages:
                output_lines.append(f"--- Page {page['page_number']} ---")
                output_lines.append(page["text"])
                if page["tables"]:
                    output_lines.append(f"[{len(page['tables'])} table(s) found on this page]")
                    for i, table in enumerate(page["tables"]):
                        output_lines.append(f"Table {i+1}: {table}")
                output_lines.append("")

            return "\n".join(output_lines)

        except httpx.HTTPStatusError as e:
            return f"ERROR: Failed to download PDF from {file_url}, status {e.response.status_code}"
        except Exception as e:
            return f"ERROR: PDF extraction failed for {file_url}: {str(e)}"
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)