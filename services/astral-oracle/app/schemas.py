from datetime import date, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ChartRequest(BaseModel):
    mode: Literal["full", "quick"]
    birth_date: date
    birth_time: time | None = None
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    timezone: str = Field(min_length=1)

    @model_validator(mode="after")
    def full_mode_requires_birth_time(self):
        if self.mode == "full" and self.birth_time is None:
            raise ValueError("full mode requires birth_time")
        return self


class Placement(BaseModel):
    longitude: float
    sign: str
    degree_in_sign: float


class ChartResult(BaseModel):
    precision: Literal["exact", "approximate"]
    placements: dict[str, Placement]
    rising: Placement | None
    houses: list[float]
    aspects: list[dict[str, str | float]]


class GeocodeRequest(BaseModel):
    query: str = Field(min_length=2, max_length=100)


class PlaceCandidate(BaseModel):
    display_name: str
    latitude: float
    longitude: float
    timezone: str


class ConversationMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=1200)


class ChatRequest(BaseModel):
    chart: ChartResult
    history: list[ConversationMessage] = Field(
        default_factory=list,
        max_length=12,
    )
    messages: list[ConversationMessage] = Field(min_length=1, max_length=12)

    @model_validator(mode="after")
    def latest_message_is_from_user(self):
        if self.messages[-1].role != "user":
            raise ValueError("latest message must be from the user")
        return self


class ReadingRequest(BaseModel):
    chart: ChartResult
    history: list[ConversationMessage] = Field(
        default_factory=list,
        max_length=12,
    )
    messages: list[ConversationMessage] = Field(
        default_factory=list,
        max_length=12,
    )

    @model_validator(mode="after")
    def requires_user_language_context(self):
        if not any(
            message.role == "user"
            for message in [*self.history, *self.messages]
        ):
            raise ValueError("reading requires a user message for language context")
        return self


class ChatResponse(BaseModel):
    content: str


class ReadingResult(BaseModel):
    sky_signature: str
    current_pattern: str
    lessons_and_friction: str
    favorable_timing: str
    lucky_practices: list[str]
    grounded_next_step: str
    language: str
    disclaimer: str

    model_config = ConfigDict(extra="forbid")
