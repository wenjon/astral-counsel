from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# dots-studio/dots-3-note-preview:free was retired on OpenRouter (2026-11,
# 404 "no provider serves this model anymore"). The mandate is updated to the
# currently available free model that passed the full determinism/safety gate
# and the six-block report schema. This is an explicit mandate change, NOT a
# silent fallback: settings still refuses every model except this one.
MANDATED_OPENROUTER_MODEL = "liquid/lfm-3-1.7b:free"
MANDATED_OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# A wait has to be long enough for the model to answer and short enough that a
# request does not sit held while the client has already given up.
MIN_REQUEST_TIMEOUT_SECONDS = 0.01
MAX_REQUEST_TIMEOUT_SECONDS = 120.0


class Settings(BaseSettings):
    openrouter_api_key: str
    openrouter_base_url: str = MANDATED_OPENROUTER_BASE_URL
    openrouter_model: str = MANDATED_OPENROUTER_MODEL
    request_timeout_seconds: float = 45.0

    model_config = SettingsConfigDict(
        env_prefix="",
        env_file=None,
        extra="ignore",
    )

    @field_validator("openrouter_api_key")
    @classmethod
    def api_key_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("openrouter_api_key must not be blank")
        return value.strip()

    @field_validator("openrouter_base_url")
    @classmethod
    def base_url_must_be_openrouter(cls, value: str) -> str:
        # The key is sent to this host on every request, so the host is not a
        # free-setting: the service only ever talks to the OpenRouter API.
        cleaned = value.strip().rstrip("/")
        if cleaned != MANDATED_OPENROUTER_BASE_URL:
            raise ValueError(
                f"openrouter_base_url must be {MANDATED_OPENROUTER_BASE_URL}"
            )
        return cleaned

    @field_validator("openrouter_model")
    @classmethod
    def model_must_be_mandated(cls, value: str) -> str:
        if value != MANDATED_OPENROUTER_MODEL:
            raise ValueError(
                f"openrouter_model must be {MANDATED_OPENROUTER_MODEL}"
            )
        return value

    @field_validator("request_timeout_seconds")
    @classmethod
    def timeout_must_be_a_plausible_wait(cls, value: float) -> float:
        if not MIN_REQUEST_TIMEOUT_SECONDS <= value <= MAX_REQUEST_TIMEOUT_SECONDS:
            raise ValueError(
                "request_timeout_seconds must be between "
                f"{MIN_REQUEST_TIMEOUT_SECONDS} and {MAX_REQUEST_TIMEOUT_SECONDS} seconds"
            )
        return value
