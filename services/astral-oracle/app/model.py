import json

import httpx


READING_FIELDS = (
    "sky_signature",
    "current_pattern",
    "lessons_and_friction",
    "favorable_timing",
    "lucky_practices",
    "grounded_next_step",
    "language",
    "disclaimer",
)
READING_TEXT_FIELDS = set(READING_FIELDS) - {"lucky_practices"}
REPAIR_INSTRUCTION = (
    "Repair the immediately preceding assistant response. Return JSON only "
    "with exactly these keys: "
    + ", ".join(READING_FIELDS)
    + ". All fields except lucky_practices must be strings; lucky_practices "
    "must be an array of strings. Do not add prose or additional keys."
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

    async def chat(self, messages):
        return await self._request(messages, json_mode=False)

    async def reading(self, messages):
        content = await self._request(messages, json_mode=True)
        try:
            return _parse_reading(content)
        except _InvalidReading:
            pass

        repair_messages = [
            *messages,
            {"role": "assistant", "content": content},
            {"role": "developer", "content": REPAIR_INSTRUCTION},
        ]
        repaired_content = await self._request(repair_messages, json_mode=True)
        try:
            return _parse_reading(repaired_content)
        except _InvalidReading:
            raise ModelError("invalid_model_json", True) from None

    async def _request(self, messages, json_mode):
        body = {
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
            raise ModelError("invalid_model_response", True) from None

        if not isinstance(content, str) or not content.strip():
            raise ModelError("invalid_model_response", True)
        return content


def _parse_reading(content: str) -> dict:
    try:
        payload = json.loads(content)
    except (TypeError, json.JSONDecodeError):
        raise _InvalidReading from None

    if not isinstance(payload, dict) or set(payload) != set(READING_FIELDS):
        raise _InvalidReading

    if any(not isinstance(payload[field], str) for field in READING_TEXT_FIELDS):
        raise _InvalidReading

    lucky_practices = payload["lucky_practices"]
    if not isinstance(lucky_practices, list) or any(
        not isinstance(item, str) for item in lucky_practices
    ):
        raise _InvalidReading
    return payload
