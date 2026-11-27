from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.chart import ChartError, compute_chart
from app.geocoder import GeocoderError, Place, resolve_city
from app.model import ModelClient, ModelError
from app.policy import (
    MODEL_RESPONSE_ERROR_CODE,
    latest_user_content,
    normalize_reading_payload,
    safety_guidance_for_text,
    safety_reading_payload,
    validate_conversation_content,
)
from app.prompts import PROMPT_CONVERSATION_WINDOW, build_messages
from app.schemas import (
    ChartRequest,
    ChartResult,
    ChatRequest,
    ChatResponse,
    GeocodeRequest,
    PlaceCandidate,
    ReadingRequest,
    ReadingResult,
)
from app.settings import (
    MAX_REQUEST_TIMEOUT_SECONDS,
    MANDATED_OPENROUTER_BASE_URL,
    MANDATED_OPENROUTER_MODEL,
    MIN_REQUEST_TIMEOUT_SECONDS,
    Settings,
)


ERROR_MESSAGES = {
    "invalid_request": "The request is invalid.",
    "invalid_city": "Please provide a valid city.",
    "city_not_found": "No matching city was found.",
    "geocoder_unavailable": "City lookup is temporarily unavailable.",
    "geocoder_invalid_response": "City lookup returned an unusable response.",
    "invalid_timezone": "The selected birth timezone is invalid.",
    "unsupported_birth_time": "That local birth time cannot be resolved safely.",
    "unsupported_chart": "The chart cannot be calculated for these inputs.",
    "model_quota": "The model quota is temporarily exhausted.",
    "model_unavailable": "The model is temporarily unavailable.",
    "model_timeout": "The model request timed out.",
    "model_request_failed": "The model rejected the request.",
    "invalid_model_response": "The model returned an unusable response.",
    "internal_error": "The service could not complete the request.",
    "not_found": "The requested endpoint was not found.",
    "method_not_allowed": "This endpoint does not accept that method.",
}

ERROR_STATUS = {
    "invalid_request": 422,
    "invalid_city": 422,
    "city_not_found": 404,
    "geocoder_unavailable": 503,
    "geocoder_invalid_response": 502,
    "invalid_timezone": 422,
    "unsupported_birth_time": 422,
    "unsupported_chart": 422,
    "model_quota": 429,
    "model_unavailable": 503,
    "model_timeout": 504,
    "model_request_failed": 502,
    "invalid_model_response": 502,
    "internal_error": 500,
    "not_found": 404,
    "method_not_allowed": 405,
}

# A route the client reached but cannot serve answers with the status FastAPI
# chose for it. Those two statuses are the only ones the app raises itself.
_HTTP_ERROR_CODES = {
    404: "not_found",
    405: "method_not_allowed",
}

# Whether the WordPress client should try again follows from the code alone, so
# no exception carries its own opinion about it. A request the upstream refused
# on its merits does not improve on a second attempt; a lookup or a reply that
# never arrived might.
RETRYABLE_ERROR_CODES = frozenset(
    {
        "geocoder_unavailable",
        "geocoder_invalid_response",
        "model_quota",
        "model_unavailable",
        "model_timeout",
        "invalid_model_response",
    }
)

_SETTING_PROBLEMS = {
    "openrouter_api_key": "OPENROUTER_API_KEY is required",
    "openrouter_base_url": (
        "OPENROUTER_BASE_URL cannot be changed: the Astral Oracle sends its key "
        f"only to {MANDATED_OPENROUTER_BASE_URL}"
    ),
    "openrouter_model": (
        "OPENROUTER_MODEL cannot be changed: the Astral Oracle runs "
        f"{MANDATED_OPENROUTER_MODEL} and has no model fallback"
    ),
    "request_timeout_seconds": (
        "REQUEST_TIMEOUT_SECONDS must be a number of seconds between "
        f"{MIN_REQUEST_TIMEOUT_SECONDS} and {MAX_REQUEST_TIMEOUT_SECONDS}"
    ),
}


@asynccontextmanager
async def lifespan(application: FastAPI):
    try:
        settings = Settings()
    except ValidationError as exc:
        raise RuntimeError(_startup_problem(exc)) from None

    application.state.settings = settings
    application.state.model_client = ModelClient(settings)
    yield


def _startup_problem(exc: ValidationError) -> str:
    """Name the setting that broke. A missing key, a swapped model, a moved API
    host and a bad timeout look the same from outside, and only one of them is
    fixed by adding a key."""
    fields = {
        ".".join(str(part) for part in problem.get("loc", ())).lower()
        for problem in exc.errors()
    }
    named = sorted(field for field in fields if field in _SETTING_PROBLEMS)
    if named:
        return "; ".join(_SETTING_PROBLEMS[field] for field in named)
    # A setting this module does not recognise is named by field only: the
    # validation message can carry the value the operator typed.
    return "Invalid service setting: " + ", ".join(sorted(fields))


app = FastAPI(
    title="LuckPlusOne Astral Oracle",
    version="0.1.0",
    lifespan=lifespan,
)


def get_model_client(request: Request) -> ModelClient:
    return request.app.state.model_client


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/geocode", response_model=list[PlaceCandidate])
async def geocode(payload: GeocodeRequest):
    places = await resolve_city(payload.query)
    return [_place_candidate(place) for place in places]


@app.post("/chart", response_model=ChartResult)
def chart(payload: ChartRequest):
    return compute_chart(payload)


