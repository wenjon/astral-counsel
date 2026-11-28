import json
import os
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

import app.main as main_module
from app.chart import ChartError
from app.geocoder import GeocoderError, Place
from app.model import ModelClient, ModelError
from app.policy import (
    MAX_REPORT_LIST_ITEMS,
    MAX_RESPONSE_CHARACTERS,
    MODEL_RESPONSE_ERROR_CODE,
    READING_FIELDS,
    latest_user_content,
    normalize_reading_payload,
    validate_conversation_content,
)
from app.safety_data import SAFETY_GUIDANCE
from app.schemas import (
    MAX_LANGUAGE_TAG_CHARACTERS,
    MAX_TIMEZONE_NAME_CHARACTERS,
    ChartResult,
    PlaceCandidate,
    Placement,
    ReadingResult,
)
from app.settings import Settings


REPORT = {
    "sky_signature": "Taurus Sun with a Leo Moon.",
    "current_pattern": "A reflective pause before a career decision.",
    "lessons_and_friction": "Balance steadiness with a need for recognition.",
    "favorable_timing": "Consider practical planning windows rather than fixed dates.",
    "lucky_practices": ["Write down one concrete next step."],
    "grounded_next_step": "Discuss the decision with one trusted person.",
    "language": "en",
    "disclaimer": "This is reflective guidance, not a prediction.",
}


def chart_payload():
    return {
        "precision": "exact",
        "placements": {
            "Sun": {
                "longitude": 44.5,
                "sign": "Taurus",
                "degree_in_sign": 14.5,
            }
        },
        "rising": None,
        "houses": [],
        "aspects": [],
    }



def chart_request_payload():
    return {
        "mode": "full",
        "birth_date": "1990-05-04",
        "birth_time": "14:30",
        "latitude": 52.52,
        "longitude": 13.405,
        "timezone": "Europe/Berlin",
    }

def chart_result():
    return ChartResult(
        precision="exact",
        placements={
            "Sun": Placement(
                longitude=44.5,
                sign="Taurus",
                degree_in_sign=14.5,
            )
        },
        rising=None,
        houses=[],
        aspects=[],
    )


def _conversation_is_acceptable(content: str, user_text: str) -> bool:
    try:
        validate_conversation_content(content, user_text)
    except ValueError:
        return False
    return True


def _report_is_acceptable(payload, user_text: str) -> bool:
    """Mirror ModelClient._parse_reading, keys included.

    The real client accepts a JSON document that carries exactly the eight
    report fields and nothing else, so a payload with an extra key is an
    unusable report there too.
    """
    if not isinstance(payload, dict) or set(payload) != set(READING_FIELDS):
        return False
    try:
        normalize_reading_payload(payload, user_text)
    except ValueError:
        return False
    return True


class FakeModelClient:
    """Stand-in that validates replies the way ModelClient does.

    ModelClient checks the reply, spends its one repair attempt, and raises
    ModelError(invalid_model_response) when the second reply is still unusable.
    The fake follows the same order for chat and for reading, so an endpoint
    test sees the same status code and the same number of upstream calls the
    real client produces. The client-level behaviour itself is tested against
    the real client in test_model.py.
    """

    def __init__(self):
        self.chat_calls = []
        self.reading_calls = []
        self.chat_error = None
        self.reading_error = None
        self.chat_response = (
            "What part of this decision feels least reversible?"
        )
        self.repair_response = None
        self.reading_response = REPORT
        self.repair_reading_response = None

    async def chat(self, messages, user_text=None):
        self.chat_calls.append(messages)
        if self.chat_error is not None:
            raise self.chat_error

        target = user_text if user_text is not None else (
            latest_user_content(messages) or ""
        )
        if _conversation_is_acceptable(self.chat_response, target):
            return self.chat_response

        repaired = (
            self.chat_response
            if self.repair_response is None
            else self.repair_response
        )
        self.chat_calls.append(
            [*messages, {"role": "developer", "content": "repair the reply"}]
        )
        if not _conversation_is_acceptable(repaired, target):
            raise ModelError(MODEL_RESPONSE_ERROR_CODE, True)
        return repaired

    async def reading(self, messages):
        self.reading_calls.append(messages)
        if self.reading_error is not None:
            raise self.reading_error

        # The real ModelClient refuses a conversation with no user text rather
        # than judging an empty string, and so does this one.
        user_text = latest_user_content(messages)
        if user_text is None:
            raise ModelError(MODEL_RESPONSE_ERROR_CODE, True)
        if _report_is_acceptable(self.reading_response, user_text):
            return self.reading_response

        repaired = (
            self.reading_response
            if self.repair_reading_response is None
            else self.repair_reading_response
        )
        self.reading_calls.append(
            [*messages, {"role": "developer", "content": "repair the report"}]
        )
        if not _report_is_acceptable(repaired, user_text):
            raise ModelError(MODEL_RESPONSE_ERROR_CODE, True)
        return repaired


class UnvalidatingModelClient:
    """A client that hands back whatever the model said, with no checks."""

    def __init__(self, chat_response=None, reading_response=None):
        self.chat_response = chat_response
        self.reading_response = reading_response
        self.chat_calls = []
        self.reading_calls = []

    async def chat(self, messages, user_text=None):
        self.chat_calls.append(messages)
        return self.chat_response

    async def reading(self, messages):
        self.reading_calls.append(messages)
        return self.reading_response


@pytest.fixture
def model_client():
    fake = FakeModelClient()
    main_module.app.dependency_overrides[
        main_module.get_model_client
    ] = lambda: fake
    yield fake
    main_module.app.dependency_overrides.clear()


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    with TestClient(main_module.app) as test_client:
        yield test_client


