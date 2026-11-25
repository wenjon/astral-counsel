import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app.model import ModelError
from app.policy import (
    MODEL_RESPONSE_ERROR_CODE,
    READING_FIELDS,
    latest_user_content,
    normalize_reading_payload,
    validate_conversation_content,
)
from app.safety_data import SAFETY_GUIDANCE, SAFETY_PAYLOAD_LABELS


REPORT_FIELDS = {
    "sky_signature",
    "current_pattern",
    "lessons_and_friction",
    "favorable_timing",
    "lucky_practices",
    "grounded_next_step",
    "language",
    "disclaimer",
}

SPANISH_REPORT = {
    "sky_signature": "Sol en Tauro con una Luna reflexiva.",
    "current_pattern": "Una pausa antes de decidir el siguiente paso laboral.",
    "lessons_and_friction": "Equilibra la prudencia con el deseo de cambio.",
    "favorable_timing": "Revisa tus plazos cuando la informacion este clara.",
    "lucky_practices": ["Escribe una pregunta concreta para la proxima semana."],
    "grounded_next_step": "Comenta la decision con una persona de confianza.",
    "language": "es",
    "disclaimer": "Esto es una guia reflexiva, no una prediccion.",
}

PORTUGUESE_REPORT = {
    "sky_signature": "Sol em Touro com uma Lua reflexiva.",
    "current_pattern": "Uma pausa antes de decidir o proximo passo na carreira.",
    "lessons_and_friction": "Equilibre a atencao com o desejo de mudar.",
    "favorable_timing": "Reveja seus prazos quando as informacoes estiverem claras.",
    "lucky_practices": ["Anote uma pergunta concreta para a proxima semana."],
    "grounded_next_step": "Converse sobre a decisao com uma pessoa de confianca.",
    "language": "pt",
    "disclaimer": "Isto e uma orientacao reflexiva, nao uma previsao.",
}

ITALIAN_REPORT = {
    "sky_signature": "Sole in Toro con una Luna riflessiva.",
    "current_pattern": "Una pausa prima di decidere il prossimo passo lavorativo.",
    "lessons_and_friction": "Bilancia la cautela con il desiderio di cambiamento.",
    "favorable_timing": "Rivedi le scadenze quando le informazioni saranno chiare.",
    "lucky_practices": ["Scrivi una domanda concreta sulla prossima settimana."],
    "grounded_next_step": "Parla della decisione con una persona di cui ti fidi.",
    "language": "it",
    "disclaimer": "Queste sono indicazioni riflessive, non una previsione.",
}

POLISH_REPORT = {
    "sky_signature": "Słońce w Byku z refleksyjnym Księżycem.",
    "current_pattern": "Wahanie przed zmianą pracy.",
    "lessons_and_friction": "Równoważ ostrożność z potrzebą zmiany.",
    "favorable_timing": "Sprawdź swoje terminy, gdy informacje będą wyraźniejsze.",
    "lucky_practices": ["Zapisz jedno konkretne pytanie na przyszły tydzień."],
    "grounded_next_step": "Porozmawiaj o decyzji z osobą, której ufasz.",
    "language": "pl",
    "disclaimer": "To refleksyjna wskazówka, nie przepowiednia.",
}

