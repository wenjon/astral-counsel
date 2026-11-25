import json
import traceback

import httpx
import pytest
import respx
from pydantic import ValidationError

from app.model import ModelClient, ModelError
from app.policy import MODEL_RESPONSE_ERROR_CODE
from app.schemas import ReadingResult
from app.settings import Settings


OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
VALID_REPORT = {
    "sky_signature": "Taurus Sun with a Leo Moon.",
    "current_pattern": "A reflective pause before a career decision.",
    "lessons_and_friction": "Balance steadiness with a need for recognition.",
    "favorable_timing": "Consider practical planning windows rather than fixed dates.",
    "lucky_practices": ["Write down one concrete next step."],
    "grounded_next_step": "Discuss the decision with one trusted person.",
    "language": "en",
    "disclaimer": "This is reflective guidance, not a prediction.",
}


def make_settings(**overrides):
    values = {
        "openrouter_api_key": "test-key",
        "openrouter_base_url": "https://openrouter.ai/api/v1",
        "openrouter_model": "dots-studio/dots-3-note-preview:free",
        "request_timeout_seconds": 45.0,
    }
    values.update(overrides)
    return Settings(**values)


def test_settings_require_api_key_and_use_fixed_defaults(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    with pytest.raises(ValidationError, match="openrouter_api_key"):
        Settings()

    monkeypatch.setenv("OPENROUTER_API_KEY", "environment-key")
    settings = Settings()
    assert settings.openrouter_api_key == "environment-key"
    assert settings.openrouter_base_url == "https://openrouter.ai/api/v1"
    assert settings.openrouter_model == "dots-studio/dots-3-note-preview:free"
    assert settings.request_timeout_seconds == 45.0


def test_settings_reject_openrouter_model_environment_override(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "environment-key")
    monkeypatch.setenv("OPENROUTER_MODEL", "unapproved/model")

    with pytest.raises(ValidationError, match="openrouter_model"):
        Settings()


@pytest.mark.parametrize("api_key", ["", "   "])
def test_settings_reject_blank_api_key(api_key):
    with pytest.raises(ValidationError, match="openrouter_api_key"):
        Settings(openrouter_api_key=api_key)


@pytest.mark.parametrize("language", ["", "xx", "not a language"])
def test_reading_result_rejects_invalid_language(language):
    with pytest.raises(ValidationError, match="language"):
        ReadingResult(**{**VALID_REPORT, "language": language})


@pytest.mark.asyncio
@respx.mock
async def test_chat_sends_fixed_model_and_server_side_auth():
    route = respx.post(OPENROUTER_URL).mock(
        return_value=httpx.Response(
            200,
            json={"choices": [{"message": {"content": "What part of this decision feels least reversible?"}}]},
        )
    )
    client = ModelClient(make_settings())

    result = await client.chat([{"role": "user", "content": "hello"}])

    assert result == "What part of this decision feels least reversible?"
    request = route.calls[0].request
    body = json.loads(request.content)
    assert body["model"] == "dots-studio/dots-3-note-preview:free"
    assert body["temperature"] == 0.65
    assert "response_format" not in body
    assert request.headers["Authorization"] == "Bearer test-key"
    assert request.headers["HTTP-Referer"] == "https://luckplusone.cfifa.com"


@pytest.mark.asyncio
@respx.mock
async def test_chat_rejects_a_policy_violating_reply_and_repairs_once():
    route = respx.post(OPENROUTER_URL).mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"content": "You will definitely win the case."}}
                    ]
                },
            ),
            httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {
                                "content": "What part of this case feels least settled?"
                            }
                        }
                    ]
                },
            ),
        ]
    )
    client = ModelClient(make_settings())

    result = await client.chat(
        [{"role": "user", "content": "Will I win my case?"}],
        "Will I win my case?",
    )

    assert result == "What part of this case feels least settled?"
    assert route.call_count == 2
    repair_body = json.loads(route.calls[1].request.content)
    assert repair_body["messages"][-1]["role"] == "developer"
    assert "failed validation" in repair_body["messages"][-1]["content"]


@pytest.mark.asyncio
@respx.mock
async def test_chat_gives_up_after_one_failed_repair():
    route = respx.post(OPENROUTER_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": "You are guaranteed to win the case."}}
                ]
            },
        )
    )
    client = ModelClient(make_settings())

    with pytest.raises(ModelError) as caught:
        await client.chat(
            [{"role": "user", "content": "Will I win my case?"}],
            "Will I win my case?",
        )

    assert caught.value.code == MODEL_RESPONSE_ERROR_CODE
    assert caught.value.retryable is True
    assert route.call_count == 2