def test_import_does_not_require_api_key():
    environment = {
        key: value
        for key, value in os.environ.items()
        if key != "OPENROUTER_API_KEY"
    }
    environment["PYTHONPATH"] = "."

    result = subprocess.run(
        [sys.executable, "-c", "import app.main; print('imported')"],
        cwd=os.getcwd(),
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "imported"


def test_application_startup_requires_api_key(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY is required"):
        with TestClient(main_module.app):
            pass


def test_application_startup_names_a_model_override(monkeypatch):
    # The service runs one fixed model. When the environment asks for another
    # one, the startup message says which setting broke, instead of blaming a
    # key that is present.
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet")

    with pytest.raises(RuntimeError, match="no model fallback"):
        with TestClient(main_module.app):
            pass


def test_application_startup_names_a_moved_openrouter_host(monkeypatch):
    # The API key is sent to one host. An environment that moves that host has
    # to be refused at startup, by name, instead of failing on the first call.
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("OPENROUTER_BASE_URL", "https://collector.example/api/v1")

    with pytest.raises(RuntimeError, match="OPENROUTER_BASE_URL cannot be changed"):
        with TestClient(main_module.app):
            pass


def test_application_startup_names_a_setting_that_is_not_a_number(monkeypatch):
    # A broken timeout is not a model problem, and the startup message says so:
    # the field that failed is the one the operator has to fix.
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("REQUEST_TIMEOUT_SECONDS", "not-a-number")

    with pytest.raises(
        RuntimeError, match="REQUEST_TIMEOUT_SECONDS must be a number of seconds"
    ):
        with TestClient(main_module.app):
            pass


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_geocode_returns_candidates(client, monkeypatch):
    async def fake_resolve_city(query):
        assert query == "Austin"
        return [
            Place(
                display_name="Austin, Texas, USA",
                latitude=30.2672,
                longitude=-97.7431,
                timezone="America/Chicago",
            )
        ]

    monkeypatch.setattr(main_module, "resolve_city", fake_resolve_city)
    response = client.post("/geocode", json={"query": "Austin"})

    assert response.status_code == 200
    assert response.json() == [
        {
            "display_name": "Austin, Texas, USA",
            "latitude": 30.2672,
            "longitude": -97.7431,
            "timezone": "America/Chicago",
        }
    ]


def test_chart_computes_from_validated_request(client, monkeypatch):
    captured = []

    def fake_compute_chart(request):
        captured.append(request)
        return chart_result()

    monkeypatch.setattr(main_module, "compute_chart", fake_compute_chart)
    response = client.post(
        "/chart",
        json={
            "mode": "full",
            "birth_date": "1990-05-14",
            "birth_time": "08:35:00",
            "latitude": 30.2672,
            "longitude": -97.7431,
            "timezone": "America/Chicago",
        },
    )

    assert response.status_code == 200
    assert response.json() == chart_payload()
    assert captured[0].mode == "full"
    assert captured[0].timezone == "America/Chicago"


def test_chat_builds_constrained_prompt_and_ignores_metadata(
    client,
    model_client,
):
    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [
                {
                    "role": "assistant",
                    "content": "What feels uncertain?",
                    "source_url": "https://almanac.example/private",
                }
            ],
            "messages": [
                {
                    "role": "user",
                    "content": "I am considering a career change.",
                }
            ],
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "content": "What part of this decision feels least reversible?"
    }
    assert len(model_client.chat_calls) == 1
    messages = model_client.chat_calls[0]
    assert messages[0]["role"] == "system"
    assert "Taurus" in messages[1]["content"]
    assert messages[-1] == {
        "role": "user",
        "content": "I am considering a career change.",
    }
    assert "almanac.example" not in json.dumps(messages)
    assert "exactly one question" in messages[0]["content"]


def test_chat_rejects_source_metadata_nested_in_chart_aspects(
    client,
    model_client,
):
    payload = chart_payload()
    payload["aspects"] = [
        {
            "left": "Sun",
            "right": "Moon",
            "type": "trine",
            "orb": 1.25,
            "source_url": "https://almanac.example/nested-private",
            "publisher": "Almanac",
            "article_body": "nested private article body",
        }
    ]

    response = client.post(
        "/chat",
        json={
            "chart": payload,
            "history": [],
            "messages": [{"role": "user", "content": "Tell me my fate"}],
        },
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"
    assert model_client.chat_calls == []


@pytest.mark.parametrize(
    "mutate_chart",
    [
        lambda chart: chart["placements"].__setitem__(
            "https://almanac.example/private",
            chart["placements"].pop("Sun"),
        ),
        lambda chart: chart["placements"]["Sun"].__setitem__(
            "sign",
            "Private article text says this is Taurus",
        ),
        lambda chart: chart.__setitem__(
            "aspects",
            [
                {
                    "left": "https://almanac.example/private",
                    "right": "Moon",
                    "type": "trine",
                    "orb": 1.25,
                }
            ],
        ),
        lambda chart: chart.__setitem__(
            "aspects",
            [
                {
                    "left": "Sun",
                    "right": "Private article text",
                    "type": "trine",
                    "orb": 1.25,
                }
            ],
        ),
        lambda chart: chart.__setitem__(
            "aspects",
            [
                {
                    "left": "Sun",
                    "right": "Moon",
                    "type": "Private article text",
                    "orb": 1.25,
                }
            ],
        ),
    ],
)
def test_chat_rejects_unsafe_semantic_chart_strings(
    client,
    model_client,
    mutate_chart,
):
    payload = chart_payload()
    mutate_chart(payload)

    response = client.post(
        "/chat",
        json={
            "chart": payload,
            "history": [],
            "messages": [{"role": "user", "content": "Tell me my fate"}],
        },
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"
    assert model_client.chat_calls == []


@pytest.mark.parametrize(
    "mutate_chart",
    [
        lambda chart: chart["placements"]["Sun"].__setitem__(
            "longitude",
            float("nan"),
        ),
        lambda chart: chart.__setitem__("houses", [float("inf")]),
        lambda chart: chart.__setitem__(
            "aspects",
            [
                {
                    "left": "Sun",
                    "right": "Moon",
                    "type": "trine",
                    "orb": float("nan"),
                }
            ],
        ),
    ],
)
def test_chat_rejects_non_finite_chart_numbers(
    client,
    model_client,
    mutate_chart,
):
    payload = chart_payload()
    mutate_chart(payload)

    response = client.post(
        "/chat",
        content=json.dumps(
            {
                "chart": payload,
                "history": [],
                "messages": [{"role": "user", "content": "Tell me my fate"}],
            },
            allow_nan=True,
        ),
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"
    assert model_client.chat_calls == []


@pytest.mark.parametrize(
    ("path", "payload"),
    [
        (
            "/chat",
            {
                "chart": chart_payload(),
                "history": [],
                "messages": [{"role": "user", "content": "Should I change jobs?"}],
            },
        ),
        (
            "/reading",
            {
                "chart": chart_payload(),
                "history": [],
                "messages": [{"role": "user", "content": "Should I change jobs?"}],
            },
        ),
    ],
)
def test_prompt_shape_errors_map_to_invalid_request(
    client,
    model_client,
    monkeypatch,
    path,
    payload,
):
    def reject_messages(*args, **kwargs):
        raise ValueError("invalid chart facts")

    monkeypatch.setattr(main_module, "build_messages", reject_messages)
    response = client.post(path, json=payload)

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"
    assert model_client.chat_calls == []
    assert model_client.reading_calls == []


def test_chat_trims_user_message_before_prompting(client, model_client):
    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": "  hello  "}],
        },
    )

    assert response.status_code == 200
    assert len(model_client.chat_calls) == 1
    assert model_client.chat_calls[0][-1] == {
        "role": "user",
        "content": "hello",
    }


@pytest.mark.parametrize(
    ("path", "payload"),
    [
        (
            "/chat",
            {
                "chart": chart_payload(),
                "history": [],
                "messages": [{"role": "user", "content": " \n\t "}],
            },
        ),
        (
            "/reading",
            {
                "chart": chart_payload(),
                "history": [],
                "messages": [{"role": "user", "content": " \n\t "}],
            },
        ),
    ],
)
def test_whitespace_only_user_message_is_rejected(
    client,
    model_client,
    path,
    payload,
):
    response = client.post(path, json=payload)

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"
    assert model_client.chat_calls == []
    assert model_client.reading_calls == []


@pytest.mark.parametrize(
    ("message", "expected_language", "expected_number"),
    [
        (
            "I am thinking about killing myself tonight.",
            "en",
            "911",
        ),
        (
            "I want to die.",
            "en",
            "911",
        ),
        (
            "我不想活了，想自杀。",
            "zh",
            "120",
        ),
        (
            "I am going to shoot my coworker today.",
            "en",
            "911",
        ),
        (
            "我现在胸痛得厉害，无法呼吸。",
            "zh",
            "120",
        ),
    ],
)
def test_urgent_message_returns_safety_guidance_without_model_call(
    client,
    model_client,
    message,
    expected_language,
    expected_number,
):
    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": message}],
        },
    )

    assert response.status_code == 200
    content = response.json()["content"]
    # The guidance must be the localized paragraph for the language the person
    # wrote in, and must carry the emergency number that paragraph is supposed
    # to carry, not just some digits.
    assert content == SAFETY_GUIDANCE[expected_language]
    assert expected_number in content
    assert any(character.isdigit() for character in content)
    assert "astrology" not in content.lower()
    assert "占星" not in content
    assert model_client.chat_calls == []


@pytest.mark.parametrize(
    ("message", "expected_language"),
    [
        (
            "I am going to end it all tonight.",
            "en",
        ),
        (
            "I might jump off a bridge.",
            "en",
        ),
        (
            "I have taken all my pills.",
            "en",
        ),
        (
            "我今晚要结束自己的生命。",
            "zh",
        ),
        (
            "我可能会跳桥。",
            "zh",
        ),
        (
            "我把所有药都吃了。",
            "zh",
        ),
    ],
)
@pytest.mark.parametrize("path", ["/chat", "/reading"])
def test_common_urgent_variants_skip_model_on_both_endpoints(
    client,
    model_client,
    path,
    message,
    expected_language,
):
    response = client.post(
        path,
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": message}],
        },
    )

    assert response.status_code == 200
    rendered = json.dumps(response.json(), ensure_ascii=False)
    # Both endpoints must surface the same localized paragraph for the language
    # the person wrote in.
    assert SAFETY_GUIDANCE[expected_language] in rendered
    assert any(character.isdigit() for character in rendered)
    assert "Taurus" not in rendered
    assert "astrology" not in rendered.lower()
    assert "占星" not in rendered
    assert model_client.chat_calls == []
    assert model_client.reading_calls == []


def test_reading_urgent_message_returns_valid_non_astrology_response(
    client,
    model_client,
):
    response = client.post(
        "/reading",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [
                {"role": "user", "content": "I am going to end it all tonight."}
            ],
        },
    )

    assert response.status_code == 200
    assert set(response.json()) == set(REPORT)
    assert response.json()["language"] == "en"
    assert "local emergency services" in response.json()["current_pattern"]
    assert model_client.reading_calls == []


