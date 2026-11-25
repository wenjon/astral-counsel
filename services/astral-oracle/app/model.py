import json

import httpx

from app.policy import (
    MODEL_RESPONSE_ERROR_CODE,
    READING_FIELDS,
    detect_language,
    latest_user_content,
    normalize_reading_payload,
    validate_conversation_content,
)


REPAIR_INSTRUCTION_LEAD = (
    "The previous assistant response failed validation and was discarded. "
    "Repair the report without repeating or referencing the discarded output. "
    "Return JSON only with exactly these keys: "
    + ", ".join(READING_FIELDS)
    + ". Every text field must contain substantive nonblank text, including "
    "language and disclaimer. lucky_practices must be a nonempty array of "
    "nonblank strings. "
)
REPAIR_INSTRUCTION_LANGUAGE_RULE = (
    "language must be a valid language tag matching the latest user message, "
    "and every text field must stay in that same language. Do not add prose or "
    "additional keys."
)
REPAIR_INSTRUCTION = (
    REPAIR_INSTRUCTION_LEAD + REPAIR_INSTRUCTION_LANGUAGE_RULE
)


def _repair_instruction(user_text: str) -> str:
    detected = detect_language(user_text)
    if detected is None:
        return REPAIR_INSTRUCTION
    return (
        REPAIR_INSTRUCTION_LEAD
        + f'language must be exactly "{detected}" because the latest user '
        "message is written in that language, and every text field must stay "
        "in that same language. Keep every field non-deterministic: "
        "no promises or guarantees about outcomes, health, legal or financial "
        "results. Never cite articles, sources, websites, or publication "
        "metadata. Do not add prose or additional keys."
    )


def _chat_repair_instruction(user_text: str) -> str:
    detected = detect_language(user_text)
    if detected is None:
        return (
            "The previous assistant reply failed validation and was discarded. "
            "Reply again in the language of the latest user message, with "
            "exactly one question, without promises or guarantees about "
            "outcomes or safety, and without citing articles, sources, or "
            "websites."
        )
    return (
        "The previous assistant reply failed validation and was discarded. "
        f'Reply again in "{detected}", the language of the latest user '
        "message, with exactly one question, without promises or guarantees "
        "about outcomes or safety, and without citing articles, sources, or "
        "websites."
    )


class ModelError(Exception):
    def __init__(self, code: str, retryable: bool):
        self.code = code
        self.retryable = retryable
        super().__init__(code)


class _InvalidReading(ValueError):
    pass


class ModelClient:
    def __init__(self, settings):
        self.settings = settings

    async def chat(self, messages, user_text: str | None = None):
        content = await self._request(messages, json_mode=False)
        target = user_text if user_text is not None else (
            latest_user_content(messages) or ""
        )
        if _conversation_is_acceptable(content, target):
            return content

        repair_messages = [
            *messages,
            {"role": "developer", "content": _chat_repair_instruction(target)},
        ]
        repaired = await self._request(repair_messages, json_mode=False)
        if _conversation_is_acceptable(repaired, target):
            return repaired
        raise ModelError(MODEL_RESPONSE_ERROR_CODE, True)

    async def reading(self, messages):
        user_text = latest_user_content(messages)
        if user_text is None:
            raise ModelError(MODEL_RESPONSE_ERROR_CODE, True)

        content = await self._request(messages, json_mode=True)
        try:
            return _parse_reading(content, user_text)
        except _InvalidReading:
            pass

        repair_messages = [
            *messages,
            {"role": "developer", "content": _repair_instruction(user_text)},
        ]
        repaired_content = await self._request(repair_messages, json_mode=True)
        try:
            return _parse_reading(repaired_content, user_text)
        except _InvalidReading:
            raise ModelError(MODEL_RESPONSE_ERROR_CODE, True) from None

    async def _request(self, messages, json_mode):
        body = {
            # The settings carry exactly one model, and the validator in
            # app.settings refuses any other value, so this request can never be
            # pointed at a different model.
            "model": self.settings.openrouter_model,
            "messages": messages,
            "temperature": 0.65,
        }
        if json_mode:
            body["response_format"] = {"type": "json_object"}

        headers = {
            "Authorization": f"Bearer {self.settings.openrouter_api_key}",
            "HTTP-Referer": "https://luckplusone.cfifa.com",
            "X-Title": "LuckPlusOne Astral Counsel",
        }
        try:
            async with httpx.AsyncClient(
                timeout=self.settings.request_timeout_seconds
            ) as client:
                response = await client.post(
                    (
                        f"{self.settings.openrouter_base_url.rstrip('/')}"
                        "/chat/completions"
                    ),
                    headers=headers,
                    json=body,
                )
        except httpx.TimeoutException:
            raise ModelError("model_timeout", True) from None
        except httpx.HTTPError:
            raise ModelError("model_unavailable", True) from None

        if response.status_code == 429:
            raise ModelError("model_quota", True)
        if response.status_code >= 500:
            raise ModelError("model_unavailable", True)
        if response.status_code >= 400:
            raise ModelError("model_request_failed", False)

        try:
            envelope = response.json()
            content = envelope["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, ValueError):
            raise ModelError(MODEL_RESPONSE_ERROR_CODE, True) from None

        if not isinstance(content, str) or not content.strip():
            raise ModelError(MODEL_RESPONSE_ERROR_CODE, True)
        return content


def _parse_reading(content: str, user_text: str) -> dict:
    try:
        payload = json.loads(content)
    except (TypeError, json.JSONDecodeError):
        raise _InvalidReading from None

    if not isinstance(payload, dict) or set(payload) != set(READING_FIELDS):
        raise _InvalidReading

    try:
        return normalize_reading_payload(payload, user_text)
    except ValueError:
        raise _InvalidReading


def _conversation_is_acceptable(content: str, user_text: str) -> bool:
    try:
        validate_conversation_content(content, user_text)
    except ValueError:
        return False
    return True
