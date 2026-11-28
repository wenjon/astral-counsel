import asyncio
import traceback
from datetime import timedelta

import httpx
import pytest

import app.geocoder as geocoder
from app.geocoder import GeocoderError, resolve_city
from app.policy import MAX_PLACE_LABEL_CHARACTERS, MAX_TIMEZONE_NAME_CHARACTERS


class FakeResponse:
    def __init__(self, payload=None, *, status_error=None):
        self.payload = payload
        self.status_error = status_error

    def raise_for_status(self):
        if self.status_error is not None:
            raise self.status_error

    def json(self):
        if isinstance(self.payload, Exception):
            raise self.payload
        return self.payload


class FakeClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    async def get(self, url, *, params, headers):
        self.calls.append({"url": url, "params": params, "headers": headers})
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


@pytest.fixture(autouse=True)
def reset_geocoder_state():
    geocoder.reset_geocoder_state()
    yield
    geocoder.reset_geocoder_state()


def austin_rows():
    return [
        {
            "display_name": "Austin, Texas, USA",
            "lat": "30.2672",
            "lon": "-97.7431",
        },
        {
            "display_name": "Austin, Minnesota, USA",
            "lat": "43.6666",
            "lon": "-92.9746",
        },
    ]


@pytest.mark.asyncio
async def test_geocoder_returns_candidates_with_local_timezone():
    client = FakeClient([FakeResponse(austin_rows())])

    places = await resolve_city("Austin", client=client)

    assert len(places) == 2
    assert places[0].display_name == "Austin, Texas, USA"
    assert places[0].latitude == pytest.approx(30.2672)
    assert places[0].timezone == "America/Chicago"
    assert all(place.timezone for place in places)
    assert client.calls[0]["params"]["q"] == "Austin"


@pytest.mark.asyncio
async def test_geocoder_cache_normalizes_whitespace_and_case(monkeypatch):
    client = FakeClient([FakeResponse(austin_rows())])
    sleeps = []

    async def fake_sleep(seconds):
        sleeps.append(seconds)

    monkeypatch.setattr(geocoder, "_clock", lambda: 100.0)
    monkeypatch.setattr(geocoder, "_sleep", fake_sleep)

    first = await resolve_city(" Austin ", client=client)
    second = await resolve_city("  aUsTiN  ", client=client)

    assert first == second
    assert len(client.calls) == 1
    assert sleeps == []


@pytest.mark.asyncio
async def test_geocoder_cache_expiry_triggers_live_request(monkeypatch):
    client = FakeClient(
        [FakeResponse(austin_rows()), FakeResponse(austin_rows())]
    )
    now = [100.0]
    sleeps = []

    async def fake_sleep(seconds):
        sleeps.append(seconds)
        now[0] += seconds

    monkeypatch.setattr(geocoder, "_clock", lambda: now[0])
    monkeypatch.setattr(geocoder, "_sleep", fake_sleep)
    monkeypatch.setattr(geocoder, "CACHE_TTL", timedelta(seconds=1))

    await resolve_city("Austin", client=client)
    now[0] += 0.5
    await resolve_city("austin", client=client)
    now[0] += 0.5
    refreshed = await resolve_city("AUSTIN", client=client)

    assert refreshed
    assert len(client.calls) == 2
    assert sleeps == []


@pytest.mark.asyncio
async def test_geocoder_enforces_one_second_between_live_requests(monkeypatch):
    client = FakeClient(
        [FakeResponse(austin_rows()), FakeResponse(austin_rows())]
    )
    now = [100.0]
    sleeps = []

    async def fake_sleep(seconds):
        sleeps.append(seconds)
        now[0] += seconds

    monkeypatch.setattr(geocoder, "_clock", lambda: now[0])
    monkeypatch.setattr(geocoder, "_sleep", fake_sleep)

    await resolve_city("Austin", client=client)
    await resolve_city("Boston", client=client)

    assert len(client.calls) == 2
    assert sleeps == [1.0]


@pytest.mark.asyncio
async def test_geocoder_rejects_empty_result():
    client = FakeClient([FakeResponse([])])

    with pytest.raises(GeocoderError, match="^city_not_found$"):
        await resolve_city("No Such Place Xyz", client=client)


@pytest.mark.asyncio
@pytest.mark.parametrize("query", ["", " ", "x", "x" * 101])
async def test_geocoder_rejects_invalid_query_without_network(query):
    client = FakeClient([])

    with pytest.raises(GeocoderError, match="^invalid_city$"):
        await resolve_city(query, client=client)

    assert client.calls == []


@pytest.mark.asyncio
async def test_geocoder_network_error_does_not_expose_private_url():
    private_detail = "https://nominatim.example/private-details"
    client = FakeClient(
        [httpx.ConnectError(private_detail)]
    )

    with pytest.raises(GeocoderError, match="^geocoder_unavailable$") as caught:
        await resolve_city("Austin", client=client)

    _assert_sanitized_error(caught, private_detail)


