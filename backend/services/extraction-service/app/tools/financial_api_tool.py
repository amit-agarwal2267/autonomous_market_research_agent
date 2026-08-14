from crewai.tools import BaseTool
from pydantic import BaseModel, Field
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential
import os

class FinancialAPIInput(BaseModel):
    company_or_topic: str = Field(...)
    metrics: list[str] = Field(default_factory=list, description="e.g. ['revenue','valuation']")

class FinancialAPITool(BaseTool):
    name: str = "financial_data_api"
    description: str = (
        "Fetches financial/market metrics (revenue, valuation, funding, market share) for a company or market segment from an external API."
    )
    args_schema: type[BaseModel] = FinancialAPIInput

    def _run(self, company_or_topic: str, metrics: list[str]) -> str:
        try:
            data = self._fetch_with_retry(company_or_topic, metrics)
        except httpx.HTTPStatusError as e:
            return f"ERROR: Financial API returned status {e.response.status_code} for '{company_or_topic}'"
        except httpx.TimeoutException:
            return f"ERROR: Financial API request timed out for '{company_or_topic}'"
        except Exception as e:
            return f"ERROR: Financial API request failed for '{company_or_topic}': {str(e)}"

        if not data:
            return f"ERROR: No financial data found for '{company_or_topic}'"

        normalized = [
            {"metric": k, "value": v, "unit": "", "as_of_date": "", "source": "financial_data_api"}
            for k, v in data.items()
            if v is not None
        ]

        if not normalized:
            return f"ERROR: No usable metrics found for '{company_or_topic}'"

        return str({"company_or_topic": company_or_topic, "metrics": normalized})

    def _resolve_ticker(self, client: httpx.Client, query: str, api_key: str) -> str | None:
        resp = client.get(
            f"{os.environ.get('FINANCIAL_API_BASE_URL')}/search",
            params={"q": query, "token": api_key},
        )
        resp.raise_for_status()
        results = resp.json().get("result", [])
        return results[0]["symbol"] if results else None

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10), reraise=True)
    def _fetch_with_retry(self, company_or_topic: str, metrics: list[str]) -> dict:
        api_key = os.environ.get("FINANCIAL_API_KEY")
        base_url = os.environ.get("FINANCIAL_API_BASE_URL")

        with httpx.Client(timeout=15.0) as client:
            symbol = self._resolve_ticker(client, company_or_topic, api_key)
            if not symbol:
                return {}

            profile_resp = client.get(f"{base_url}/stock/profile2", params={"symbol": symbol, "token": api_key})
            profile_resp.raise_for_status()
            profile = profile_resp.json()

            financials_resp = client.get(f"{base_url}/stock/metric", params={"symbol": symbol, "metric": "all", "token": api_key})
            financials_resp.raise_for_status()
            financials = financials_resp.json().get("metric", {})

            return {**profile, **financials}