from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    openrouter_api_key: str
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_model: str = "dots-studio/dots-3-note-preview:free"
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
