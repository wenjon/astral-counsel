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
    latest_user_content,
    normalize_reading_payload,
    safety_guidance_for_text,
    safety_reading_payload,
    validate_conversation_content,
)
from app.prompts import build_messages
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
from app.settings import Settings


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
    "invalid_model_json": "The model returned an invalid report.",
    "invalid_model_response": "The model returned an unusable response.",
    "internal_error": "The service could not complete the request.",
    "not_found": "The requested endpoint was not found.",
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
    "invalid_model_json": 502,
    "invalid_model_response": 502,
}


@asynccontextmanager
async def lifespan(application: FastAPI):
    try:
        settings = Settings()
    except ValidationError:
        raise RuntimeError("OPENROUTER_API_KEY is required") from None

    application.state.settings = settings
    application.state.model_client = ModelClient(settings)
    yield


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
    user_text = latest_user_content(conversation)
    if user_text is None:
        raise ModelError(MODEL_RESPONSE_ERROR_CODE, True)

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
    return ChatResponse(content=content)


@app.post("/reading", response_model=ReadingResult)
async def reading(
    payload: ReadingRequest,
    model_client: ModelClient = Depends(get_model_client),
):
    conversation = [
        *(_message_dict(item) for item in payload.history),
        *(_message_dict(item) for item in payload.messages),
    ]
    user_text = latest_user_content(conversation)
    if user_text is None:
        raise ModelError("invalid_model_response", True)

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
    except ValueError:
        raise ModelError("invalid_model_response", True) from None
    return ReadingResult(**result)


@app.exception_handler(GeocoderError)
@app.exception_handler(ChartError)
async def domain_input_error(request: Request, exc):
    return _error_response(exc.code, retryable=False)


@app.exception_handler(ModelError)
async def model_error(request: Request, exc: ModelError):
    return _error_response(exc.code, retryable=exc.retryable)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    return _error_response("invalid_request", retryable=False, status_code=422)


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    code = "not_found" if exc.status_code == 404 else "invalid_request"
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


def _place_candidate(place: Place) -> PlaceCandidate:
    return PlaceCandidate(
        display_name=place.display_name,
        latitude=place.latitude,
        longitude=place.longitude,
        timezone=place.timezone,
    )


def _error_response(
    code: str,
    *,
    retryable: bool,
    status_code: int | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code or ERROR_STATUS.get(code, 500),
        content={
            "code": code,
            "message": ERROR_MESSAGES.get(code, ERROR_MESSAGES["internal_error"]),
            "retryable": retryable,
        },
    )