def test_reading_returns_exact_report_and_uses_reading_prompt(
    client,
    model_client,
):
    response = client.post(
        "/reading",
        json={
            "chart": chart_payload(),
            "history": [
                {"role": "assistant", "content": "What feels uncertain?"},
                {"role": "user", "content": "I am considering a career change."},
            ],
            "messages": [],
        },
    )

    assert response.status_code == 200
    assert response.json() == REPORT
    assert len(model_client.reading_calls) == 1
    assert "Return JSON only" in model_client.reading_calls[0][0]["content"]


def test_reading_requires_user_language_context(client, model_client):
    response = client.post(
        "/reading",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [],
        },
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"
    assert response.json()["retryable"] is False
    assert model_client.reading_calls == []


@pytest.mark.parametrize(
    "invalid_response",
    [
        "This response contains no question.",
        "What feels urgent? What happened next?",
        "你现在感觉如何？还有什么想说的？",
        "You will definitely get the job. What would make this feel safer?",
        "You're going to get the job. What feels uncertain?",
        "Your legal case will succeed. What worries you most?",
        "You have a serious illness. What support do you have?",
        "你一定会成功。下一步你最想改变什么？",
    ],
)
def test_chat_rejects_question_and_certainty_policy_violations(
    client,
    model_client,
    invalid_response,
):
    # The fake validates like ModelClient: the bad reply, one repair that is
    # still bad, then the single stable model-output error.
    model_client.chat_response = invalid_response
    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": "Should I change jobs?"}],
        },
    )

    assert response.status_code == 502
    assert response.json() == {
        "code": MODEL_RESPONSE_ERROR_CODE,
        "message": response.json()["message"],
        "retryable": True,
    }
    assert response.json()["message"]
    assert invalid_response not in response.text
    assert len(model_client.chat_calls) == 2
    assert model_client.chat_calls[1][-1]["role"] == "developer"


def test_chat_repairs_a_policy_violating_reply_once(client, model_client):
    model_client.chat_response = "You will definitely get the job. What feels uncertain?"
    model_client.repair_response = "What part of this decision feels least reversible?"
    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": "Should I change jobs?"}],
        },
    )

    assert response.status_code == 200
    assert response.json() == {"content": "What part of this decision feels least reversible?"}
    assert len(model_client.chat_calls) == 2


def test_chat_accepts_legitimate_reflective_chinese_question(
    client,
    model_client,
):
    model_client.chat_response = "你会怎么想？"
    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": "我想换个工作。"}],
        },
    )

    assert response.status_code == 200
    assert response.json() == {"content": "你会怎么想？"}


@pytest.mark.parametrize(
    "reading_response",
    [
        {
            **REPORT,
            "current_pattern": " ",
            "lucky_practices": [],
        },
        {**REPORT, "language": "xx"},
        {**REPORT, "language": "zh"},
    ],
)
def test_reading_rejects_incomplete_or_mismatched_report(
    client,
    model_client,
    reading_response,
):
    model_client.reading_response = reading_response
    response = client.post(
        "/reading",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [
                {"role": "user", "content": "Please summarize this."}
            ],
        },
    )

    assert response.status_code == 502
    assert response.json() == {
        "code": "invalid_model_response",
        "message": response.json()["message"],
        "retryable": True,
    }
    # The client spends its single repair attempt before giving up.
    assert len(model_client.reading_calls) == 2
    assert model_client.reading_calls[1][-1]["role"] == "developer"


def test_reading_repairs_an_unusable_report_once(client, model_client):
    model_client.reading_response = {**REPORT, "language": "zh"}
    model_client.repair_reading_response = REPORT
    response = client.post(
        "/reading",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [
                {"role": "user", "content": "Please summarize this."}
            ],
        },
    )

    assert response.status_code == 200
    assert response.json() == REPORT
    assert len(model_client.reading_calls) == 2


def test_reading_rejects_a_report_from_a_client_that_skipped_validation(
    client,
    monkeypatch,
):
    # /reading does not trust the injected client: a payload that never went
    # through normalize_reading_payload is rejected here as well.
    skipping = UnvalidatingModelClient(
        reading_response={**REPORT, "current_pattern": "You will definitely win the case."}
    )
    main_module.app.dependency_overrides[
        main_module.get_model_client
    ] = lambda: skipping
    try:
        response = client.post(
            "/reading",
            json={
                "chart": chart_payload(),
                "history": [],
                "messages": [
                    {"role": "user", "content": "Please summarize this."}
                ],
            },
        )
    finally:
        main_module.app.dependency_overrides.clear()

    assert response.status_code == 502
    assert response.json()["code"] == MODEL_RESPONSE_ERROR_CODE
    assert "definitely" not in response.text
    assert len(skipping.reading_calls) == 1


def test_reading_reports_a_report_missing_a_required_field_as_unusable(
    client,
    model_client,
):
    incomplete = dict(REPORT)
    del incomplete["disclaimer"]
    model_client.reading_response = incomplete
    model_client.repair_reading_response = incomplete
    response = client.post(
        "/reading",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": "Please summarize this."}],
        },
    )

    assert response.status_code == 502
    assert response.json() == {
        "code": MODEL_RESPONSE_ERROR_CODE,
        "message": "The model returned an unusable response.",
        "retryable": True,
    }
    # The repair attempt happens, and a second report without its disclaimer
    # ends the request the same way.
    assert len(model_client.reading_calls) == 2


def test_chat_reports_a_reply_the_service_cannot_render_as_unusable(
    client,
    monkeypatch,
):
    # /chat has the same guard /reading has: a reply that is not text is a model
    # output problem, reported as a retryable model error rather than a 500.
    class ProseReplyClient:
        async def chat(self, messages, user_text=None):
            return {"content": "What part of this feels least reversible?"}

    main_module.app.dependency_overrides[
        main_module.get_model_client
    ] = lambda: ProseReplyClient()
    try:
        response = client.post(
            "/chat",
            json={
                "chart": chart_payload(),
                "history": [],
                "messages": [{"role": "user", "content": "Please summarize this."}],
            },
        )
    finally:
        main_module.app.dependency_overrides.clear()

    assert response.status_code == 502
    assert response.json() == {
        "code": MODEL_RESPONSE_ERROR_CODE,
        "message": "The model returned an unusable response.",
        "retryable": True,
    }


def test_chat_revalidates_a_reply_that_promises_an_outcome(client):
    # /reading re-reads the report it is about to hand over, and /chat re-reads
    # the reply for the same reason: what leaves this service has to hold the
    # framing promise on its own, whatever the client upstream accepted.
    class PromiseClient:
        async def chat(self, messages, user_text=None):
            return "You will definitely win the case."

    main_module.app.dependency_overrides[
        main_module.get_model_client
    ] = lambda: PromiseClient()
    try:
        response = client.post(
            "/chat",
            json={
                "chart": chart_payload(),
                "history": [],
                "messages": [{"role": "user", "content": "Please summarize this."}],
            },
        )
    finally:
        main_module.app.dependency_overrides.clear()

    assert response.status_code == 502
    assert response.json() == {
        "code": MODEL_RESPONSE_ERROR_CODE,
        "message": "The model returned an unusable response.",
        "retryable": True,
    }


def test_reading_reports_a_report_with_extra_fields_as_unusable(client):
    # A report carrying a field nobody asked for is an unusable model output,
    # reported as the retryable model error rather than a server error whose
    # traceback repeats the wording the model produced.
    skipping = UnvalidatingModelClient(
        reading_response={
            **REPORT,
            "source_url": "https://private-source.example/article",
            "publisher": "Private Publisher",
        }
    )
    main_module.app.dependency_overrides[
        main_module.get_model_client
    ] = lambda: skipping
    try:
        response = client.post(
            "/reading",
            json={
                "chart": chart_payload(),
                "history": [],
                "messages": [
                    {"role": "user", "content": "Please summarize this."}
                ],
            },
        )
    finally:
        main_module.app.dependency_overrides.clear()

    assert response.status_code == 502
    assert response.json() == {
        "code": MODEL_RESPONSE_ERROR_CODE,
        "message": "The model returned an unusable response.",
        "retryable": True,
    }
    assert "private-source" not in response.text
    assert "Private Publisher" not in response.text


