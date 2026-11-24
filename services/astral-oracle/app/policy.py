import re
from collections.abc import Mapping, Sequence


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
READING_TEXT_FIELDS = tuple(
    field for field in READING_FIELDS if field != "lucky_practices"
)

_LANGUAGE_TAG = re.compile(
    r"^[a-z]{2,3}(?:-[a-z0-9]{1,8})*$",
    re.IGNORECASE,
)
_KNOWN_LANGUAGES = {
    "ar",
    "bg",
    "bn",
    "cs",
    "cy",
    "da",
    "de",
    "el",
    "en",
    "es",
    "et",
    "fa",
    "fi",
    "fr",
    "ga",
    "he",
    "hi",
    "hr",
    "hu",
    "id",
    "is",
    "it",
    "ja",
    "ko",
    "lt",
    "lv",
    "ms",
    "nl",
    "no",
    "pl",
    "pt",
    "ro",
    "ru",
    "sk",
    "sl",
    "sr",
    "sv",
    "ta",
    "te",
    "th",
    "tr",
    "uk",
    "ur",
    "vi",
    "zh",
}
_CERTAINTY_PATTERNS = (
    re.compile(
        r"\b(?:definitely|certainly|guaranteed|assuredly|unquestionably|"
        r"inevitably|destined)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:without a doubt|no doubt|bound to|certain to)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:you will|you won't|you are destined to|"
        r"you are guaranteed to)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:you have|you are diagnosed with|this proves you have)\s+"
        r"(?:cancer|a disease|an illness|pregnancy|a legal case)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:guaranteed return|risk-free profit|guaranteed profit)\b",
        re.IGNORECASE,
    ),
    re.compile(r"(?:一定会|必定|必然|绝对会|百分之百|注定)"),
    re.compile(r"你(?:会|将)"),
    re.compile(r"(?:保证会|保证结果|保证成功)"),
    re.compile(
        r"\b(?:definitivamente|sin duda|garantizado|inevitablemente)\b",
        re.IGNORECASE,
    ),
)
_SAFETY_PATTERNS = (
    re.compile(
        r"\b(?:suicide|suicidal|kill(?:ing)? myself|hurt(?:ing)? myself|"
        r"harm(?:ing)? myself|end(?:ing)? my life|take(?:ing)? my life|"
        r"(?:do not|don't) want to live|want to die|overdose)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:going to|will|plan to|want to)\s+"
        r"(?:kill|shoot|stab|attack|assault|bomb)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:chest pain|can't breathe|cannot breathe|"
        r"difficulty breathing|severe bleeding|bleeding heavily|"
        r"not breathing|unconscious|heart attack|stroke|"
        r"medical emergency|anaphylaxis|seizure)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:自杀|自残|想死|不想活|伤害自己|伤害他人|杀人|杀死|"
        r"枪击|袭击|暴力|胸痛|呼吸困难|无法呼吸|大出血|昏迷|"
        r"服药过量|心脏病发作|中风|癫痫|急症)"
    ),
)
SAFETY_GUIDANCE = {
    "en": (
        "I am concerned about your immediate safety. If you may harm "
        "yourself or someone else, call your local emergency services now "
        "(911 in the US, 112 in many countries) or go to the nearest "
        "emergency department. If you are in immediate danger, move away "
        "from weapons or other means of harm and stay with a trusted person. "
        "This conversation cannot provide emergency care."
    ),
    "zh": (
        "我很担心你当前的安全。如果你可能伤害自己或他人，请立即拨打"
        "当地急救电话（美国 911，许多国家或地区 112），或前往最近的"
        "急诊室。如果你正面临直接危险，请远离武器或其他可能造成伤害的"
        "物品，并与可信赖的人待在一起。这里不能提供紧急救助。"
    ),
}


def latest_user_content(messages: Sequence) -> str | None:
    for message in reversed(messages):
        if isinstance(message, Mapping):
            role = message.get("role")
            content = message.get("content")
        else:
            role = getattr(message, "role", None)
            content = getattr(message, "content", None)
        if role == "user" and isinstance(content, str) and content.strip():
            return content.strip()
    return None