@pytest.mark.asyncio
async def test_geocoder_http_error_does_not_expose_private_response_body():
    private_detail = "private response body"
    client = FakeClient(
        [FakeResponse(status_error=httpx.HTTPError(private_detail))]
    )

    with pytest.raises(GeocoderError, match="^geocoder_unavailable$") as caught:
        await resolve_city("Austin", client=client)

    _assert_sanitized_error(caught, private_detail)


@pytest.mark.asyncio
async def test_geocoder_malformed_json_does_not_expose_private_payload():
    private_detail = "private malformed payload"
    client = FakeClient([FakeResponse(ValueError(private_detail))])

    with pytest.raises(GeocoderError, match="^geocoder_invalid_response$") as caught:
        await resolve_city("Austin", client=client)

    _assert_sanitized_error(caught, private_detail)


@pytest.mark.asyncio
async def test_geocoder_malformed_candidate_does_not_expose_private_payload():
    private_detail = "private candidate payload"
    client = FakeClient(
        [
            FakeResponse(
                [
                    {
                        "display_name": "Austin",
                        "lat": private_detail,
                        "lon": "-97.7431",
                    }
                ]
            )
        ]
    )

    with pytest.raises(GeocoderError, match="^geocoder_invalid_response$") as caught:
        await resolve_city("Austin", client=client)

    _assert_sanitized_error(caught, private_detail)


def _assert_sanitized_error(caught, private_detail):
    assert str(caught.value) == caught.value.code
    assert caught.value.__cause__ is None
    assert caught.value.__suppress_context__ is True
    rendered = "".join(
        traceback.format_exception(
            type(caught.value),
            caught.value,
            caught.value.__traceback__,
        )
    )
    assert private_detail not in rendered


@pytest.mark.asyncio
async def test_a_lookup_queued_behind_the_interval_too_long_is_refused(monkeypatch):
    # One interval is shared by every lookup, so a line of requests each waits a
    # full step behind the last. A lookup that would sit there for minutes is
    # refused as an unavailable one instead of holding a client open, and the
    # refused request does not push the schedule further out for the others.
    client = FakeClient([FakeResponse(austin_rows()) for _ in range(12)])
    sleeps = []

    async def fake_sleep(seconds):
        sleeps.append(seconds)

    monkeypatch.setattr(geocoder, "_clock", lambda: 100.0)
    monkeypatch.setattr(geocoder, "_sleep", fake_sleep)

    served = 0
    refused = 0
    for index in range(8):
        try:
            await resolve_city(f"City {index}", client=client)
            served += 1
        except GeocoderError as error:
            assert error.code == "geocoder_unavailable"
            refused += 1

    assert served == 6
    assert refused == 2
    assert len(client.calls) == 6
    assert sleeps == [1.0, 2.0, 3.0, 4.0, 5.0]

def a_gazetteer_row(display_name):
    return {"display_name": display_name, "lat": "30.2672", "lon": "-97.7431"}


@pytest.mark.asyncio
async def test_an_outsized_gazetteer_label_is_cut_before_this_service_publishes_it():
    # A place label comes from an outside gazetteer and is published back as it
    # stands, so a label longer than this service publishes cannot be carried
    # whole into the answer or into the 24-hour cache behind it.
    label = "<script>alert(1)</script>" + "x" * 20000
    client = FakeClient([FakeResponse([a_gazetteer_row(label)])])

    places = await resolve_city("Austin", client=client)

    assert len(places) == 1
    assert len(places[0].display_name) <= MAX_PLACE_LABEL_CHARACTERS
    assert places[0].display_name.startswith("<script>alert(1)</script>")
    assert places[0].display_name.endswith("\u2026")


@pytest.mark.asyncio
async def test_a_gazetteer_label_this_service_publishes_is_left_alone():
    client = FakeClient([FakeResponse(austin_rows())])

    places = await resolve_city("Austin", client=client)

    assert [place.display_name for place in places] == [
        "Austin, Texas, USA",
        "Austin, Minnesota, USA",
    ]


@pytest.mark.asyncio
async def test_an_upstream_answer_with_more_rows_than_asked_is_cut_to_the_asked_count():
    # The lookup asks for five candidates. An upstream answer that ignores the
    # limit cannot widen the cache or the response the caller gets.
    rows = [
        {
            "display_name": f"Somewhere {index}, Testland",
            "lat": "30.2672",
            "lon": "-97.7431",
        }
        for index in range(300)
    ]
    client = FakeClient([FakeResponse(rows)])

    places = await resolve_city("Somewhere test", client=client)

    assert len(places) == geocoder.MAX_CANDIDATE_RESULTS
    assert places[0].display_name == "Somewhere 0, Testland"
    assert client.calls[0]["params"]["limit"] == geocoder.MAX_CANDIDATE_RESULTS


