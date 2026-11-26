from datetime import date, time
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    FiniteFloat,
    field_validator,
    model_validator,
)
from typing_extensions import TypedDict

from app.chart_terms import BODY_NAMES, MAJOR_ASPECT_NAMES, ZODIAC_SIGNS
from app.policy import (
    MAX_PLACE_LABEL_CHARACTERS,
    MAX_REPORT_LIST_ITEMS,
    MAX_REQUEST_MESSAGE_CHARACTERS,
    MAX_RESPONSE_CHARACTERS,
    READING_TEXT_FIELDS,
    is_valid_language_tag,
)


ASPECT_FIELDS = {"left", "right", "type", "orb"}
# A birth timezone is an IANA name, and the longest one in use stays well under
# this. A longer string is a client filling the request rather than naming a zone.
MAX_TIMEZONE_NAME_CHARACTERS = 64
# Chart facts come from this service, so their shape is known here: twelve houses,
# the bodies and the rising point, and the aspects between them. /chat and /reading
# take a chart back from the caller, and every one of these entries goes into the
# next model prompt, so the shape is refused rather than serialized at length.
MAX_CHART_HOUSES = 12
MAX_CHART_PLACEMENTS = 12
MAX_CHART_ASPECTS = 64
# A language tag is a short name, not a paragraph. The tag rules below check its
# shape; this holds its length.
MAX_LANGUAGE_TAG_CHARACTERS = 32


class ChartRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["full", "quick"]
    birth_date: date
    birth_time: time | None = None
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    timezone: str = Field(min_length=1, max_length=MAX_TIMEZONE_NAME_CHARACTERS)

    @model_validator(mode="after")
    def full_mode_requires_birth_time(self):
        if self.mode == "full" and self.birth_time is None:
            raise ValueError("full mode requires birth_time")
        return self


class Placement(BaseModel):
    longitude: FiniteFloat
    sign: str
    degree_in_sign: FiniteFloat

    model_config = ConfigDict(extra="forbid")

    @field_validator("sign")
    @classmethod
    def sign_must_be_known(cls, value: str) -> str:
        if value not in ZODIAC_SIGNS:
            raise ValueError("sign must be a known zodiac sign")
        return value


class Aspect(TypedDict):
    left: str
    right: str
    type: str
    orb: FiniteFloat


class ChartResult(BaseModel):
    precision: Literal["exact", "approximate"]
    placements: dict[str, Placement] = Field(max_length=MAX_CHART_PLACEMENTS)
    rising: Placement | None
    houses: list[FiniteFloat] = Field(max_length=MAX_CHART_HOUSES)
    aspects: list[Aspect] = Field(max_length=MAX_CHART_ASPECTS)

    model_config = ConfigDict(extra="forbid")

    @field_validator("aspects", mode="before")
    @classmethod
    def aspects_use_exact_fact_schema(cls, value):
        if not isinstance(value, list):
            return value
        for aspect in value:
            if not isinstance(aspect, dict):
                continue
            if set(aspect) != ASPECT_FIELDS:
                raise ValueError(
                    "aspects must contain only left, right, type, and orb"
                )
        return value

    @model_validator(mode="after")
    def chart_facts_use_known_terms(self):
        unknown_bodies = set(self.placements) - set(BODY_NAMES)
        if unknown_bodies:
            raise ValueError("placements must use known body names")

        for aspect in self.aspects:
            if aspect["left"] not in BODY_NAMES:
                raise ValueError("aspect left must be a known body name")
            if aspect["right"] not in BODY_NAMES:
                raise ValueError("aspect right must be a known body name")
            if aspect["type"] not in MAJOR_ASPECT_NAMES:
                raise ValueError("aspect type must be a supported major aspect")
        return self


class GeocodeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=2, max_length=100)


class PlaceCandidate(BaseModel):
    # A label this service publishes straight from an outside gazetteer, so its
    # length is held to the number this service chose for it.
    display_name: str = Field(min_length=1, max_length=MAX_PLACE_LABEL_CHARACTERS)
    latitude: float
    longitude: float
    # The zone travels with the label, so it gets the same bound a time zone name
    # is held to everywhere else in this service.
    timezone: str = Field(min_length=1, max_length=MAX_TIMEZONE_NAME_CHARACTERS)


class ConversationMessage(BaseModel):
    role: Literal["user", "assistant"]
    # A message a client sends is read before it is answered, so it gets the longer
    # cap. What this service publishes stays under the shorter reply cap, which a
    # client can always send back as the history of the next turn.
    content: str = Field(min_length=1, max_length=MAX_REQUEST_MESSAGE_CHARACTERS)

    @field_validator("content", mode="before")
    @classmethod
    def content_must_not_be_blank(cls, value):
        if isinstance(value, str):
            value = value.strip()
            if not value:
                raise ValueError("message content must not be blank")
        return value


class ChatRequest(BaseModel):
    # A key this request does not define is a client that believes it sent
    # something it did not send, so it is refused instead of quietly dropped.
    model_config = ConfigDict(extra="forbid")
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
    model_config = ConfigDict(extra="forbid")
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
    # The published reply is the text the validation gate read, and the model
    # repeats the length here so no path can hand over something longer.
    content: str = Field(max_length=MAX_RESPONSE_CHARACTERS)


class ReadingResult(BaseModel):
    # Every field of a report is text this service publishes, so each one is held
    # to the reply length the service chose. A field without a bound could carry
    # more than a whole reply, and the total is checked field by field on the way
    # out.
    sky_signature: str = Field(max_length=MAX_RESPONSE_CHARACTERS)
    current_pattern: str = Field(max_length=MAX_RESPONSE_CHARACTERS)
    lessons_and_friction: str = Field(max_length=MAX_RESPONSE_CHARACTERS)
    favorable_timing: str = Field(max_length=MAX_RESPONSE_CHARACTERS)
    lucky_practices: list[str] = Field(max_length=MAX_REPORT_LIST_ITEMS)
    grounded_next_step: str = Field(max_length=MAX_RESPONSE_CHARACTERS)
    language: str = Field(max_length=MAX_LANGUAGE_TAG_CHARACTERS)
    disclaimer: str = Field(max_length=MAX_RESPONSE_CHARACTERS)

    model_config = ConfigDict(extra="forbid")

    @field_validator(*READING_TEXT_FIELDS, mode="before")
    @classmethod
    def text_fields_must_not_be_blank(cls, value):
        if isinstance(value, str):
            value = value.strip()
            if not value:
                raise ValueError("report text fields must not be blank")
        return value

    @field_validator("lucky_practices", mode="before")
    @classmethod
    def practices_must_not_be_blank(cls, value):
        if not isinstance(value, list) or not value:
            raise ValueError("lucky_practices must not be empty")
        normalized = []
        for practice in value:
            if not isinstance(practice, str) or not practice.strip():
                raise ValueError("lucky practices must not be blank")
            normalized.append(practice.strip())
        return normalized

    @field_validator("language")
    @classmethod
    def language_must_be_valid(cls, value: str) -> str:
        if not is_valid_language_tag(value):
            raise ValueError("language must be a valid language tag")
        return value
