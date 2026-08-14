from crewai.tools import BaseTool
from pydantic import BaseModel, Field
import re

class WebContentInput(BaseModel):
    scraped_items: list[dict] = Field(
        ...,
        description=(
            "List of scraped page objects, each with keys: 'url', 'text', 'title' (optional), 'scraped_at' (optional)"
        )
    )
    topic: str = Field(..., description="Research topic for extraction context")

class WebContentExtractionTool(BaseTool):
    name: str = "web_content_extractor"
    description: str = (
        "Takes raw scraped web page text (from web-intel-service) and prepares it for structured extraction, chunking long pages and tagging each chunk with its source URL for traceability."
    )
    args_schema: type[BaseModel] = WebContentInput

    def _run(self, scraped_items: list[dict], topic: str) -> str:
        if not scraped_items:
            return "ERROR: No scraped content provided."

        output_lines = [f"Topic: {topic}", ""]
        skipped = 0

        for item in scraped_items:
            url = item.get("url", "unkown")
            title = item.get("title", "")
            raw_text = item.get("text", "")

            cleaned = self._clean_text(raw_text)
            if len(cleaned) < 100:
                skipped += 1
                continue

            chunks = self._chunk_text(cleaned, self.MAX_CHUNK_CHARS)

            for i, chunk in enumerate(chunks):
                output_lines.append(f"--- Source: {url} | {title} | Chunk {i+1}/{len(chunks)} ---")
                output_lines.append(chunk)
                output_lines.append("")

        if skipped:
            output_lines.append(f"[{skipped} source(s) skipped due to insufficient content]")

        return "\n".join(output_lines)

    def _clean_text(self, text: str) -> str:
        text = re.sub(r"\s+", " ", text)
        text = re.sub(r"(Cookie Policy|Subscribe to our newsletter|Accept all cookies)", "", text, flags=re.IGNORECASE)
        return text.strip()

    def _chunk_text(self, text: str, max_chars: int) -> list[str]:
        if len(text) <= max_chars:
            return [text]

        chunks = []
        sentences = re.split(r"(?<=[.!?]) ", text)
        current = ""
        for sentence in sentences:
            if len(current) + len(sentence) > max_chars:
                chunks.append(current.strip())
                current = sentence
            else:
                current += " " + sentence
        if current:
            chunks.append(current.strip())
        return chunks