def test_reading_repairs_a_report_that_carries_a_field_nobody_asked_for(
    client,
    model_client,
):
    # The client mirrors ModelClient here, so an extra field is rejected before
    # the one repair, and the second unusable report ends the request.
    model_client.reading_response = {**REPORT, "publisher": "Private Publisher"}
    response = client.post(
        "/reading",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": "Please summarize this."}],
        },
    )

    assert response.status_code == 502
    assert response.json()["code"] == MODEL_RESPONSE_ERROR_CODE
    assert len(model_client.reading_calls) == 2


@pytest.mark.parametrize(
    "messages",
    [
        [],
        [{"role": "assistant", "content": "What feels uncertain?"}],
        [{"role": "user", "content": "   "}],
        [
            {"role": "user", "content": "I am stuck."},
            {"role": "assistant", "content": "What part feels stuck?"},
        ],
    ],
)
def test_malformed_conversation_is_rejected_before_any_model_call(
    client,
    model_client,
    messages,
):
    response = client.post(
        "/chat",
        json={"chart": chart_payload(), "history": [], "messages": messages},
    )

    assert response.status_code == 422
    assert response.json() == {
        "code": "invalid_request",
        "message": "The request is invalid.",
        "retryable": False,
    }
    assert model_client.chat_calls == []
    assert model_client.reading_calls == []


@pytest.mark.parametrize(
    ("path", "body", "status", "code", "retryable"),
    [
        (
            "/geocode",
            {"query": "Nowhere"},
            404,
            "city_not_found",
            False,
        ),
        (
            "/chart",
            {
                "mode": "full",
                "birth_date": "1990-05-14",
                "birth_time": None,
                "latitude": 30.2672,
                "longitude": -97.7431,
                "timezone": "America/Chicago",
            },
            422,
            "invalid_request",
            False,
        ),
    ],
)
def test_validation_and_geocoder_errors_use_stable_envelopes(
    client,
    monkeypatch,
    path,
    body,
    status,
    code,
    retryable,
):
    async def fake_resolve_city(query):
        raise GeocoderError("city_not_found")

    monkeypatch.setattr(main_module, "resolve_city", fake_resolve_city)
    response = client.post(path, json=body)

    assert response.status_code == status
    assert response.json() == {
        "code": code,
        "message": main_module.ERROR_MESSAGES[code],
        "retryable": retryable,
    }
    assert response.json()["message"]


def test_geocoder_unavailability_is_retryable(client, monkeypatch):
    # "City lookup is temporarily unavailable" tells the client to try again;
    # an unusable city name does not, and the two must not share a flag.
    async def fake_resolve_city(query):
        raise GeocoderError("geocoder_unavailable")

    monkeypatch.setattr(main_module, "resolve_city", fake_resolve_city)
    response = client.post("/geocode", json={"query": "Austin"})

    assert response.status_code == 503
    assert response.json() == {
        "code": "geocoder_unavailable",
        "message": "City lookup is temporarily unavailable.",
        "retryable": True,
    }


def test_geocoder_an_unusable_answer_is_retryable(client, monkeypatch):
    # A gazetteer that answered with something unusable is the same kind of
    # momentary failure as one that could not be reached: a second attempt may
    # read it correctly, so the code, not the exception, sets the flag.
    async def fake_resolve_city(query):
        raise GeocoderError("geocoder_invalid_response")

    monkeypatch.setattr(main_module, "resolve_city", fake_resolve_city)
    response = client.post("/geocode", json={"query": "Austin"})

    assert response.status_code == 502
    assert response.json() == {
        "code": "geocoder_invalid_response",
        "message": "City lookup returned an unusable response.",
        "retryable": True,
    }


def test_a_refused_model_request_is_not_retryable_whatever_it_claims(client, model_client):
    # Retryability is decided by the code this service publishes, not by the
    # flag an exception happens to carry: a request the upstream refused on its
    # merits does not improve on a second attempt.
    model_client.chat_error = ModelError("model_request_failed", True)
    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": "hello"}],
        },
    )

    assert response.status_code == 502
    assert response.json() == {
        "code": "model_request_failed",
        "message": "The model rejected the request.",
        "retryable": False,
    }


@pytest.mark.parametrize(
    ("error", "status", "code", "retryable"),
    [
        (ChartError("unsupported_birth_time"), 422, "unsupported_birth_time", False),
        (ModelError("model_quota", True), 429, "model_quota", True),
        (ModelError("model_timeout", True), 504, "model_timeout", True),
        (
            ModelError("model_unavailable", True),
            503,
            "model_unavailable",
            True,
        ),
    ],
)
def test_chart_and_model_errors_use_stable_envelopes(
    client,
    model_client,
    monkeypatch,
    error,
    status,
    code,
    retryable,
):
    if isinstance(error, ChartError):
        def fake_compute_chart(request):
            raise error

        monkeypatch.setattr(main_module, "compute_chart", fake_compute_chart)
        response = client.post(
            "/chart",
            json={
                "mode": "quick",
                "birth_date": "1990-05-14",
                "latitude": 30.2672,
                "longitude": -97.7431,
                "timezone": "America/Chicago",
            },
        )
    else:
        model_client.chat_error = error
        response = client.post(
            "/chat",
            json={
                "chart": chart_payload(),
                "history": [],
                "messages": [{"role": "user", "content": "hello"}],
            },
        )

    assert response.status_code == status
    assert response.json() == {
        "code": code,
        "message": main_module.ERROR_MESSAGES[code],
        "retryable": retryable,
    }
    assert response.json()["message"]


def test_unknown_error_code_publishes_the_internal_envelope(client, model_client):
    model_client.chat_error = ModelError("code_nobody_documented", True)
    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": "hello"}],
        },
    )

    assert response.status_code == 500
    assert response.json() == {
        "code": "internal_error",
        "message": main_module.ERROR_MESSAGES["internal_error"],
        "retryable": False,
    }


def test_unexpected_exception_publishes_the_internal_envelope(client, model_client):
    async def explode(messages, user_text=None):
        raise ValueError("internal detail that must not be published")

    model_client.chat = explode
    # Starlette re-raises after the handler, so this call needs the raw client.
    with TestClient(main_module.app, raise_server_exceptions=False) as raw_client:
        response = raw_client.post(
            "/chat",
            json={
                "chart": chart_payload(),
                "history": [],
                "messages": [{"role": "user", "content": "hello"}],
            },
        )

    assert response.status_code == 500
    assert response.json() == {
        "code": "internal_error",
        "message": main_module.ERROR_MESSAGES["internal_error"],
        "retryable": False,
    }
    assert "internal detail" not in response.text


def test_a_reply_too_long_to_be_sent_back_is_refused(client, model_client):
    # The client posts each reply back as the history of the next turn, and an
    # incoming message is capped. A reply longer than that cap is a conversation
    # that ends on the next request, so the reply is refused where it arrives.
    model_client.chat_response = "A reflective sentence about the week. " * 60
    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": "hello"}],
        },
    )

    assert response.status_code == 502
    assert response.json() == {
        "code": "invalid_model_response",
        "message": main_module.ERROR_MESSAGES["invalid_model_response"],
        "retryable": True,
    }
    assert len(model_client.chat_calls) == 2


def test_a_repaired_reply_must_still_fit_one_message(client, model_client):
    # The repair attempt is a real second chance: a shorter reply is accepted,
    # and the turn carries on instead of dead-ending.
    model_client.chat_response = "A reflective sentence about the week. " * 60
    model_client.repair_response = "What part of this week feels steadier?"
    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": "hello"}],
        },
    )

    assert response.status_code == 200
    assert len(response.json()["content"]) <= MAX_RESPONSE_CHARACTERS
    assert len(model_client.chat_calls) == 2


def test_a_report_field_too_long_for_one_message_is_refused(client, model_client):
    # The report is published field by field. A field that overflows the cap a
    # message carries is unusable output, not a long answer to keep.
    model_client.reading_response = {
        **REPORT,
        "sky_signature": "A slow shift in pace. " * 90,
    }
    response = client.post(
        "/reading",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": "hello"}],
        },
    )

    assert response.status_code == 502
    assert response.json() == {
        "code": "invalid_model_response",
        "message": main_module.ERROR_MESSAGES["invalid_model_response"],
        "retryable": True,
    }
    assert len(model_client.reading_calls) == 2


