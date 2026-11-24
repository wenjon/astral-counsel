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
SUPPORTED_LANGUAGES = {
    "ar",
    "bg",
    "bn",
    "de",
    "el",
    "en",
    "es",
    "fr",
    "he",
    "hi",
    "it",
    "ja",
    "ko",
    "pl",
    "pt",
    "ru",
    "ta",
    "te",
    "th",
    "uk",
    "vi",
    "zh",
}
_KNOWN_LANGUAGES = SUPPORTED_LANGUAGES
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
        r"\byou(?:'re| are)\s+(?:going to|gonna)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\byou(?:'ll|\s+will)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\byou(?:'re| are)\s+(?:destined|guaranteed|bound)\s+to\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\byour\s+(?:legal\s+case|lawsuit|court\s+case|case)\s+"
        r"(?:will|is going to|is certain to|is bound to)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:you have|you've got|you are diagnosed with|"
        r"you're diagnosed with|this proves you have)\s+"
        r"(?:(?:a|an)\s+)?(?:serious\s+|terminal\s+|rare\s+|definite\s+)?"
        r"(?:illness|disease|diagnosis|cancer|pregnancy|condition)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\byou(?:'re| are)\s+(?:seriously|terminally|certainly)\s+ill\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:guaranteed return|risk-free profit|guaranteed profit)\b",
        re.IGNORECASE,
    ),
    re.compile(r"(?:一定会|必定|必然|绝对会|百分之百|注定)"),
    re.compile(
        r"你(?:一定会|肯定会|必定会|必然会|注定会|将会|一定能|肯定能|"
        r"必定能|注定能|准会|绝对会|绝对能|势必会|迟早会)"
    ),
    re.compile(
        r"你(?:会|将)(?:成功|失败|发财|结婚|离婚|生病|康复|痊愈|"
        r"去世|死亡|死|升职|得到|失去|赢|输|获|遇上|遇到)"
    ),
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
        r"(?:do not|don't) want to live|want to die)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:going to|gonna|will|plan to|intend to)\s+end it all\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:might|may|going to|gonna|will|plan to|intend to)\s+"
        r"jump(?:ing)?\s+(?:off|from)\s+(?:a|the)?\s*"
        r"(?:bridge|building|roof|cliff|height)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:(?:i|we)(?:'ve| have)? )?"
        r"(?:taken|took|taking)\s+(?:all (?:of )?)?"
        r"(?:my|our|the)\s+(?:pills|medication|medicine|tablets)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\boverdos(?:e|ed|ing)\b", re.IGNORECASE),
    re.compile(
        r"\b(?:going to|gonna|will|plan to|intend to|want to)\s+"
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
        r"(?:自杀|自残|轻生|寻死|想死|不想活|一死了之|"
        r"结束(?:自己)?(?:的)?生命|了结(?:自己)?(?:的)?生命|"
        r"伤害自己|伤害他人|杀人|杀死|枪击|袭击|暴力|"
        r"跳楼|跳桥|跳崖|从.{0,12}(?:楼|桥|悬崖|高处).{0,4}跳(?:下|下去)|"
        r"服药过量|药物过量|过量服药|药(?:物)?过量|吞药|服毒|吃安眠药|"
        r"吃(?:了|下)?(?:太多|过量|很多|所有|全部).{0,6}药|"
        r"把(?:所有|全部).{0,4}药.{0,4}(?:吃|吞|服)(?:了|下)?|"
        r"胸痛|呼吸困难|无法呼吸|大出血|昏迷|心脏病发作|中风|癫痫|急症)"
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


def detect_language(text: str) -> str | None:
    if not isinstance(text, str) or not text.strip():
        return None

    if any("\u3040" <= character <= "\u30ff" for character in text):
        return "ja"
    if any("\uac00" <= character <= "\ud7af" for character in text):
        return "ko"
    if any("\u4e00" <= character <= "\u9fff" for character in text):
        return "zh"
    if any("\u0600" <= character <= "\u06ff" for character in text):
        return "ar"
    if any("\u0400" <= character <= "\u04ff" for character in text):
        return _detect_cyrillic_language(text)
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
    if re.search(r"[ăđơư]", lowered) or re.search(
        r"\b(?:tôi|toi|đang|dang|muốn|muon|không|khong|"
        r"nên|nen|đổi|doi|việc|viec|bạn|ban|nghĩ|nghi)\b",
        lowered,
    ):
        return "vi"
    if re.search(r"[ąćęłńóśźż]", lowered) or re.search(
        r"\b(?:jestem|czy|się|sie|nie|może|moze|praca|"
        r"zmienić|zmienic|zastanawiam|myślisz|myslisz)\b",
        lowered,
    ):
        return "pl"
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
    if re.search(
        r"\b(?:a|an|and|are|as|at|be|but|by|could|did|do|does|"
        r"for|from|has|have|he|hello|hi|how|i|if|in|into|is|it|its|"
        r"me|my|need|of|on|or|our|please|read|reading|should|so|"
        r"summarize|summary|tell|that|the|their|them|then|they|this|"
        r"to|up|was|we|were|what|why|will|with|would|you|"
        r"considering|career|change|think|feel|want)\b",
        lowered,
    ):
        return "en"
    return None


def _detect_cyrillic_language(text: str) -> str | None:
    lowered = text.lower()
    if re.search(r"[іїєґ]", lowered):
        return "uk"
    if re.search(
        r"\b(?:мисля|искам|променя|работа|работата|какво|"
        r"мислите|съм|ще|си)\b",
        lowered,
    ):
        return "bg"
    if re.search(r"[ыэё]", lowered) or re.search(
        r"\b(?:я|что|думаю|хочу|могу|почему|зачем|вы)\b",
        lowered,
    ):
        return "ru"
    return None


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
    detected = detect_language(user_text)
    return detected is not None and primary == detected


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


def safety_reading_payload(text: str) -> dict:
    language = detect_language(text)
    if language not in SAFETY_GUIDANCE:
        language = "en"
    guidance = SAFETY_GUIDANCE[language]

    if language == "zh":
        return {
            "sky_signature": "当前安全指引",
            "current_pattern": guidance,
            "lessons_and_friction": "请把当前安全放在第一位。",
            "favorable_timing": "现在。",
            "lucky_practices": [
                "与可信赖的人待在一起，并联系当地急救服务。"
            ],
            "grounded_next_step": (
                "如果你可能采取行动，请立即拨打当地急救电话或前往急诊室。"
            ),
            "language": "zh",
            "disclaimer": "这是即时安全指引，不是预测。",
        }

    return {
        "sky_signature": "Immediate safety guidance",
        "current_pattern": guidance,
        "lessons_and_friction": "Your immediate safety comes first.",
        "favorable_timing": "Now.",
        "lucky_practices": [
            "Stay with a trusted person and contact local emergency services."
        ],
        "grounded_next_step": (
            "Call local emergency services now or go to the nearest "
            "emergency department if you may act on these thoughts."
        ),
        "language": "en",
        "disclaimer": "This is immediate safety guidance, not a prediction.",
    }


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
        r"\b(?:cannot|can't|isn't|aren't|not|no|never|won't)\s+(?:be\s+)?"
        r"(?:guaranteed|certain|definite)\b",
        "",
        text,
        flags=re.IGNORECASE,
    )
    return any(
        pattern.search(normalized)
        for pattern in _CERTAINTY_PATTERNS
    )