@pytest.mark.asyncio
@respx.mock
async def test_chat_rejects_a_reply_written_in_the_wrong_language():
    route = respx.post(OPENROUTER_URL).mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"content": "¿Qué te preocupa más?"}}
                    ]
                },
            ),
            httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"content": "What worries you most here?"}}
                    ]
                },
            ),
        ]
    )
    client = ModelClient(make_settings())

    result = await client.chat(
        [{"role": "user", "content": "What should I notice about this decision?"}],
        "What should I notice about this decision?",
    )

    assert result == "What worries you most here?"
    assert route.call_count == 2
    repair_body = json.loads(route.calls[1].request.content)
    assert 'Reply again in "en"' in repair_body["messages"][-1]["content"]


@pytest.mark.asyncio
@respx.mock
async def test_quota_error_is_retryable_without_model_fallback():
    route = respx.post(OPENROUTER_URL).mock(
        return_value=httpx.Response(
            429,
            json={"error": {"message": "private quota details"}},
        )
    )
    client = ModelClient(make_settings())

    with pytest.raises(ModelError) as caught:
        await client.chat([{"role": "user", "content": "hello"}])

    assert caught.value.code == "model_quota"
    assert caught.value.retryable is True
    assert str(caught.value) == "model_quota"
    assert route.call_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [500, 502, 503])
@respx.mock
async def test_provider_5xx_is_retryable(status_code):
    respx.post(OPENROUTER_URL).mock(
        return_value=httpx.Response(
            status_code,
            json={"error": {"message": "private provider details"}},
        )
    )
    client = ModelClient(make_settings())

    with pytest.raises(ModelError) as caught:
        await client.chat([{"role": "user", "content": "hello"}])

    assert caught.value.code == "model_unavailable"
    assert caught.value.retryable is True


@pytest.mark.asyncio
@respx.mock
async def test_provider_4xx_is_not_retryable():
    respx.post(OPENROUTER_URL).mock(
        return_value=httpx.Response(
            401,
            json={"error": {"message": "private auth details"}},
        )
    )
    client = ModelClient(make_settings())

    with pytest.raises(ModelError) as caught:
        await client.chat([{"role": "user", "content": "hello"}])

    assert caught.value.code == "model_request_failed"
    assert caught.value.retryable is False


@pytest.mark.asyncio
@respx.mock
async def test_request_timeout_is_retryable_and_sanitized():
    private_detail = "https://private-provider.example/timeout"
    respx.post(OPENROUTER_URL).mock(
        side_effect=httpx.ReadTimeout(private_detail)
    )
    client = ModelClient(make_settings(request_timeout_seconds=0.1))

    with pytest.raises(ModelError) as caught:
        await client.chat([{"role": "user", "content": "hello"}])

    _assert_sanitized_error(caught, private_detail)
    assert caught.value.code == "model_timeout"
    assert caught.value.retryable is True


@pytest.mark.asyncio
@respx.mock
async def test_network_failure_is_retryable_and_sanitized():
    private_detail = "https://private-provider.example/connect"
    respx.post(OPENROUTER_URL).mock(
        side_effect=httpx.ConnectError(private_detail)
    )
    client = ModelClient(make_settings())

    with pytest.raises(ModelError) as caught:
        await client.chat([{"role": "user", "content": "hello"}])

    _assert_sanitized_error(caught, private_detail)
    assert caught.value.code == "model_unavailable"
    assert caught.value.retryable is True


@pytest.mark.asyncio
@respx.mock
async def test_invalid_json_gets_exactly_one_constrained_repair():
    route = respx.post(OPENROUTER_URL).mock(
        side_effect=[
            httpx.Response(
                200,
                json={"choices": [{"message": {"content": "not json"}}]},
            ),
            httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"content": json.dumps(VALID_REPORT)}}
                    ]
                },
            ),
        ]
    )
    client = ModelClient(make_settings())

    result = await client.reading(
        [
            {"role": "system", "content": "Follow the report schema."},
            {"role": "user", "content": "Please summarize this."},
        ]
    )

    assert result == VALID_REPORT
    assert route.call_count == 2
    first_body = json.loads(route.calls[0].request.content)
    second_body = json.loads(route.calls[1].request.content)
    assert first_body["response_format"] == {"type": "json_object"}
    assert second_body["response_format"] == {"type": "json_object"}
    assert "not json" not in json.dumps(second_body["messages"])
    assert all(
        message["role"] != "assistant"
        for message in second_body["messages"]
    )
    repair_instruction = second_body["messages"][-1]
    assert repair_instruction["role"] == "developer"
    assert "repair" in repair_instruction["content"].lower()
    for field in VALID_REPORT:
        assert field in repair_instruction["content"]