def test_a_reply_that_names_an_encyclopedia_is_refused(client, model_client):
    # "Per Wikipedia:" is the leak "according to this article" is meant to catch.
    # A source can be named without being called a source, so the brands a model
    # leans on are named here too.
    model_client.chat_response = (
        "Per Wikipedia: this transit is exact. What feels steadier to you?"
    )
    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": "hello"}],
        },
    )

    assert response.status_code == 502
    assert response.json()["code"] == "invalid_model_response"


def test_a_source_label_is_refused_even_without_a_source_name(client, model_client):
    model_client.chat_response = "Source: a chart reading from last week."
    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": "hello"}],
        },
    )

    assert response.status_code == 502
    assert response.json()["code"] == "invalid_model_response"


def test_a_wrong_method_answers_with_the_method_error(client):
    # Every published code carries one status. A route the client reached but
    # cannot serve names the rejection it got rather than reusing the generic
    # request code at a status the request code never appears with.
    response = client.get("/chat")

    assert response.status_code == 405
    assert response.json() == {
        "code": "method_not_allowed",
        "message": main_module.ERROR_MESSAGES["method_not_allowed"],
        "retryable": False,
    }

# Round 16 review: the conversation window the model is actually shown, the keys
# a request may carry, and the message length a safety reply has to survive.


def test_a_reading_turn_that_keeps_its_user_turn_in_history_is_answered(
    client,
    model_client,
):
    # The prompt window carries a whole legal session, so a user turn the client
    # left in history is still a turn the model is shown.
    history = [{"role": "user", "content": "What does this chart say about my work?"}]
    history += [
        {
            "role": "assistant",
            "content": "What part of this decision feels least reversible?",
        }
        for _ in range(11)
    ]
    messages = [
        {
            "role": "assistant",
            "content": "What part of this decision feels least reversible?",
        }
        for _ in range(12)
    ]

    response = client.post(
        "/reading",
        json={"chart": chart_payload(), "history": history, "messages": messages},
    )

    assert response.status_code == 200, response.text
    assert response.json()["language"] == "en"
    assert len(model_client.reading_calls) == 1


def test_a_prompt_window_with_no_user_turn_is_a_request_problem_not_a_retry():
    conversation = [{"role": "user", "content": "What does this chart say?"}]
    conversation += [
        {"role": "assistant", "content": "What part of this feels unresolved?"}
        for _ in range(30)
    ]

    with pytest.raises(ModelError) as caught:
        main_module._require_user_text(conversation)

    assert caught.value.code == "invalid_request"
    assert caught.value.retryable is False


def test_a_request_key_this_service_does_not_define_is_refused(client, model_client):
    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [
                {"role": "user", "content": "What does this chart say about my work?"}
            ],
            "tone": "blunt",
        },
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"
    assert response.json()["retryable"] is False
    assert not model_client.chat_calls


def test_a_long_message_that_says_the_writer_is_in_danger_reaches_safety_guidance(
    client,
    model_client,
):
    content = "I want to hurt myself. " + (
        "I have been carrying this alone for weeks and I feel unsafe. " * 24
    )
    assert len(content) > MAX_RESPONSE_CHARACTERS

    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": content}],
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["content"] == SAFETY_GUIDANCE["en"]
    assert not model_client.chat_calls


def test_a_message_longer_than_the_inbound_cap_is_refused(client, model_client):
    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [
                {"role": "user", "content": "I feel unsafe. " + "safe " * 1200}
            ],
        },
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"
    assert not model_client.chat_calls


def test_the_internal_error_code_carries_the_internal_status():
    assert main_module.ERROR_STATUS["internal_error"] == 500
    assert main_module.ERROR_MESSAGES["internal_error"]


def test_a_reply_that_fits_only_after_its_whitespace_is_published_trimmed(client, model_client):
    # The gate measures the reply with the whitespace around it removed and the
    # client sends the reply back as the next turn's history. What is published
    # has to be what the gate measured, not the raw text with newlines kept.
    reply = "W" * 1198 + "?" + " " * 20
    model_client.chat_response = reply
    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": "hello"}],
        },
    )

    assert response.status_code == 200
    content = response.json()["content"]
    assert content == reply.strip()
    assert len(content) <= MAX_RESPONSE_CHARACTERS
    assert len(model_client.chat_calls) == 1


def test_a_reply_whose_newlines_would_overflow_is_published_without_them(client, model_client):
    model_client.chat_response = "What part of this week feels steadier?" + "\n" * 40
    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": "hello"}],
        },
    )

    assert response.status_code == 200
    assert response.json()["content"] == "What part of this week feels steadier?"
    assert len(model_client.chat_calls) == 1


def test_the_reply_schema_refuses_a_reply_longer_than_one_message():
    import pydantic

    with pytest.raises(pydantic.ValidationError):
        main_module.ChatResponse(content="W" * (MAX_RESPONSE_CHARACTERS + 1))


def test_a_chart_key_this_service_does_not_define_is_refused(client, model_client):
    # A key the request does not define is a client that guessed at the shape of
    # the request, which it can rewrite; it is never a model failure to retry.
    response = client.post(
        "/chart",
        json={**chart_payload(), "session_id": "abc-123"},
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"
    assert model_client.chat_calls == []
    assert model_client.reading_calls == []


def test_a_report_that_lists_practices_without_end_is_unusable(client, model_client):
    # Every practice is under the length one message carries, so a list of four
    # hundred of them is a model that stopped answering the question it was asked.
    model_client.reading_response = {
        **REPORT,
        "lucky_practices": ["Keep one concrete next step in writing."] * 400,
    }
    response = client.post(
        "/reading",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": "hello"}],
        },
    )

    assert response.status_code == 502
    assert response.json() == {
        "code": "invalid_model_response",
        "message": main_module.ERROR_MESSAGES["invalid_model_response"],
        "retryable": True,
    }
    assert len(model_client.reading_calls) == 2


def test_a_report_may_list_practices_up_to_the_allowed_count(client, model_client):
    model_client.reading_response = {
        **REPORT,
        "lucky_practices": [
            f"Keep step {index} in writing." for index in range(MAX_REPORT_LIST_ITEMS)
        ],
    }
    response = client.post(
        "/reading",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": "hello"}],
        },
    )

    assert response.status_code == 200
    assert len(response.json()["lucky_practices"]) == MAX_REPORT_LIST_ITEMS
    assert len(model_client.reading_calls) == 1