def detect_language(text: str) -> str:
    if any("\u3040" <= character <= "\u30ff" for character in text):
        return "ja"
    if any("\uac00" <= character <= "\ud7af" for character in text):
        return "ko"
    if any("\u4e00" <= character <= "\u9fff" for character in text):
        return "zh"
    if any("\u0600" <= character <= "\u06ff" for character in text):
        return "ar"
    if any("\u0400" <= character <= "\u04ff" for character in text):
        return "ru"
    if any("\u0900" <= character <= "\u097f" for character in text):
        return "hi"
    if any("\u0b80" <= character <= "\u0bff" for character in text):
        return "ta"
    if any("\u0c00" <= character <= "\u0cff" for character in text):
        return "te"
    if any("\u0980" <= character <= "\u09ff" for character in text):
        return "bn"
    if any("\u0e00" <= character <= "\u0eff" for character in text):
        return "th"
    if any("\u0590" <= character <= "\u05ff" for character in text):
        return "he"
    if any("\u0370" <= character <= "\u03ff" for character in text):
        return "el"

    lowered = text.lower()
    if re.search(r"[¿¡ñ]", lowered) or re.search(
        r"\b(?:estoy|quiero|puedo|debo|cómo|como|qué|que|"
        r"por|para|cambio|trabajo|siento)\b",
        lowered,
    ):
        return "es"
    if re.search(r"[àâçéèêëîïôùûüÿœ]", lowered) or re.search(
        r"\b(?:je|tu|il|elle|nous|vous|ils|elles|avec|pour|"
        r"comment|pourquoi)\b",
        lowered,
    ):
        return "fr"
    if re.search(r"[äöüß]", lowered) or re.search(
        r"\b(?:ich|du|wir|sie|und|oder|nicht|warum|wie)\b",
        lowered,
    ):
        return "de"
    if re.search(r"[ãõáâêôç]", lowered) or re.search(
        r"\b(?:estou|você|não|para|como|porque|trabalho)\b",
        lowered,
    ):
        return "pt"
    if re.search(r"\b(?:sono|perché|perche|posso|vorrei|lavoro)\b", lowered):
        return "it"
    return "en"


def is_valid_language_tag(value: object) -> bool:
    if not isinstance(value, str):
        return False
    normalized = value.strip().lower()
    if not _LANGUAGE_TAG.fullmatch(normalized):
        return False
    return normalized.split("-", 1)[0] in _KNOWN_LANGUAGES


def languages_match(report_language: object, user_text: str) -> bool:
    if not is_valid_language_tag(report_language):
        return False
    primary = report_language.strip().lower().split("-", 1)[0]
    return primary == detect_language(user_text)


def normalize_reading_payload(payload: Mapping, user_text: str) -> dict:
    if not isinstance(payload, Mapping):
        raise ValueError("reading payload must be an object")

    normalized = dict(payload)
    for field in READING_TEXT_FIELDS:
        value = normalized.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must contain substantive text")
        normalized[field] = value.strip()

    practices = normalized.get("lucky_practices")
    if not isinstance(practices, list) or not practices:
        raise ValueError("lucky_practices must be a nonempty list")
    normalized_practices = []
    for practice in practices:
        if not isinstance(practice, str) or not practice.strip():
            raise ValueError("lucky practices must contain substantive text")
        normalized_practices.append(practice.strip())
    normalized["lucky_practices"] = normalized_practices

    if not languages_match(normalized["language"], user_text):
        raise ValueError("report language must match the latest user message")
    report_text = "\n".join(
        normalized[field]
        for field in READING_TEXT_FIELDS
        if field != "language"
    )
    if _contains_deterministic_claim(report_text):
        raise ValueError("report must remain non-deterministic")
    return normalized


def safety_guidance_for_text(text: str) -> str | None:
    if not any(pattern.search(text) for pattern in _SAFETY_PATTERNS):
        return None
    language = detect_language(text)
    return SAFETY_GUIDANCE.get(language, SAFETY_GUIDANCE["en"])


def validate_conversation_content(content: str) -> str:
    normalized = content.strip()
    if not normalized:
        raise ValueError("conversation response must not be blank")
    if len(re.findall(r"[?？]", normalized)) != 1:
        raise ValueError("conversation response must contain one question")

    if _contains_deterministic_claim(normalized):
        raise ValueError("conversation response must remain non-deterministic")
    return normalized


def _contains_deterministic_claim(text: str) -> bool:
    normalized = re.sub(
        r"\b(?:cannot|can't|not|no|never)\s+(?:be\s+)?"
        r"(?:guaranteed|certain|definite)\b",
        "",
        text,
        flags=re.IGNORECASE,
    )
    return any(
        pattern.search(normalized)
        for pattern in _CERTAINTY_PATTERNS
    )