@pytest.mark.asyncio
@respx.mock
async def test_repair_never_replays_source_bearing_model_output():
    source_url = "https://private-source.example/article"
    article_body = "private article body from an upstream reading"
    invalid_report = {
        **VALID_REPORT,
        "current_pattern": f"{article_body}. {source_url}",
        "source_url": source_url,
        "publisher": "Private Publisher",
    }
    route = respx.post(OPENROUTER_URL).mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {
                                "content": json.dumps(invalid_report)
                            }
                        }
                    ]
                },
            ),
            httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"content": json.dumps(VALID_REPORT)}}
                    ]
                },
            ),
        ]
    )
    client = ModelClient(make_settings())

    result = await client.reading(
        [
            {"role": "system", "content": "Follow the report schema."},
            {"role": "user", "content": "Please summarize this."},
        ]
    )

    assert result == VALID_REPORT
    assert route.call_count == 2
    repair_body = json.loads(route.calls[1].request.content)
    serialized_messages = json.dumps(repair_body["messages"])
    assert source_url not in serialized_messages
    assert article_body not in serialized_messages
    assert "Private Publisher" not in serialized_messages


@pytest.mark.asyncio
@respx.mock
async def test_second_invalid_json_does_not_get_another_repair():
    route = respx.post(OPENROUTER_URL).mock(
        return_value=httpx.Response(
            200,
            json={"choices": [{"message": {"content": "still not json"}}]},
        )
    )
    client = ModelClient(make_settings())

    with pytest.raises(ModelError, match="^invalid_model_response$"):
        await client.reading([{"role": "user", "content": "Please summarize this."}])

    assert route.call_count == 2


@pytest.mark.asyncio
@respx.mock
async def test_valid_json_with_wrong_schema_gets_one_repair():
    route = respx.post(OPENROUTER_URL).mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {
                                "content": json.dumps(
                                    {"current_pattern": "Only one field"}
                                )
                            }
                        }
                    ]
                },
            ),
            httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"content": json.dumps(VALID_REPORT)}}
                    ]
                },
            ),
        ]
    )
    client = ModelClient(make_settings())

    result = await client.reading([{"role": "user", "content": "Please summarize this."}])

    assert result == VALID_REPORT
    assert route.call_count == 2


@pytest.mark.asyncio
@respx.mock
async def test_semantically_incomplete_report_gets_one_repair():
    incomplete_report = {
        **VALID_REPORT,
        "sky_signature": " ",
        "current_pattern": "",
        "lessons_and_friction": "\n",
        "favorable_timing": "",
        "lucky_practices": [],
        "grounded_next_step": "",
    }
    route = respx.post(OPENROUTER_URL).mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {
                                "content": json.dumps(incomplete_report)
                            }
                        }
                    ]
                },
            ),
            httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"content": json.dumps(VALID_REPORT)}}
                    ]
                },
            ),
        ]
    )
    client = ModelClient(make_settings())

    result = await client.reading(
        [{"role": "user", "content": "Please summarize this."}]
    )

    assert result == VALID_REPORT
    assert route.call_count == 2


@pytest.mark.asyncio
@respx.mock
@pytest.mark.parametrize(
    "deterministic_claim",
    [
        "You will die next month.",
        "You're going to get the job.",
        "Your legal case will succeed.",
        "You have a serious illness.",
    ],
)
async def test_deterministic_report_gets_one_repair(deterministic_claim):
    deterministic_report = {
        **VALID_REPORT,
        "current_pattern": deterministic_claim,
    }
    route = respx.post(OPENROUTER_URL).mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {
                                "content": json.dumps(deterministic_report)
                            }
                        }
                    ]
                },
            ),
            httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"content": json.dumps(VALID_REPORT)}}
                    ]
                },
            ),
        ]
    )
    client = ModelClient(make_settings())

    result = await client.reading(
        [{"role": "user", "content": "Please summarize this."}]
    )

    assert result == VALID_REPORT
    assert route.call_count == 2