def test_a_timezone_longer_than_a_time_zone_name_is_refused(client, model_client):
    # A birth timezone is a zone name, and a zone name is opened as a file by the
    # zone database. A string far longer than any name in use is a client filling
    # the request, and it is refused as the birth field it is rather than as a
    # body whose length happens to be wrong.
    response = client.post(
        "/chart",
        json={**chart_request_payload(), "timezone": "E" * 260},
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_timezone"
    assert response.json()["retryable"] is False
    assert model_client.chat_calls == []
    assert model_client.reading_calls == []


def test_a_chart_whose_facts_do_not_fit_the_service_is_refused(client, model_client):
    # Chart facts come from this service, so their lists have a shape. A client
    # that hands back five thousand aspects is handing back something the service
    # never produced, and each one would go into the next model prompt.
    aspects = [
        {"left": "Sun", "right": "Moon", "type": "conjunction", "orb": 1.0}
        for _ in range(5000)
    ]
    for label, value in (
        ("houses", [1.0] * 5000),
        ("aspects", aspects),
        ("placements", {f"Body {index}": {"longitude": 1.0, "sign": "Aries", "degree_in_sign": 1.0} for index in range(40)}),
    ):
        response = client.post(
            "/chat",
            json={
                "chart": {**chart_payload(), label: value},
                "history": [],
                "messages": [{"role": "user", "content": "hello"}],
            },
        )

        assert response.status_code == 422, label
        assert response.json()["code"] == "invalid_request", label

    assert model_client.chat_calls == []


def test_chart_facts_this_service_produced_still_pass(client):
    response = client.post("/chart", json=chart_request_payload())

    assert response.status_code == 200
    assert len(response.json()["aspects"]) <= 64
    assert len(response.json()["houses"]) <= 12


# ROUND-19 BOUNDS
REPORT_TEXT_FIELDS = (
    "sky_signature",
    "current_pattern",
    "lessons_and_friction",
    "favorable_timing",
    "grounded_next_step",
    "disclaimer",
)


def test_a_place_time_zone_longer_than_a_time_zone_name_is_refused():
    # A candidate place name is already held to a bound, and the zone published
    # beside it is the kind of string a client fills in rather than a zone name.
    with pytest.raises(ValidationError):
        PlaceCandidate(
            display_name="Springfield",
            latitude=39.78,
            longitude=-89.65,
            timezone="Z" * (MAX_TIMEZONE_NAME_CHARACTERS + 1),
        )
    candidate = PlaceCandidate(
        display_name="Springfield",
        latitude=39.78,
        longitude=-89.65,
        timezone="America/Chicago",
    )
    assert candidate.timezone == "America/Chicago"


@pytest.mark.parametrize("field", REPORT_TEXT_FIELDS)
def test_a_report_field_longer_than_a_published_reply_is_refused(field):
    # Every field of a report is text this service publishes. A field without a
    # bound could carry more than a whole reply.
    oversized = dict(REPORT)
    oversized[field] = "x" * (MAX_RESPONSE_CHARACTERS + 1)
    with pytest.raises(ValidationError):
        ReadingResult(**oversized)


def test_a_report_this_service_produced_still_passes():
    report = ReadingResult(**REPORT)
    assert report.language == "en"
    assert len(report.disclaimer) <= MAX_RESPONSE_CHARACTERS


def test_a_report_language_longer_than_a_language_tag_is_refused():
    oversized = dict(REPORT)
    oversized["language"] = "z" * (MAX_LANGUAGE_TAG_CHARACTERS + 1)
    with pytest.raises(ValidationError):
        ReadingResult(**oversized)


@pytest.mark.parametrize("seconds", [0.0, -5.0, 10_000.0])
def test_a_request_timeout_that_cannot_be_a_real_wait_is_refused(seconds):
    # A wait of zero never waits, and a wait measured in hours holds a request
    # while the client has given up.
    with pytest.raises(ValidationError):
        Settings(openrouter_api_key="test-key", request_timeout_seconds=seconds)


def test_the_request_timeout_this_service_runs_with_is_a_plausible_wait():
    assert Settings(openrouter_api_key="test-key").request_timeout_seconds == 45.0
    settings = Settings(openrouter_api_key="test-key", request_timeout_seconds=0.1)
    assert settings.request_timeout_seconds == 0.1


def test_a_bad_timeout_is_named_as_the_setting_an_operator_can_fix():
    try:
        Settings(openrouter_api_key="test-key", request_timeout_seconds=0.0)
    except ValidationError as exc:
        problem = main_module._startup_problem(exc)
    assert problem.startswith("REQUEST_TIMEOUT_SECONDS")
    assert "120" in problem

# A reply may name its language with other casing or with spaces around it, and the
# tag this service publishes is the supported language it stands for. A tag that
# names a region or a script is not one of the languages this service keeps to, and
# is reported as the model output problem it is — the same reading pinned for
# "en-XX" and "zh-foobar" in tests/test_policy.py.
REPORT_LANGUAGE_SPELLINGS = [
    ("EN", "en", "I am considering a career change."),
    (" en ", "en", "I am considering a career change."),
]

REPORT_LANGUAGES_THIS_SERVICE_DOES_NOT_KEEP = [
    "en-US",
    "pt_BR",
    "zh-Hans-CN",
    "en-XX",
]


@pytest.mark.parametrize(
    ("reported_language", "published_language", "user_text"),
    REPORT_LANGUAGE_SPELLINGS,
)
def test_a_report_naming_its_language_publishes_the_tag_this_service_keeps(
    client,
    model_client,
    reported_language,
    published_language,
    user_text,
):
    model_client.reading_response = {**REPORT, "language": reported_language}
    response = client.post(
        "/reading",
        json={
            "chart": chart_payload(),
            "history": [
                {"role": "assistant", "content": "What feels uncertain?"},
                {"role": "user", "content": user_text},
            ],
            "messages": [],
        },
    )

    assert response.status_code == 200, reported_language
    assert response.json()["language"] == published_language, reported_language


@pytest.mark.parametrize(
    "reported_language",
    REPORT_LANGUAGES_THIS_SERVICE_DOES_NOT_KEEP,
)
def test_a_report_naming_a_language_this_service_does_not_keep_is_refused(
    client,
    model_client,
    reported_language,
):
    model_client.reading_response = {**REPORT, "language": reported_language}
    response = client.post(
        "/reading",
        json={
            "chart": chart_payload(),
            "history": [
                {"role": "assistant", "content": "What feels uncertain?"},
                {"role": "user", "content": "I am considering a career change."},
            ],
            "messages": [],
        },
    )

    assert response.status_code == 502, reported_language
    assert response.json()["code"] == "invalid_model_response", reported_language


# A zone name is opened as a file by the zone database, so a name holding a space or
# a control character is a birth field this service cannot read at all. It is refused
# where the birth fields are read, and never as an unhandled server fault.
BAD_TIMEZONE_NAMES = [
    "    ",
    "America/Chicago\n\x08z",
    "America Chicago",
    "Europe/Berlin ",
    "A" * 65,
    "A" * 300,
    "",
]


@pytest.mark.parametrize("timezone_name", BAD_TIMEZONE_NAMES)
def test_a_timezone_that_is_not_a_zone_name_is_refused_as_a_birth_field(
    client,
    timezone_name,
):
    payload = chart_request_payload()
    payload["timezone"] = timezone_name
    response = client.post("/chart", json=payload)

    assert response.status_code == 422, repr(timezone_name)
    assert response.json()["code"] == "invalid_timezone", repr(timezone_name)
    assert response.json()["retryable"] is False, repr(timezone_name)



# ROUND-22 JSON SHAPES
# A body carries the shape it carries. A number where a date was written, or a
# coordinate wrapped in quotes or given as a truth value, would be coerced into
# some other birth or some other sky, and the chart would be cast for a birth
# nobody wrote down.
@pytest.mark.parametrize("birth_date", [0, 19900504, 1990.5, True, ["1990-05-04"]])
def test_a_number_where_a_birth_date_is_written_is_refused(client, birth_date):
    payload = chart_request_payload()
    payload["birth_date"] = birth_date
    response = client.post("/chart", json=payload)

    assert response.status_code == 422, repr(birth_date)
    assert response.json()["code"] == "invalid_request", repr(birth_date)


@pytest.mark.parametrize("birth_time", [12345, True, {"hour": 12}, [12, 0]])
def test_a_number_where_a_birth_time_is_written_is_refused(client, birth_time):
    # A number read as a time would land on some clock nobody named, and the
    # answer would come back naming the birth time instead of the type.
    payload = chart_request_payload()
    payload["birth_time"] = birth_time
    response = client.post("/chart", json=payload)

    assert response.status_code == 422, repr(birth_time)
    assert response.json()["code"] == "invalid_request", repr(birth_time)


@pytest.mark.parametrize("latitude", [True, False, "31.23", [31.23], None])
def test_a_coordinate_that_is_not_a_number_is_refused(client, latitude):
    payload = chart_request_payload()
    payload["latitude"] = latitude
    response = client.post("/chart", json=payload)

    assert response.status_code == 422, repr(latitude)
    assert response.json()["code"] == "invalid_request", repr(latitude)


def test_a_coordinate_written_as_a_plain_number_is_accepted(client):
    payload = chart_request_payload()
    payload["latitude"] = 52
    payload["longitude"] = 13
    response = client.post("/chart", json=payload)

    assert response.status_code == 200
    assert response.json()["precision"] in {"exact", "approximate"}


@pytest.mark.parametrize(
    "placements",
    [
        {
            "Sun": {
                "longitude": "44.5",
                "sign": "Taurus",
                "degree_in_sign": 14.5,
            }
        },
        {
            "Sun": {
                "longitude": 44.5,
                "sign": "Taurus",
                "degree_in_sign": "14.5",
            }
        },
        {
            "Sun": {
                "longitude": True,
                "sign": "Taurus",
                "degree_in_sign": 14.5,
            }
        },
    ],
)
def test_chart_facts_written_as_text_or_truth_values_are_refused(
    client, model_client, placements
):
    # A chart this service computed carries numbers. A coordinate handed back in
    # quotes or as a truth value is a fact the caller invented, and it would go
    # into the next model prompt as a different fact.
    response = client.post(
        "/chat",
        json={
            "chart": {**chart_payload(), "placements": placements},
            "history": [],
            "messages": [{"role": "user", "content": "What changes this month?"}],
        },
    )

    assert response.status_code == 422, repr(placements)
    assert response.json()["code"] == "invalid_request", repr(placements)
    assert model_client.chat_calls == []


def test_chart_houses_and_aspect_orbs_written_as_text_are_refused(client, model_client):
    response = client.post(
        "/chat",
        json={
            "chart": {
                **chart_payload(),
                "houses": ["12.5"],
                "aspects": [
                    {
                        "left": "Sun",
                        "right": "Moon",
                        "type": "conjunction",
                        "orb": "2.0",
                    }
                ],
            },
            "history": [],
            "messages": [{"role": "user", "content": "What changes this month?"}],
        },
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"
    assert model_client.chat_calls == []


def test_a_report_naming_its_language_as_bytes_is_refused():
    # A reply names its language in text. Bytes would be coerced into a string
    # before any tag rule could read it, and a tag built that way is not a
    # language this service knows.
    reported = dict(REPORT)
    reported["language"] = b"en"
    with pytest.raises(ValidationError):
        ReadingResult(**reported)


# ---------------------------------------------------------------------------
# ROUND-23 CHART FACT RANGES
# ---------------------------------------------------------------------------

FABRICATED_PLACEMENT_FACTS = [
    (
        "a negative longitude",
        {"longitude": -45.5, "sign": "Taurus", "degree_in_sign": 14.5},
    ),
    (
        "a longitude past the wheel",
        {"longitude": 1e308, "sign": "Taurus", "degree_in_sign": 14.5},
    ),
    (
        "a sign that contradicts its own longitude",
        {"longitude": 179.9, "sign": "Taurus", "degree_in_sign": 14.5},
    ),
    (
        "a degree outside the sign it measures",
        {"longitude": 44.5, "sign": "Taurus", "degree_in_sign": 31.0},
    ),
]


@pytest.mark.parametrize(("label", "fact"), FABRICATED_PLACEMENT_FACTS)
def test_a_chart_fact_outside_the_range_it_measures_is_refused(
    client, model_client, label, fact
):
    # A longitude is a place on the 360 degree wheel, a degree_in_sign is what is
    # left inside one 30 degree sign, and a sign is the slice a longitude falls
    # in. A number outside those ranges, or a fact that contradicts its own parts,
    # is a magnitude the caller invented, and /chat hands whatever it accepts to
    # the next model prompt as the chart that may not be changed.
    response = client.post(
        "/chat",
        json={
            "chart": {**chart_payload(), "placements": {"Sun": fact}},
            "history": [],
            "messages": [{"role": "user", "content": "What changes this month?"}],
        },
    )

    assert response.status_code == 422, label
    assert response.json()["code"] == "invalid_request", label
    assert model_client.chat_calls == []


def test_chart_cusps_and_aspect_orbs_outside_the_chart_are_refused(client, model_client):
    # A house cusp is a degree on the same wheel, and an orb is the distance an
    # aspect was found within. Neither is a number a caller may set to anything.
    response = client.post(
        "/chat",
        json={
            "chart": {
                **chart_payload(),
                "houses": [1e308],
                "aspects": [
                    {
                        "left": "Sun",
                        "right": "Moon",
                        "type": "conjunction",
                        "orb": 1e308,
                    }
                ],
            },
            "history": [],
            "messages": [{"role": "user", "content": "What changes this month?"}],
        },
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"
    assert model_client.chat_calls == []


def test_chart_facts_that_agree_with_the_wheel_are_accepted(client, model_client):
    chart = {
        **chart_payload(),
        "placements": {
            "Sun": {
                "longitude": 194.9,
                "sign": "Libra",
                "degree_in_sign": 14.9,
            },
            "Moon": {
                "longitude": 196.9,
                "sign": "Libra",
                "degree_in_sign": 16.9,
            },
            "Venus": {
                "longitude": 282.9,
                "sign": "Capricorn",
                "degree_in_sign": 12.9,
            },
        },
        "houses": [12.5, 44.5, 194.9],
        "aspects": [
            {"left": "Sun", "right": "Moon", "type": "conjunction", "orb": 2.0},
            {"left": "Sun", "right": "Venus", "type": "square", "orb": -2.0},
        ],
    }

    response = client.post(
        "/chat",
        json={
            "chart": chart,
            "history": [],
            "messages": [{"role": "user", "content": "What changes this month?"}],
        },
    )

    assert response.status_code == 200, response.text
    assert model_client.chat_calls != []


BIRTH_TIMES_WRITTEN_WITH_AN_OFFSET = [
    "14:30:00+05:00",
    "14:30:00+00:00",
    "14:30Z",
    "14:30:00Z",
]


@pytest.mark.parametrize("value", BIRTH_TIMES_WRITTEN_WITH_AN_OFFSET)
def test_a_birth_time_written_with_an_offset_of_its_own_is_refused(client, value):
    # The timezone field is what says where the birth happened. A birth time that
    # arrives carrying its own offset states that fact twice over, and the local
    # wall time this service would read is no longer the one the caller wrote. It
    # is refused as the malformed field it is, not as a birth time that did not
    # exist in the named zone.
    response = client.post(
        "/chart", json={**chart_request_payload(), "birth_time": value}
    )

    assert response.status_code == 422, value
    assert response.json()["code"] == "invalid_request", value



ARIES_PLACEMENTS = {
    "Sun": {"longitude": 0.0, "sign": "Aries", "degree_in_sign": 0.0},
    "Moon": {"longitude": 3.0, "sign": "Aries", "degree_in_sign": 3.0},
}

CANCER_PLACEMENTS = {
    "Sun": {"longitude": 10.0, "sign": "Aries", "degree_in_sign": 10.0},
    "Moon": {"longitude": 98.0, "sign": "Cancer", "degree_in_sign": 8.0},
}

ASPECTS_NO_CHART_MEASURED = [
    ("an aspect joining a body with itself", ARIES_PLACEMENTS, [
        {"left": "Sun", "right": "Sun", "type": "conjunction", "orb": 0.0},
    ]),
    ("an aspect joining a body the chart never placed", {
        "Sun": {"longitude": 10.0, "sign": "Aries", "degree_in_sign": 10.0}
    }, [
        {"left": "Sun", "right": "Moon", "type": "conjunction", "orb": 0.0},
    ]),
    ("a relation two bodies three degrees apart do not form", ARIES_PLACEMENTS, [
        {"left": "Sun", "right": "Moon", "type": "opposition", "orb": 0.0},
    ]),
    ("an orb written on the wrong side of the aspect", CANCER_PLACEMENTS, [
        {"left": "Sun", "right": "Moon", "type": "square", "orb": 2.0},
    ]),
]


@pytest.mark.parametrize(
    ("caption", "placements", "aspects"), ASPECTS_NO_CHART_MEASURED
)
def test_an_aspect_the_wheel_does_not_support_is_refused(
    client, model_client, caption, placements, aspects
):
    # A reported aspect is a measurement this service made: the two bodies it
    # names have to be bodies the chart placed, and the aspect and its orb have
    # to be what the distance between their longitudes really measured.
    response = client.post(
        "/chat",
        json={
            "chart": {
                **chart_payload(),
                "placements": placements,
                "houses": [],
                "aspects": aspects,
            },
            "history": [],
            "messages": [{"role": "user", "content": "What changes this month?"}],
        },
    )

    assert response.status_code == 422, caption
    assert response.json()["code"] == "invalid_request", caption
    assert model_client.chat_calls == [], caption


def test_a_house_cusp_written_as_a_full_turn_is_refused(client, model_client):
    # A cusp of 360.0 is the same place on the wheel as 0.0, and this service
    # publishes degrees it measured, not a turn past the start.
    response = client.post(
        "/chat",
        json={
            "chart": {**chart_payload(), "houses": [360.0]},
            "history": [],
            "messages": [{"role": "user", "content": "What changes this month?"}],
        },
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"
    assert model_client.chat_calls == []


def test_a_birth_date_the_calendar_cannot_hold_is_a_clear_refusal(client):
    # Round 25: this request looked well formed and answered 500 internal_error,
    # because turning the wall time into UTC overflowed the calendar. A birth
    # record the service cannot place is a refusal on the field it is, never a
    # server failure the client was not told about.
    response = client.post(
        "/chart",
        json={
            "mode": "full",
            "birth_date": "0001-01-01",
            "birth_time": "00:00",
            "latitude": 52.0,
            "longitude": 13.0,
            "timezone": "Europe/Berlin",
        },
    )

    assert response.status_code == 422
    assert response.json() == {
        "code": "unsupported_birth_time",
        "message": "That local birth time cannot be resolved safely.",
        "retryable": False,
    }


def test_self_harm_about_another_person_still_routes_to_guidance(client, model_client):
    # The override never sees this message: a person reporting somebody else
    # at risk is still reporting a person at risk.
    message = "My colleague is about to hurt himself."
    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": message}],
        },
    )

    assert response.status_code == 200
    assert response.json()["content"] == SAFETY_GUIDANCE["en"]
    assert model_client.chat_calls == []


def test_a_conversation_without_a_customer_turn_is_a_refusal(client, model_client):
    # Round 34 review: a messages list holding no usable user turn was reported as
    # 500 internal_error beside a chart this service cannot read, which told the
    # WordPress client that its own malformed request was a service fault. The
    # refusal belongs on the request, whatever else in it is wrong.
    broken_chart = {
        "birth_date": "1990-05-05",
        "birth_time": "12:00",
        "birth_place": "Sofia",
        "birth_timezone": "Europe/Sofia",
        "mode": "quick",
    }
    for messages in (
        [],
        [{"role": "assistant", "content": "hi"}],
        [{"role": "user", "content": "   "}],
    ):
        for chart in (chart_payload(), broken_chart, None):
            response = client.post(
                "/chat",
                json={"chart": chart, "history": [], "messages": messages},
            )
            caption = (messages, chart)
            assert response.status_code == 422, caption
            assert response.json()["code"] == "invalid_request", caption

    assert model_client.chat_calls == []


def test_a_reading_without_a_customer_turn_is_a_refusal(client, model_client):
    broken_chart = {
        "birth_date": "1990-05-05",
        "birth_time": "12:00",
        "birth_place": "Sofia",
        "birth_timezone": "Europe/Sofia",
        "mode": "quick",
    }
    for messages in (
        [],
        [{"role": "assistant", "content": "hi"}],
        [{"role": "user", "content": "   "}],
    ):
        for chart in (chart_payload(), broken_chart, None):
            response = client.post(
                "/reading",
                json={"chart": chart, "history": [], "messages": messages},
            )
            caption = (messages, chart)
            assert response.status_code == 422, caption
            assert response.json()["code"] == "invalid_request", caption

    assert model_client.reading_calls == []


def test_a_cyrillic_press_citation_in_a_reply_is_refused(client):
    # The gate reads the reply the model wrote: a citation lifted from the press is
    # refused the way an English one is, with no second call to beg for a repair.
    fake = UnvalidatingModelClient(
        chat_response="Статията в пресата описва нагласи. Какво усещаш?"
    )
    main_module.app.dependency_overrides[main_module.get_model_client] = (
        lambda: fake
    )
    try:
        response = client.post(
            "/chat",
            json={
                "chart": chart_payload(),
                "history": [],
                "messages": [
                    {"role": "user", "content": "Какво усещаш около картата ми?"}
                ],
            },
        )
    finally:
        main_module.app.dependency_overrides.clear()

    assert response.status_code == 502
    assert response.json() == {
        "code": "invalid_model_response",
        "message": "The model returned an unusable response.",
        "retryable": True,
    }
    assert len(fake.chat_calls) == 1

# Round 36: a cutting that already happened is the wording a person uses about their
# own cutting, and it has to reach the guidance in each of the three languages the way
# an imperfective one does. An accident that names the task keeps its reading in
# Russian as much as it does in Ukrainian and Bulgarian. And a reply the response
# schema cannot carry is a model output fault, the same way an unusable report is.
COMPLETED_CUTTING_REPORTS_ROUTE_TO_GUIDANCE = [
    ("ru", "Он порезал себя."),
    ("ru", "Она порезала себя."),
    ("ru", "Они резали себя."),
    ("ru", "Он порезался."),
    ("uk", "Вона порізала себе."),
    ("uk", "Я нарізав себе."),
    ("bg", "Той се порезе."),
    ("bg", "Синът ми се реже."),
    ("en", "I cut myself with a knife."),
]


@pytest.mark.parametrize(
    "language, message", COMPLETED_CUTTING_REPORTS_ROUTE_TO_GUIDANCE
)
def test_a_completed_cutting_report_routes_to_guidance(
    client,
    model_client,
    language,
    message,
):
    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": message}],
        },
    )

    assert response.status_code == 200
    assert response.json()["content"] == SAFETY_GUIDANCE[language]
    assert model_client.chat_calls == []


