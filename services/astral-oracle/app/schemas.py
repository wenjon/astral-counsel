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

from app.chart_terms import (
    BODY_NAMES,
    MAJOR_ASPECT_ANGLES,
    MAJOR_ASPECT_NAMES,
    MAX_ASPECT_ORB,
    ZODIAC_SIGNS,
)
from app.policy import (
    MAX_PLACE_LABEL_CHARACTERS,
    MAX_REPORT_LIST_ITEMS,
    MAX_REQUEST_MESSAGE_CHARACTERS,
    MAX_RESPONSE_CHARACTERS,
    MAX_TIMEZONE_NAME_CHARACTERS,
    READING_TEXT_FIELDS,
    canonical_language_tag,
    is_valid_language_tag,
)


ASPECT_FIELDS = {"left", "right", "type", "orb"}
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


# The shape a JSON body carries is the shape this service reads. A number where a
# date was written, or a coordinate wrapped in quotes, would be coerced into
# something else - 0 into 1970-01-01, True into 1.0 - and a chart would then be
# cast for a birth nobody wrote down.
def _json_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("expected a JSON number")
    return value


def _json_text_or_nothing(value):
    # A body carries text; this service's own code already carries a date and a
    # time. What is refused is the JSON type that would be read as some other birth.
    if value is None or isinstance(value, (str, date, time)):
        return value
    raise ValueError("expected JSON text")


class ChartRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["full", "quick"]
    # A birth date and a birth time are written down as text. A JSON number in
    # their place would be read as some other birth, so it is refused.
    birth_date: date
    birth_time: time | None = None
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    # A zone name is opened as a file by the zone database, so its shape is
    # checked where the birth fields are read. A name that is blank, over-long,
    # or holds something a name cannot hold is refused as the birth field it is,
    # whatever its length.
    timezone: str

    @field_validator("latitude", "longitude", mode="before")
    @classmethod
    def coordinates_arrive_as_numbers(cls, value):
        return _json_number(value)

    @field_validator("birth_date", "birth_time", mode="before")
    @classmethod
    def birth_fields_arrive_as_text(cls, value):
        return _json_text_or_nothing(value)

    @model_validator(mode="after")
    def birth_time_carries_no_offset_of_its_own(self):
        # The timezone field is what says where the birth happened. A birth
        # time written with its own offset states that fact twice over, and the
        # local wall time this service would read is no longer the one written.
        if self.birth_time is not None and self.birth_time.tzinfo is not None:
            raise ValueError("birth_time must be a local time with no offset")
        return self

    @model_validator(mode="after")
    def full_mode_requires_birth_time(self):
        if self.mode == "full" and self.birth_time is None:
            raise ValueError("full mode requires birth_time")
        return self


class Placement(BaseModel):
    longitude: FiniteFloat = Field(ge=0.0, lt=360.0)
    sign: str
    degree_in_sign: FiniteFloat = Field(ge=0.0, lt=30.0)

    model_config = ConfigDict(extra="forbid")

    @field_validator("longitude", "degree_in_sign", mode="before")
    @classmethod
    def chart_facts_arrive_as_numbers(cls, value):
        # A chart this service computed carries numbers. A coordinate handed back
        # in quotes or as a truth value is a fact the caller invented, and it
        # would go into the next prompt as a different fact.
        return _json_number(value)

    @field_validator("sign")
    @classmethod
    def sign_must_be_known(cls, value: str) -> str:
        if value not in ZODIAC_SIGNS:
            raise ValueError("sign must be a known zodiac sign")
        return value

    @model_validator(mode="after")
    def sign_and_degree_follow_the_longitude(self):
        # A sign is the 30 degree slice of the wheel a longitude falls in, and
        # the degree inside it is what that slice leaves over. A placement whose
        # three numbers disagree with each other is not a fact anybody measured.
        if ZODIAC_SIGNS[int(self.longitude // 30)] != self.sign:
            raise ValueError("sign must be the slice its longitude falls in")
        if abs(self.degree_in_sign - (self.longitude % 30)) > 0.001:
            raise ValueError(
                "degree_in_sign must be the part of the sign it measures"
            )
        return self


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

    @field_validator("houses", mode="before")
    @classmethod
    def house_cusps_arrive_as_numbers(cls, value):
        if not isinstance(value, list):
            return value
        cusps = [_json_number(house) for house in value]
        for cusp in cusps:
            if not 0.0 <= cusp < 360.0:
                raise ValueError(
                    "house cusps must be degrees on the zodiac wheel"
                )
        return cusps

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
            orb = _json_number(aspect["orb"])
            if not -MAX_ASPECT_ORB <= orb <= MAX_ASPECT_ORB:
                raise ValueError("aspect orb must sit inside the aspect window")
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
            if aspect["left"] == aspect["right"]:
                raise ValueError("an aspect joins two different bodies")
            if (
                aspect["left"] not in self.placements
                or aspect["right"] not in self.placements
            ):
                raise ValueError(
                    "an aspect must join bodies this chart placed"
                )
            # The angle between the two bodies is what the chart measured,
            # and the orb is how far off the aspect's own angle it found it.
            # An aspect that does not match the two longitudes it names is a
            # relation nobody computed.
            raw_delta = abs(
                self.placements[aspect["left"]].longitude
                - self.placements[aspect["right"]].longitude
            )
            angle = min(raw_delta % 360, 360 - raw_delta % 360)
            target = MAJOR_ASPECT_ANGLES[aspect["type"]]
            if abs((angle - target) - aspect["orb"]) > 0.01:
                raise ValueError(
                    "aspect type and orb must agree with the bodies it joins"
                )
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
    # Undefined per-message keys are deliberately ignored: a client may echo
    # metadata back in its history, and the source-isolation gate reads only
    # role and content, so such keys are dropped here rather than turning a
    # normal turn into a 422.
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

    @field_validator("language", mode="before")
    @classmethod
    def language_arrives_as_text(cls, value):
        # A reply names its language in text. A number or a bundle of bytes
        # would be coerced into a string before any tag rule could read it, and
        # a tag built that way is not a language this service knows.
        if not isinstance(value, str):
            raise ValueError("language must be written as text")
        return value

    @field_validator("language")
    @classmethod
    def language_must_be_valid(cls, value: str) -> str:
        canonical = canonical_language_tag(value)
        if canonical is None:
            raise ValueError("language must be a valid language tag")
        return canonical