@pytest.mark.asyncio
async def test_the_cached_answer_is_the_cut_down_list_too():
    rows = [
        {
            "display_name": f"Another Place {index}, Testland",
            "lat": "30.2672",
            "lon": "-97.7431",
        }
        for index in range(60)
    ]
    client = FakeClient([FakeResponse(rows), FakeResponse(rows)])

    first = await resolve_city("Another test", client=client)
    second = await resolve_city("Another test", client=client)

    assert len(first) == geocoder.MAX_CANDIDATE_RESULTS
    assert len(second) == geocoder.MAX_CANDIDATE_RESULTS
    assert len(client.calls) == 1


# A time zone this service cannot name is not a place it can chart: the lookup
# is refused where the zone is produced, before the answer schema is built and
# before anything is cached.
def test_a_time_zone_name_longer_than_the_service_can_name_is_refused(monkeypatch):
    monkeypatch.setattr(geocoder, "_timezone_at", lambda lat, lng: "Z" * 300)
    client = FakeClient([FakeResponse(austin_rows())])

    with pytest.raises(GeocoderError) as caught:
        asyncio.run(resolve_city("Austin", client=client))

    assert caught.value.code == "geocoder_invalid_response"


def test_a_refused_time_zone_leaves_nothing_cached(monkeypatch):
    monkeypatch.setattr(geocoder, "_timezone_at", lambda lat, lng: "Z" * 300)
    first = FakeClient([FakeResponse(austin_rows())])
    with pytest.raises(GeocoderError):
        asyncio.run(resolve_city("Austin", client=first))

    monkeypatch.setattr(geocoder, "_timezone_at", lambda lat, lng: "America/Chicago")
    second = FakeClient([FakeResponse(austin_rows())])
    places = asyncio.run(resolve_city("Austin", client=second))

    assert len(second.calls) == 1
    assert places[0].timezone == "America/Chicago"


def test_a_time_zone_name_at_the_bound_is_kept(monkeypatch):
    monkeypatch.setattr(geocoder, "_timezone_at", lambda lat, lng: "Z" * MAX_TIMEZONE_NAME_CHARACTERS)
    client = FakeClient([FakeResponse(austin_rows())])

    places = asyncio.run(resolve_city("Austin", client=client))

    assert places[0].timezone == "Z" * MAX_TIMEZONE_NAME_CHARACTERS


def test_a_time_zone_name_that_is_not_a_name_is_refused(monkeypatch):
    monkeypatch.setattr(
        geocoder,
        "_timezone_at",
        lambda latitude, longitude: "America/Chicago\n\x08x",
    )
    client = FakeClient([FakeResponse(austin_rows())])

    with pytest.raises(GeocoderError) as caught:
        asyncio.run(resolve_city("Austin", client=client))

    assert caught.value.code == "geocoder_invalid_response"
    assert not geocoder._cache


def test_a_time_zone_name_made_of_blanks_is_refused(monkeypatch):
    monkeypatch.setattr(geocoder, "_timezone_at", lambda latitude, longitude: "   ")
    client = FakeClient([FakeResponse(austin_rows())])

    with pytest.raises(GeocoderError) as caught:
        asyncio.run(resolve_city("Austin", client=client))

    assert caught.value.code == "geocoder_invalid_response"


def test_a_time_zone_name_that_holds_only_a_name_is_accepted(monkeypatch):
    monkeypatch.setattr(
        geocoder,
        "_timezone_at",
        lambda latitude, longitude: "America/Chicago",
    )
    client = FakeClient([FakeResponse(austin_rows())])

    places = asyncio.run(resolve_city("Austin", client=client))

    assert places[0].timezone == "America/Chicago"


@pytest.mark.asyncio
async def test_a_label_cut_on_a_space_is_still_the_published_length():
    # The published form of a truncated label is MAX_PLACE_LABEL_CHARACTERS long
    # and closed with an ellipsis, whatever the name looks like at the cut.
    # below that length, so the cut goes on into the rest of the name.
    from app.geocoder import _parse_place

    for name in ["b" * 198 + " " + "c" * 60, "b" * 197 + "  " + "c" * 60]:
        place = _parse_place(a_gazetteer_row(name))

        assert len(place.display_name) == MAX_PLACE_LABEL_CHARACTERS, repr(name)
        assert place.display_name.endswith("\u2026"), repr(name[-6:])
        assert place.display_name.startswith("b" * 197), repr(name[:6])