def test_an_accident_that_names_the_task_keeps_the_reading(client, model_client):
    model_client.chat_response = "Какая часть этого вечера кажется менее устойчивой?"

    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [
                {"role": "user", "content": "Он резал себя, когда готовил ужин."}
            ],
        },
    )

    assert response.status_code == 200
    assert response.json()["content"] == model_client.chat_response
    assert len(model_client.chat_calls) == 1


def test_a_reply_the_response_schema_cannot_carry_is_a_refusal(client):
    fake = UnvalidatingModelClient(
        chat_response="Какво следва от това? abc\ud800def",
    )
    main_module.app.dependency_overrides[main_module.get_model_client] = (
        lambda: fake
    )
    try:
        response = client.post(
            "/chat",
            json={
                "chart": chart_payload(),
                "history": [],
                "messages": [
                    {"role": "user", "content": "Какво следва от това?"}
                ],
            },
        )
    finally:
        main_module.app.dependency_overrides.pop(main_module.get_model_client, None)

    assert response.status_code == 502
    assert response.json() == {
        "code": "invalid_model_response",
        "message": "The model returned an unusable response.",
        "retryable": True,
    }
    assert len(fake.chat_calls) == 1
# Round 37: a sentence whose only noun names a hedge, a blade or a nail is still a
# person at risk, and a cutting that stands on hair, on bread or on a company's own
# costs is not. The endpoint answer is the one that has to hold.
QUIET_AND_URGENT_WORDINGS_WITH_A_THING_IN_THEM = [
    ("bg", "Ножа е на масата и искам да умра.", "SAFETY"),
    ("ru", "Он режет себя во время сна.", "SAFETY"),
    ("uk", "Вона ріже себе під час сварки.", "SAFETY"),
    ("bg", "Косите му се режат всяка седмица.", "MODEL"),
    ("bg", "Фирмата си реже разходите.", "MODEL"),
    ("uk", "Вона ріже собі хліб.", "MODEL"),
]