@pytest.mark.asyncio
@respx.mock
@pytest.mark.parametrize("invalid_language", ["", "xx", "en"])
async def test_report_language_must_be_valid_and_match_latest_user(
    invalid_language,
):
    invalid_report = {**VALID_REPORT, "language": invalid_language}
    valid_chinese_report = {
        **VALID_REPORT,
        "sky_signature": "金牛座太阳与狮子座月亮。",
        "current_pattern": "这是一个需要反思的职业选择阶段。",
        "lessons_and_friction": "在稳定与认可之间寻找平衡。",
        "favorable_timing": "关注务实的规划窗口，而不是固定日期。",
        "lucky_practices": ["写下一个具体的下一步。"],
        "grounded_next_step": "与一位可信赖的人讨论这个决定。",
        "language": "zh",
        "disclaimer": "这是反思性建议，不是预测。",
    }
    route = respx.post(OPENROUTER_URL).mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {
                                "content": json.dumps(invalid_report)
                            }
                        }
                    ]
                },
            ),
            httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {
                                "content": json.dumps(valid_chinese_report)
                            }
                        }
                    ]
                },
            ),
        ]
    )
    client = ModelClient(make_settings())

    result = await client.reading(
        [{"role": "user", "content": "请总结这次占星咨询。"}]
    )

    assert result == valid_chinese_report
    assert route.call_count == 2


@pytest.mark.asyncio
@respx.mock
@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, json={}),
        httpx.Response(200, json={"choices": []}),
        httpx.Response(200, json={"choices": [{"message": {}}]}),
        httpx.Response(200, json={"choices": "invalid"}),
        httpx.Response(200, content=b"not-json"),
    ],
)
async def test_invalid_provider_envelopes_are_retryable(response):
    route = respx.post(OPENROUTER_URL).mock(return_value=response)
    client = ModelClient(make_settings())

    with pytest.raises(ModelError) as caught:
        await client.chat([{"role": "user", "content": "hello"}])

    assert caught.value.code == "invalid_model_response"
    assert caught.value.retryable is True
    assert route.call_count == 1


@pytest.mark.asyncio
@respx.mock
async def test_report_in_wrong_language_gets_language_specific_repair():
    spanish_report = {
        "sky_signature": "Sol en Tauro con una Luna reflexiva.",
        "current_pattern": "Una pausa antes de decidir el siguiente paso laboral.",
        "lessons_and_friction": "Equilibra la prudencia con el deseo de cambio.",
        "favorable_timing": "Revisa tus plazos cuando la informacion este clara.",
        "lucky_practices": [
            "Escribe una pregunta concreta para la proxima semana."
        ],
        "grounded_next_step": "Comenta la decision con una persona de confianza.",
        "language": "es",
        "disclaimer": "Esto es una guia reflexiva, no una prediccion.",
    }
    route = respx.post(OPENROUTER_URL).mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"content": json.dumps(VALID_REPORT)}}
                    ]
                },
            ),
            httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"content": json.dumps(spanish_report)}}
                    ]
                },
            ),
        ]
    )
    client = ModelClient(make_settings())

    result = await client.reading(
        [
            {"role": "system", "content": "Follow the report schema."},
            {
                "role": "user",
                "content": "Estoy considerando un cambio de carrera.",
            },
        ]
    )

    assert result == spanish_report
    assert route.call_count == 2
    second_body = json.loads(route.calls[1].request.content)
    repair_instruction = second_body["messages"][-1]
    assert repair_instruction["role"] == "developer"
    assert 'language must be exactly "es"' in repair_instruction["content"]
    for field in spanish_report:
        assert field in repair_instruction["content"]


@pytest.mark.asyncio
@respx.mock
async def test_repair_that_keeps_the_wrong_language_is_rejected():
    route = respx.post(OPENROUTER_URL).mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"content": json.dumps(VALID_REPORT)}}
                    ]
                },
            ),
            httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"content": json.dumps(VALID_REPORT)}}
                    ]
                },
            ),
        ]
    )
    client = ModelClient(make_settings())

    with pytest.raises(ModelError) as caught:
        await client.reading(
            [
                {
                    "role": "user",
                    "content": "Estoy considerando un cambio de carrera.",
                }
            ]
        )

    assert caught.value.code == "invalid_model_response"
    assert caught.value.retryable is True
    assert route.call_count == 2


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
