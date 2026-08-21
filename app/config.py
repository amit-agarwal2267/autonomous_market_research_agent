import os
from dotenv import load_dotenv
from app.errors.exceptions import ConfigError

load_dotenv(override=True)


class Config:
    def __init__(self):
        self._overrides: dict[str, str] = {}

    def set(self, key: str, value: str) -> None:
        self._overrides[key] = value

    def clear(self, key: str | None = None) -> None:
        if key:
            self._overrides.pop(key, None)
        else:
            self._overrides.clear()

    def _get(self, key: str, default: str = "") -> str:
        if key in self._overrides:
            return self._overrides[key]
        return os.getenv(key, default)

    @property
    def ENV(self) -> str:
        return self._get("ENV", "development")

    @property
    def LOG_LEVEL(self) -> str:
        return self._get("LOG_LEVEL", "INFO").upper()

    @property
    def LLM_PROVIDER(self) -> str:
        key = self._get("LLM_PROVIDER")
        if not key:
            raise ConfigError("LLM_PROVIDER is not set")
        return key

    @property
    def LLM_API_KEY(self) -> str:
        key = self._get("LLM_API_KEY")
        if not key:
            raise ConfigError("LLM_API_KEY is not set")
        return key

    @property
    def LLM_MODEL(self) -> str:
        return self._get("LLM_MODEL", "gpt-4o-mini")

    @property
    def LLM_TEMPERATURE(self) -> float:
        return float(self._get("LLM_TEMPERATURE", "0.2"))

    @property
    def LLM_BASE_URL(self) -> str:
        return self._get("LLM_BASE_URL", "")

    @property
    def CRUSTAPI_KEY(self) -> str:
        key = self._get("CRUSTAPI_KEY")
        if not key:
            raise ConfigError("CRUSTAPI_KEY is not set")
        return key

    @property
    def EXA_API_KEY(self) -> str:
        key = self._get("EXA_API_KEY")
        if not key:
            raise ConfigError("EXA_API_KEY is not set")
        return key

    @property
    def SEC_IDENTITY(self) -> str:
        key = self._get("SEC_IDENTITY")
        if not key:
            raise ConfigError("SEC_IDENTITY is not set")
        return key

    @property
    def APIFY_API_TOKEN(self) -> str:
        key = self._get("APIFY_API_TOKEN")
        if not key:
            raise ConfigError("APIFY_API_TOKEN is not set")
        return key


config = Config()