import time
import httpx
from typing import Optional, Sequence
from langchain_nvidia_ai_endpoints import ChatNVIDIA
from langchain_groq import ChatGroq
from langchain_openrouter import ChatOpenRouter
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, BaseMessage, AIMessage
from langchain_core.tools import BaseTool
from app.config import config
from app.errors.exceptions import (
    LLMError, LLMRateLimitError, LLMServiceUnavailableError, LLMTimeoutError
)
from app.logger import get_logger

logger = get_logger(__name__)

_clients: dict[str, object] = {}

MAX_AUTO_RETRIES = 5
BACKOFF_SECONDS = [1, 3, 5, 8, 13]


def get_client():
    global _client
    if config.LLM_PROVIDER in _clients:
        return _clients[config.LLM_PROVIDER]
    
    logger.debug("Initializing LLM client | provider=%s | model=%s", config.LLM_PROVIDER, config.LLM_MODEL)

    if config.LLM_PROVIDER == "nvidia":
        client = ChatNVIDIA(
            model=config.LLM_MODEL,
            api_key=config.LLM_API_KEY,
            temperature=config.LLM_TEMPERATURE,
            base_url=config.LLM_BASE_URL or None,
        )
    elif config.LLM_PROVIDER == "groq":
        client = ChatGroq(
            model=config.LLM_MODEL,
            temperature=config.LLM_TEMPERATURE,
        )
    elif config.LLM_PROVIDER == "openrouter":
        client = ChatOpenRouter(
            model=config.LLM_MODEL,
            temperature=config.LLM_TEMPERATURE,
        )
    elif config.LLM_PROVIDER == "google":
        client = ChatGoogleGenerativeAI(
            model=config.LLM_MODEL,
            temperature=config.LLM_TEMPERATURE,
        )
    elif config.LLM_PROVIDER == "openai":
            client = ChatOpenAI(
                model=config.LLM_MODEL,
                temperature=config.LLM_TEMPERATURE,
            )
    else:
        raise ValueError(f"Unknown LLM provider: {config.LLM_PROVIDER}")
    _clients[config.LLM_PROVIDER] = client
    return client


def _classify_http_error(e: Exception) -> LLMError:
    status_code = None

    if isinstance(e, httpx.HTTPStatusError):
        status_code = e.response.status_code
    else:
        status_code = getattr(e, "status_code", None)

    if status_code == 429:
        return LLMRateLimitError(
            "You've hit the API rate limit for your current plan. Please wait a moment and retry."
        )
    if status_code == 503:
        return LLMServiceUnavailableError(
            "The LLM service is temporarily overloaded or unavailable. Please retry shortly."
        )
    if isinstance(e, (httpx.TimeoutException, TimeoutError)):
        return LLMTimeoutError("The request to the LLM timed out. Please retry.")

    return LLMError(f"LLM call failed: {e}")


def call_llm(
    system_prompt: str = "",
    user_prompt: str = "",
    *,
    messages: Optional[Sequence[BaseMessage]] = None,
    tools: Optional[Sequence[BaseTool]] = None,
    json_mode: bool = False,
) -> str | AIMessage:
    """
    Flexible LLM caller.

    Modes:
    1. Simple mode: pass system_prompt + user_prompt → returns str
    2. Agent mode: pass messages (+ optional tools) → returns AIMessage
    """

    client = get_client()

    if messages is not None:
        final_messages = list(messages)
        if system_prompt:
            final_messages = [SystemMessage(content=system_prompt)] + final_messages
    else:
        effective_system = system_prompt
        if json_mode:
            effective_system += "\n\nRespond ONLY with valid JSON. No markdown, no prose, no code fences."

        final_messages = [
            SystemMessage(content=effective_system),
            HumanMessage(content=user_prompt),
        ]

    logger.debug(
        "LLM request | messages=%d | tools=%s | json_mode=%s",
        len(final_messages),
        bool(tools),
        json_mode,
    )

    last_error: LLMError | None = None

    for attempt in range(MAX_AUTO_RETRIES + 1):
        try:
            if tools:
                llm_with_tools = client.bind_tools(tools)
                response = llm_with_tools.invoke(final_messages)
            else:
                response = client.invoke(final_messages)

            if messages is None:
                content = response.content
                if not content or not str(content).strip():
                    raise LLMError("LLM returned an empty response.")
                logger.info("LLM call succeeded (simple mode)")
                return str(content).strip()

            logger.info("LLM call succeeded (agent mode)")
            return response

        except LLMError:
            raise
        except Exception as e:
            classified = _classify_http_error(e)
            last_error = classified

            if getattr(classified, "retryable", False) and attempt < MAX_AUTO_RETRIES:
                delay = BACKOFF_SECONDS[min(attempt, len(BACKOFF_SECONDS) - 1)]
                logger.warning(
                    "LLM call failed with retryable error (%s) — retrying in %ds (attempt %d/%d)",
                    type(classified).__name__, delay, attempt + 1, MAX_AUTO_RETRIES,
                )
                time.sleep(delay)
                continue

            logger.error("LLM call failed: %s", classified.message)
            raise classified from e

    raise last_error or LLMError("LLM call failed for an unknown reason.")