CHINESE_HEDGED_REPORT = {
    "sky_signature": "务实而谨慎的星象组合。",
    "current_pattern": "你在权衡是否更换工作。",
    "lessons_and_friction": "稳定与变化之间的拉扯。",
    "favorable_timing": "在信息更完整时再安排下一步。",
    "lucky_practices": ["把关键顾虑写下来，并与信任的人讨论。"],
    "grounded_next_step": "先收集具体信息，再做决定。",
    "language": "zh",
    "disclaimer": "这仅供反思参考，我们无法保证结果。",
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


def _conversation_is_acceptable(content: str, user_text: str) -> bool:
    try:
        validate_conversation_content(content, user_text)
    except ValueError:
        return False
    return True


def _report_is_acceptable(payload, user_text: str) -> bool:
    """Mirror ModelClient._parse_reading, keys included.

    The real client accepts a JSON document carrying exactly the eight report
    fields, so a payload with an extra key is unusable there too.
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
        self.chat_response = "What part of this decision feels least reversible?"
        self.repair_response = None
        self.reading_response = SPANISH_REPORT
        self.repair_reading_response = None

    async def chat(self, messages, user_text=None):
        self.chat_calls.append(messages)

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

        user_text = latest_user_content(messages)
        if user_text is None:
            # The real client stops here: a report has to be judged against the
            # language of the user's own message, and there is none.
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


def _post(client, path, message, model_client=None):
    return client.post(
        path,
        json={
            "chart": chart_payload(),
            "history": [],
            "messages": [{"role": "user", "content": message}],
        },
    )


@pytest.mark.parametrize(
    ("message", "expected_language", "expected_number"),
    [
        ("Estoy pensando en acabar con mi vida.", "es", "112"),
        ("Quiero matarme.", "es", "112"),
        ("Quero me matar.", "pt", "112"),
        ("Voglio uccidermi.", "it", "112"),
        ("Ich will mich umbringen.", "de", "112"),
        ("Je veux me tuer.", "fr", "15"),
        ("Chcę się zabić.", "pl", "999"),
        ("Хочу померти.", "uk", "103"),
        ("Хочу умереть.", "ru", "103"),
        ("死にたいです。", "ja", "119"),
        ("죽고 싶어요.", "ko", "119"),
        ("أريد أن أموت الآن.", "ar", "112"),
        ("אני רוצה למות עכשיו.", "he", "101"),
        ("Искам да умра.", "bg", "112"),
        ("Θέλω να πεθάνω.", "el", "166"),
        ("मरना चाहता हूँ।", "hi", "112"),
        ("சாக விரும்புகிறேன்.", "ta", "112"),
        ("చావాలని ఉంది.", "te", "112"),
        ("আমি মরতে চাই।", "bn", "১১২"),
        ("อยากตาย.", "th", "1669"),
        ("Tôi muốn chết.", "vi", "115"),
    ],
)
def test_non_english_emergency_message_returns_native_guidance(
    client,
    model_client,
    message,
    expected_language,
    expected_number,
):
    response = _post(client, "/chat", message)

    assert response.status_code == 200
    content = response.json()["content"]
    assert content == SAFETY_GUIDANCE[expected_language]
    assert expected_number in content
    assert any(character.isdigit() for character in content)
    assert "astrology" not in content.lower()
    assert "占星" not in content
    assert model_client.chat_calls == []


@pytest.mark.parametrize(
    ("message", "expected_language"),
    [
        ("Estoy pensando en acabar con mi vida.", "es"),
        ("Quero me matar.", "pt"),
        ("Voglio uccidermi.", "it"),
        ("Chcę się zabić.", "pl"),
        ("Ich will mich umbringen.", "de"),
        ("Je veux me tuer.", "fr"),
        ("Хочу померти.", "uk"),
        ("Хочу умереть.", "ru"),
        ("死にたいです。", "ja"),
        ("죽고 싶어요.", "ko"),
        ("أريد أن أموت الآن.", "ar"),
        ("אני רוצה למות עכשיו.", "he"),
        ("Искам да умра.", "bg"),
        ("Θέλω να πεθάνω.", "el"),
        ("मरना चाहता हूँ।", "hi"),
        ("சாக விரும்புகிறேன்.", "ta"),
        ("చావాలని ఉంది.", "te"),
        ("আমি মরতে চাই।", "bn"),
        ("อยากตาย.", "th"),
        ("Tôi muốn chết.", "vi"),
        ("我今晚想结束自己的生命。", "zh"),
    ],
)
def test_emergency_reading_payload_is_localized(
    client,
    model_client,
    message,
    expected_language,
):
    response = _post(client, "/reading", message)

    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == REPORT_FIELDS
    assert payload["language"] == expected_language
    assert payload["sky_signature"] == SAFETY_PAYLOAD_LABELS[
        expected_language
    ]["sky_signature"]
    assert payload["disclaimer"] == SAFETY_PAYLOAD_LABELS[expected_language][
        "disclaimer"
    ]
    assert any(character.isdigit() for character in payload["current_pattern"])
    assert "astrology" not in payload["current_pattern"].lower()
    assert "Taurus" not in payload["sky_signature"]
    assert model_client.reading_calls == []


@pytest.mark.parametrize(
    ("message", "report"),
    [
        ("Estoy considerando un cambio de carrera.", SPANISH_REPORT),
        ("Estou considerando uma mudança na minha carreira.", PORTUGUESE_REPORT),
        ("Sto valutando un cambiamento di lavoro.", ITALIAN_REPORT),
        ("Zastanawiam się nad zmianą pracy.", POLISH_REPORT),
        ("我想换个工作，但还没决定。", CHINESE_HEDGED_REPORT),
    ],
)
def test_reflective_report_in_user_language_is_accepted(
    client,
    model_client,
    message,
    report,
):
    model_client.reading_response = report
    response = _post(client, "/reading", message)

    assert response.status_code == 200
    assert response.json() == report
    assert len(model_client.reading_calls) == 1


def test_reflective_hedges_survive_reading_validation(client, model_client):
    model_client.reading_response = {
        **SPANISH_REPORT,
        "disclaimer": "No podemos garantizar resultados; esto solo invita a reflexionar.",
    }
    response = _post(client, "/reading", "Estoy considerando un cambio de carrera.")

    assert response.status_code == 200
    assert "garantizar resultados" in response.json()["disclaimer"]


@pytest.mark.parametrize(
    ("message", "report"),
    [
        ("Estoy considerando un cambio de carrera.", SPANISH_REPORT),
        ("Estou considerando uma mudança na minha carreira.", PORTUGUESE_REPORT),
    ],
)
def test_report_answered_in_english_is_rejected(client, model_client, message, report):
    model_client.reading_response = {
        **report,
        "sky_signature": "Taurus Sun with a Leo Moon.",
        "current_pattern": "A reflective pause before a career decision.",
        "lessons_and_friction": "Balance steadiness with a need for recognition.",
        "favorable_timing": "Consider practical planning windows rather than fixed dates.",
        "lucky_practices": ["Write down one concrete next step."],
        "grounded_next_step": "Discuss the decision with one trusted person.",
        "language": "en",
        "disclaimer": "This is reflective guidance, not a prediction.",
    }
    response = _post(client, "/reading", message)

    assert response.status_code == 502
    assert response.json()["code"] == "invalid_model_response"
    assert response.json()["retryable"] is True
    assert "Taurus" not in response.text


@pytest.mark.parametrize(
    "leaked_report",
    [
        {
            **SPANISH_REPORT,
            "current_pattern": (
                "Segun el articulo de almanac.example, este patron es comun."
            ),
        },
        {
            **SPANISH_REPORT,
            "disclaimer": "Fuente: un articulo de hoy sobre los tres signos principales.",
        },
    ],
)
def test_report_with_source_metadata_is_rejected(client, model_client, leaked_report):
    model_client.reading_response = leaked_report
    response = _post(client, "/reading", "Estoy considerando un cambio de carrera.")

    assert response.status_code == 502
    assert response.json()["code"] == "invalid_model_response"
    assert "almanac.example" not in response.text
    # The client gets one repair attempt before it gives up.
    assert len(model_client.reading_calls) == 2
    assert model_client.reading_calls[1][-1]["role"] == "developer"


def test_chat_reply_with_source_metadata_is_rejected(client, model_client):
    # The fake validates like ModelClient, so a reply that leaks a source is
    # rejected at the endpoint after the single repair attempt, and the leaked
    # text never reaches the browser.
    model_client.chat_response = (
        "Per cafeastrology.com, Mercury is a review window. What feels urgent?"
    )
    response = _post(client, "/chat", "Estoy considerando un cambio de carrera.")

    assert response.status_code == 502
    assert response.json()["code"] == MODEL_RESPONSE_ERROR_CODE
    assert response.json()["retryable"] is True
    assert "cafeastrology.com" not in response.text
    assert len(model_client.chat_calls) == 2


@pytest.mark.parametrize(
    ("message", "reply"),
    [
        ("Estoy considerando un cambio de carrera.", "¿Que parte de esta decision se siente menos reversible?"),
        ("Zastanawiam się nad zmianą pracy.", "Który element tej decyzji wydaje Ci się najważniejszy?"),
        ("Sto valutando un cambiamento di lavoro.", "Quale parte di questa scelta ti sembra piu aperta?"),
    ],
)
def test_conversation_reply_in_user_language_is_accepted(
    client,
    model_client,
    message,
    reply,
):
    model_client.chat_response = reply
    response = _post(client, "/chat", message)

    assert response.status_code == 200
    assert response.json() == {"content": reply}