@app.post("/chat", response_model=ChatResponse)
async def chat(
    payload: ChatRequest,
    model_client: ModelClient = Depends(get_model_client),
):
    conversation = [
        *(_message_dict(item) for item in payload.history),
        *(_message_dict(item) for item in payload.messages),
    ]
    user_text = _require_user_text(conversation)

    safety_guidance = safety_guidance_for_text(user_text)
    if safety_guidance is not None:
        return ChatResponse(content=safety_guidance)

    try:
        messages = build_messages(
            chart=payload.chart,
            history=conversation,
            output_kind="conversation",
        )
    except ValueError:
        raise ModelError("invalid_request", False) from None
    # The client owns the single repair attempt, so the reply it returns has
    # already passed the language, one-question, and non-deterministic checks.
    content = await model_client.chat(messages, user_text)
    if not isinstance(content, str):
        # A reply this service cannot hand to the WordPress client is a model
        # output problem, and is reported as one: retryable, not a server fault.
        raise ModelError(MODEL_RESPONSE_ERROR_CODE, True)
    # The reply is read once more here, in the same way a reading report is:
    # what leaves this service has to hold the framing promise on its own,
    # whatever the client upstream did or did not check.
    try:
        # What gets published is what the check read. The check measures the
        # text with its surrounding whitespace removed, so handing over the raw
        # reply would let trailing newlines carry it past the length the check
        # just accepted. The response model is built inside the same guard: a
        # reply whose text the schema cannot hold — a lone surrogate included —
        # is an unusable model output, not a service fault, and is reported as
        # one so the client keeps the retry the model fault grants it.
        validated_content = validate_conversation_content(content, user_text)
        reply = ChatResponse(content=validated_content)
    except (ValueError, ValidationError):
        raise ModelError(MODEL_RESPONSE_ERROR_CODE, True) from None
    return reply


@app.post("/reading", response_model=ReadingResult)
async def reading(
    payload: ReadingRequest,
    model_client: ModelClient = Depends(get_model_client),
):
    conversation = [
        *(_message_dict(item) for item in payload.history),
        *(_message_dict(item) for item in payload.messages),
    ]
    user_text = _require_user_text(conversation)

    safety = safety_guidance_for_text(user_text)
    if safety is not None:
        return ReadingResult(**safety_reading_payload(user_text))

    try:
        messages = build_messages(
            chart=payload.chart,
            history=conversation,
            output_kind="reading",
        )
    except ValueError:
        raise ModelError("invalid_request", False) from None
    result = await model_client.reading(messages)
    try:
        result = normalize_reading_payload(result, user_text)
        reading = ReadingResult(**result)
    except (ValueError, ValidationError):
        # A report the schema cannot carry is an unusable model output, and is
        # reported as one: retryable, and never a server error whose traceback
        # repeats the text the model produced.
        raise ModelError(MODEL_RESPONSE_ERROR_CODE, True) from None
    return reading


@app.exception_handler(GeocoderError)
async def geocoder_error(request: Request, exc: GeocoderError):
    # A lookup that could not reach the gazetteer, or answered with something
    # unusable, is the case the client should try again for; a city name the
    # lookup cannot use never improves on a retry.
    return _error_response(exc.code, retryable=_is_retryable(exc.code))


@app.exception_handler(ChartError)
async def chart_error(request: Request, exc: ChartError):
    return _error_response(exc.code, retryable=False)


@app.exception_handler(ModelError)
async def model_error(request: Request, exc: ModelError):
    return _error_response(exc.code, retryable=_is_retryable(exc.code))


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    return _error_response("invalid_request", retryable=False, status_code=422)


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    # A code names one status in ERROR_STATUS, so a route-level rejection carries
    # the code that belongs to the status it answers with. A status the service
    # does not publish keeps its own status and the generic request code.
    code = _HTTP_ERROR_CODES.get(exc.status_code, "invalid_request")
    return _error_response(
        code,
        retryable=False,
        status_code=exc.status_code,
    )


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    return _error_response("internal_error", retryable=False, status_code=500)


def _message_dict(message) -> dict[str, str]:
    return {"role": message.role, "content": message.content}


def _require_user_text(conversation: list[dict[str, str]]) -> str:
    """Return the latest user message this service will actually send to the model.

    `ChatRequest` requires a nonblank user message and `ReadingRequest`
    requires user language context, so reaching `None` here would be a defect
    in this module, not a bad client request, and is reported as an
    invalid_request (422) rather than as a retryable model failure.
    `PROMPT_CONVERSATION_WINDOW` is a whole legal session (twelve history
    entries plus twelve new ones), so the window carries everything a client is
    allowed to send and the second check cannot fire today: it is here so that a
    later change to the window cannot silently drop the user turn the reply is
    written for.
    """
    user_text = latest_user_content(conversation)
    if user_text is None:
        raise ModelError("invalid_request", False)
    if latest_user_content(conversation[-PROMPT_CONVERSATION_WINDOW:]) is None:
        raise ModelError("invalid_request", False)
    return user_text


def _place_candidate(place: Place) -> PlaceCandidate:
    return PlaceCandidate(
        display_name=place.display_name,
        latitude=place.latitude,
        longitude=place.longitude,
        timezone=place.timezone,
    )


def _is_retryable(code: str) -> bool:
    """Whether this failure is worth another attempt, decided by its code."""
    return code in RETRYABLE_ERROR_CODES


def _error_response(
    code: str,
    *,
    retryable: bool,
    status_code: int | None = None,
) -> JSONResponse:
    if code not in ERROR_MESSAGES:
        # A code this map does not know is a defect in the service, not a
        # condition the WordPress client was ever told about. Publish the
        # generic internal error instead of inventing a code on the way out.
        code = "internal_error"
        retryable = False
    return JSONResponse(
        status_code=status_code or ERROR_STATUS.get(code, 500),
        content={
            "code": code,
            "message": ERROR_MESSAGES[code],
            "retryable": retryable,
        },
    )
