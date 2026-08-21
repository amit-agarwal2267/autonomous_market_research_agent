class AppError(Exception):
    """Base class for all application-specific errors."""
    def __init__(self, message: str, *, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ConfigError(AppError):
    """Raised when required configuration is missing or invalid."""


class LLMError(AppError):
    """Raised when the LLM call fails or returns an unusable response."""


class LLMRateLimitError(LLMError):
    """Raised on HTTP 429 — API key hit its rate limit. Retryable."""
    retryable = True


class LLMServiceUnavailableError(LLMError):
    """Raised on HTTP 503 — provider overloaded/down. Retryable."""
    retryable = True


class LLMTimeoutError(LLMError):
    """Raised when the LLM call times out. Retryable."""
    retryable = True