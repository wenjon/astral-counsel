import asyncio
import math
import re
import time as time_module
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import timedelta

import httpx
from timezonefinder import TimezoneFinder

from app.policy import MAX_PLACE_LABEL_CHARACTERS, is_valid_timezone_name


NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
NOMINATIM_HEADERS = {
    "User-Agent": "LuckPlusOne-Astral/0.1 (https://luckplusone.cfifa.com)",
    "Accept": "application/json",
}
CACHE_TTL = timedelta(hours=24)
MAX_CACHE_ENTRIES = 128
# The number of candidates the lookup asks for and the number it hands back or
# caches. An upstream answer that ignores the limit cannot widen either.
MAX_CANDIDATE_RESULTS = 5
MIN_REQUEST_INTERVAL = 1.0
# The longest a caller may sit behind the shared interval before its lookup is
# refused as unavailable instead of queued without limit.
MAX_QUEUE_WAIT_SECONDS = 5.0

_clock = time_module.monotonic
_sleep = asyncio.sleep
_timezone_finder: TimezoneFinder | None = None


class GeocoderError(Exception):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class Place:
    display_name: str
    latitude: float
    longitude: float
    timezone: str


@dataclass(frozen=True)
class _CacheEntry:
    expires_at: float
    places: tuple[Place, ...]


@dataclass
class _RateState:
    last_request_at: float | None = None
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


_cache: OrderedDict[str, _CacheEntry] = OrderedDict()
_rate_state = _RateState()


def reset_geocoder_state() -> None:
    _cache.clear()
    global _rate_state
    _rate_state = _RateState()


async def resolve_city(
    query: str,
    client: httpx.AsyncClient | None = None,
) -> list[Place]:
    normalized_query, cache_key = _normalize_query(query)

    cached = _get_cached(cache_key)
    if cached is not None:
        return cached

    await _reserve_request_slot()
    owned_client = client is None
    active_client = client or httpx.AsyncClient(timeout=8.0)

    try:
        try:
            response = await active_client.get(
                NOMINATIM_URL,
                params={
                    "q": normalized_query,
                    "format": "jsonv2",
                    "limit": MAX_CANDIDATE_RESULTS,
                },
                headers=NOMINATIM_HEADERS,
            )
            response.raise_for_status()
        except httpx.HTTPError:
            raise GeocoderError("geocoder_unavailable") from None

        try:
            rows = response.json()
        except (TypeError, ValueError):
            raise GeocoderError("geocoder_invalid_response") from None

        if not isinstance(rows, list):
            raise GeocoderError("geocoder_invalid_response")
        if not rows:
            raise GeocoderError("city_not_found")

        try:
            # Only as many rows as were asked for are read at all, so an upstream
            # answer that ignores the limit cannot widen the cache or the response.
            places = tuple(_parse_place(row) for row in rows[:MAX_CANDIDATE_RESULTS])
        except (KeyError, TypeError, ValueError):
            raise GeocoderError("geocoder_invalid_response") from None

        _store_cached(cache_key, places)
        return list(places)
    finally:
        if owned_client:
            await active_client.aclose()


def _normalize_query(query: str) -> tuple[str, str]:
    if not isinstance(query, str):
        raise GeocoderError("invalid_city")

    normalized_query = " ".join(query.split())
    if not 2 <= len(normalized_query) <= 100:
        raise GeocoderError("invalid_city")
    return normalized_query, normalized_query.casefold()


def _get_cached(cache_key: str) -> list[Place] | None:
    entry = _cache.get(cache_key)
    if entry is None:
        return None
    if entry.expires_at <= _clock():
        _cache.pop(cache_key, None)
        return None

    _cache.move_to_end(cache_key)
    return list(entry.places)


def _store_cached(cache_key: str, places: tuple[Place, ...]) -> None:
    _cache[cache_key] = _CacheEntry(
        expires_at=_clock() + CACHE_TTL.total_seconds(),
        places=places,
    )
    _cache.move_to_end(cache_key)
    while len(_cache) > MAX_CACHE_ENTRIES:
        _cache.popitem(last=False)


async def _reserve_request_slot() -> None:
    # One interval is shared by every lookup, so a queue of requests each waits
    # a full step behind the last. A short wait is worth holding a client for; a
    # long one is refused as an unavailable lookup, and a refused request does
    # not push the schedule further out for everyone behind it.
    async with _rate_state.lock:
        now = _clock()
        if _rate_state.last_request_at is None:
            wait_seconds = 0.0
            request_at = now
        else:
            request_at = max(now, _rate_state.last_request_at + MIN_REQUEST_INTERVAL)
            wait_seconds = request_at - now
        if wait_seconds > MAX_QUEUE_WAIT_SECONDS:
            raise GeocoderError("geocoder_unavailable")
        _rate_state.last_request_at = request_at

    if wait_seconds > 0:
        await _sleep(wait_seconds)


# A coordinate is a JSON number, or the text a gazetteer writes for one. A JSON
# true is not a number, and the spellings only Python reads — an underscore inside
# a number, a number spelled as a word, two numbers in one field — are not what a
# gazetteer writes. This service publishes the coordinate it read and keeps it in a
# 24-hour cache, so a value read as a number here answers every later lookup of the
# name it came from. A chart request refuses the same value (schemas.py refuses
# “True into 1.0”); a lookup cannot be the place where it is accepted.
_COORDINATE_TEXT = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")


def _coordinate(value: object) -> float:
    if isinstance(value, bool):
        raise ValueError("coordinate is not a number")
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        written = _COORDINATE_TEXT.fullmatch(value.strip())
        if written is not None:
            return float(written.group(0))
    raise ValueError("coordinate is not a number")


def _parse_place(row: object) -> Place:
    if not isinstance(row, dict):
        raise TypeError("candidate must be an object")

    display_name = row["display_name"]
    if not isinstance(display_name, str) or not display_name.strip():
        raise ValueError("invalid display_name")

    label = display_name.strip()
    if len(label) > MAX_PLACE_LABEL_CHARACTERS:
        # An outside gazetteer writes this label and this service publishes it
        # back as it stands: cut to the length it publishes, closed with an
        # ellipsis. The cut may land inside a word, which is the price of a
        # published length a caller can rely on.
        label = label[: MAX_PLACE_LABEL_CHARACTERS - 1] + "\u2026"

    latitude = _coordinate(row["lat"])
    longitude = _coordinate(row["lon"])
    if (
        not math.isfinite(latitude)
        or not math.isfinite(longitude)
        or not -90 <= latitude <= 90
        or not -180 <= longitude <= 180
    ):
        raise ValueError("invalid coordinates")

    timezone_name = _timezone_at(latitude, longitude)
    if not timezone_name:
        raise ValueError("timezone not found")
    if not is_valid_timezone_name(timezone_name):
        # The name is derived here and published back as it stands, so a zone that
        # is too long, or that holds a space or a control character, is not a place
        # this service can chart. The lookup is refused where the zone appears,
        # before an answer is built and before any of it is cached.
        raise ValueError("timezone name is not a name")

    return Place(
        display_name=label,
        latitude=latitude,
        longitude=longitude,
        timezone=timezone_name,
    )


def _timezone_at(latitude: float, longitude: float) -> str | None:
    global _timezone_finder
    if _timezone_finder is None:
        _timezone_finder = TimezoneFinder()
    return _timezone_finder.timezone_at(lat=latitude, lng=longitude)