def test_a_cut_label_is_a_piece_of_the_name_it_came_from():
    # Round 24: the refill that closed a label to its published length once
    # read a stretch of the name twice over, publishing a label that was no
    # piece of the gazetteer's own wording. The published label is the head of
    # the source name, not a splice of it.
    from app.geocoder import MAX_PLACE_LABEL_CHARACTERS, _parse_place

    for name in [
        "B" * 190 + " " * 9 + "X Y" + "Z" * 5,
        "b" * 198 + " " + "c" * 60,
        "Somewhere " + "x" * 180 + " " + "y" * 40,
    ]:
        label = _parse_place(a_gazetteer_row(name)).display_name
        source = name.strip()

        assert len(label) == MAX_PLACE_LABEL_CHARACTERS, repr(name[:6])
        assert label.endswith("\u2026"), repr(name[:6])
        assert label[:-1] == source[: MAX_PLACE_LABEL_CHARACTERS - 1], repr(
            name[:6]
        )
# Round 37: a coordinate is a JSON number, or the text a gazetteer writes for one. A
# JSON true is not a number, and the spellings only Python reads — an underscore inside
# a number, a number spelled as a word, two numbers in one field, a blank field — are
# not what a gazetteer writes. This service publishes the coordinate it read and keeps
# it in a 24-hour cache, so a place built on “true” would answer every later lookup of
# that name. A chart request refuses the same value (schemas.py refuses “True into
# 1.0”); a lookup cannot be the place where it is let through.
NOT_A_COORDINATE = [
    True,
    False,
    "1_0",
    "1__0",
    "1e1_0",
    "_10",
    "infinity",
    "-infinity",
    "inf",
    "nan",
    "NAN",
    "0x1e",
    "3 0.2672",
    "30.2672 43",
    "30.2672,43.6666",
    "30.2672d",
    "",
    "   ",
    None,
    [30.2672],
    {"value": 30.2672},
]


@pytest.mark.asyncio
@pytest.mark.parametrize("value", NOT_A_COORDINATE)
async def test_a_coordinate_that_is_not_a_number_is_not_a_place(value):
    row = {"display_name": "Austin, Texas, USA", "lat": value, "lon": "-97.7431"}
    client = FakeClient([FakeResponse([row])])

    with pytest.raises(GeocoderError) as caught:
        await resolve_city("Austin", client=client)

    assert caught.value.code == "geocoder_invalid_response", repr(value)
    assert not geocoder._cache, repr(value)


@pytest.mark.asyncio
@pytest.mark.parametrize("value", [True, "1_0", "nan", None])
async def test_a_longitude_that_is_not_a_number_is_not_a_place(value):
    row = {"display_name": "Austin, Texas, USA", "lat": "30.2672", "lon": value}
    client = FakeClient([FakeResponse([row])])

    with pytest.raises(GeocoderError) as caught:
        await resolve_city("Austin", client=client)

    assert caught.value.code == "geocoder_invalid_response", repr(value)
    assert not geocoder._cache, repr(value)


# What a gazetteer does write is kept: the text form, the text with the blanks a feed
# leaves around it, a JSON number, the exponent form, and a sign.
WRITTEN_COORDINATES = [
    ("30.2672", "-97.7431"),
    (" 30.2672 ", " -97.7431 "),
    ("+30.2672", "-97.7431"),
    ("30.2672", "-97.7431e0"),
    ("3.02672e1", "-9.77431e1"),
    ("30", "-97"),
    ("30.", "-97.7431"),
]


@pytest.mark.asyncio
@pytest.mark.parametrize("latitude, longitude", WRITTEN_COORDINATES)
async def test_a_coordinate_a_gazetteer_writes_is_a_place(latitude, longitude):
    row = {"display_name": "Austin, Texas, USA", "lat": latitude, "lon": longitude}
    client = FakeClient([FakeResponse([row])])

    places = await resolve_city("Austin", client=client)

    assert places[0].latitude == float(latitude), repr(latitude)
    assert places[0].longitude == float(longitude), repr(longitude)
    assert places[0].timezone == "America/Chicago"


@pytest.mark.asyncio
async def test_a_json_number_coordinate_is_a_place():
    row = {"display_name": "Austin, Texas, USA", "lat": 30.2672, "lon": -97.7431}
    client = FakeClient([FakeResponse([row])])

    places = await resolve_city("Austin", client=client)

    assert places[0].latitude == 30.2672
    assert places[0].longitude == -97.7431


def test_a_refused_coordinate_leaves_the_name_uncached():
    bad = {"display_name": "Austin, Texas, USA", "lat": True, "lon": "-97.7431"}
    first = FakeClient([FakeResponse([bad])])
    with pytest.raises(GeocoderError):
        asyncio.run(resolve_city("Austin", client=first))

    assert not geocoder._cache

    second = FakeClient([FakeResponse([a_gazetteer_row("Austin, Texas, USA")])])
    places = asyncio.run(resolve_city("Austin", client=second))

    assert len(second.calls) == 1
    assert places[0].latitude == 30.2672
    assert places[0].display_name == "Austin, Texas, USA"