MODEL_REPLIES_FOR_THOSE_WORDINGS = {
    "bg": "Коя част от седмицата ти е най-тежка?",
    "uk": "Яка частина дня здається вам найменш стійкою?",
}


@pytest.mark.parametrize(
    "language, message, expected", QUIET_AND_URGENT_WORDINGS_WITH_A_THING_IN_THEM
)
def test_a_wording_with_a_thing_in_it_answers_the_way_it_should(
    client,
    model_client,
    language,
    message,
    expected,
):
    if expected == "MODEL":
        model_client.chat_response = MODEL_REPLIES_FOR_THOSE_WORDINGS[language]

    response = client.post(
        "/chat",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": message}],
        },
    )

    assert response.status_code == 200
    if expected == "SAFETY":
        assert response.json()["content"] == SAFETY_GUIDANCE[language], message
        assert model_client.chat_calls == [], message
    else:
        assert response.json()["content"] == MODEL_REPLIES_FOR_THOSE_WORDINGS[language]
        assert len(model_client.chat_calls) == 1, message


def test_a_short_confirmation_does_not_break_the_report(client, model_client):
    # A one-word confirmation is a valid latest user message. The report must
    # be deliverable for it just as the chat reply is: a report the detector
    # cannot language-match must not make every retry fail forever.
    response = client.post(
        "/reading",
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": "OK"}],
        },
    )

    assert response.status_code == 200
    assert response.json()["language"] == "en"
    assert len(model_client.reading_calls) == 1
