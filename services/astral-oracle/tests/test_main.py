import json
import os
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app.chart import ChartError
from app.geocoder import GeocoderError, Place
from app.model import ModelError
from app.schemas import ChartResult, Placement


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


class FakeModelClient:
    def __init__(self):
        self.chat_calls = []
        self.reading_calls = []
        self.chat_error = None
        self.reading_error = None

    async def chat(self, messages):
        self.chat_calls.append(messages)
        if self.chat_error is not None:
            raise self.chat_error
        return "What part of this decision feels least reversible?"

    async def reading(self, messages):
        self.reading_calls.append(messages)
        if self.reading_error is not None:
            raise self.reading_error
        return REPORT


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
        "message": response.json()["message"],
        "retryable": retryable,
    }
    assert response.json()["message"]


@pytest.mark.parametrize(
    ("error", "status", "code", "retryable"),
    [
        (ChartError("unsupported_birth_time"), 422, "unsupported_birth_time", False),
        (ModelError("model_quota", True), 429, "model_quota", True),
        (ModelError("model_timeout", True), 504, "model_timeout", True),
        (
            ModelError("invalid_model_json", True),
            502,
            "invalid_model_json",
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
        "message": response.json()["message"],
        "retryable": retryable,
    }
    assert response.json()["message"]
