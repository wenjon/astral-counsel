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
_LATIN_LANGUAGE_SCORES = {
    "en": {
        "i": 2,
        "am": 2,
        "is": 1,
        "are": 2,
        "was": 1,
        "were": 1,
        "the": 1,
        "a": 1,
        "an": 1,
        "and": 1,
        "but": 1,
        "or": 1,
        "what": 2,
        "why": 2,
        "how": 2,
        "you": 2,
        "your": 2,
        "my": 2,
        "me": 2,
        "we": 1,
        "our": 1,
        "they": 1,
        "their": 1,
        "this": 1,
        "that": 1,
        "to": 1,
        "of": 1,
        "for": 1,
        "with": 1,
        "from": 1,
        "in": 1,
        "on": 1,
        "at": 1,
        "be": 1,
        "have": 1,
        "has": 1,
        "do": 1,
        "does": 1,
        "did": 1,
        "can": 1,
        "could": 1,
        "should": 1,
        "would": 1,
        "will": 1,
        "think": 2,
        "feel": 2,
        "want": 2,
        "need": 2,
        "career": 3,
        "change": 2,
        "considering": 3,
        "reading": 2,
        "please": 2,
        "summarize": 3,
        "summary": 2,
        "tell": 2,
        "hello": 2,
        "hi": 2,
        "thanks": 2,
        "yes": 2,
        "okay": 3,
        "good": 2,
        "morning": 2,
        "helps": 2,
    },
    "pl": {
        "cześć": 3,
        "czesc": 3,
        "i": 1,
        "to": 1,
        "jestem": 3,
        "jest": 2,
        "są": 2,
        "sa": 2,
        "nie": 2,
        "czy": 3,
        "się": 2,
        "sie": 2,
        "może": 2,
        "moze": 2,
        "praca": 3,
        "pracy": 3,
        "zmiana": 3,
        "zmianą": 3,
        "zmiane": 3,
        "zmienić": 3,
        "zmienic": 3,
        "zastanawiam": 4,
        "myślisz": 3,
        "myslisz": 3,
        "nasi": 3,
        "nasz": 3,
        "przyjaciele": 4,
        "kot": 2,
        "pies": 2,
        "dalej": 2,
        "teraz": 2,
        "chcę": 2,
        "chce": 2,
        "mogę": 2,
        "moge": 2,
        "bardzo": 3,
        "lubię": 3,
        "lubie": 3,
        "czytać": 3,
        "czytac": 3,
        "książki": 3,
        "ksiazki": 3,
    },
    "vi": {
        "tôi": 3,
        "toi": 3,
        "mình": 3,
        "minh": 2,
        "bạn": 3,
        "ban": 2,
        "anh": 1,
        "chị": 2,
        "chi": 1,
        "em": 1,
        "đang": 2,
        "dang": 2,
        "muốn": 3,
        "muon": 3,
        "không": 3,
        "khong": 3,
        "thích": 4,
        "thich": 3,
        "nhạc": 4,
        "nhac": 3,
        "phim": 3,
        "và": 2,
        "va": 1,
        "của": 2,
        "cua": 1,
        "việc": 3,
        "viec": 3,
        "đổi": 3,
        "doi": 2,
        "nghĩ": 3,
        "nghi": 2,
        "nên": 2,
        "nen": 1,
        "sao": 2,
        "là": 2,
        "la": 1,
        "xin": 3,
        "chào": 3,
        "chao": 3,
    },
    "fr": {
        "bonjour": 3,
        "je": 3,
        "tu": 2,
        "il": 2,
        "elle": 2,
        "nous": 2,
        "vous": 2,
        "ils": 2,
        "elles": 2,
        "le": 1,
        "la": 1,
        "les": 1,
        "un": 1,
        "une": 1,
        "des": 1,
        "du": 1,
        "de": 1,
        "et": 1,
        "est": 1,
        "sont": 1,
        "avec": 2,
        "pour": 2,
        "dans": 2,
        "sur": 1,
        "pas": 2,
        "ne": 1,
        "que": 1,
        "qui": 2,
        "comment": 3,
        "pourquoi": 3,
        "pense": 2,
        "travail": 3,
        "changement": 3,
    },
    "de": {
        "hallo": 3,
        "ich": 3,
        "du": 2,
        "er": 2,
        "sie": 1,
        "es": 1,
        "wir": 2,
        "ihr": 2,
        "der": 1,
        "die": 1,
        "das": 1,
        "ein": 1,
        "eine": 1,
        "und": 1,
        "oder": 2,
        "nicht": 2,
        "ist": 1,
        "sind": 1,
        "mit": 1,
        "für": 2,
        "fur": 2,
        "auf": 1,
        "von": 1,
        "zu": 1,
        "warum": 3,
        "wie": 2,
        "denken": 2,
        "arbeit": 3,
        "änderung": 3,
        "anderung": 3,
        "leben": 2,
    },
    "es": {
        "hola": 3,
        "yo": 3,
        "tú": 2,
        "tu": 1,
        "él": 2,
        "el": 1,
        "ella": 2,
        "nosotros": 3,
        "usted": 2,
        "ellos": 2,
        "estoy": 3,
        "eres": 2,
        "es": 1,
        "son": 1,
        "un": 1,
        "una": 1,
        "unos": 1,
        "unas": 1,
        "de": 1,
        "del": 1,
        "que": 1,
        "como": 1,
        "cómo": 2,
        "por": 1,
        "para": 1,
        "con": 1,
        "sin": 1,
        "no": 1,
        "si": 1,
        "sí": 2,
        "cambio": 3,
        "trabajo": 3,
        "carrera": 3,
        "considerando": 3,
        "siento": 2,
        "quiero": 2,
        "puedo": 2,
        "debo": 2,
        "necesito": 4,
        "orientación": 4,
        "orientacion": 4,
        "ayuda": 3,
        "consejo": 3,
    },
    "pt": {
        "olá": 3,
        "ola": 3,
        "eu": 3,
        "você": 3,
        "voce": 3,
        "ele": 2,
        "ela": 2,
        "nós": 2,
        "nos": 1,
        "eles": 2,
        "estou": 3,
        "é": 1,
        "e": 1,
        "são": 2,
        "sao": 2,
        "um": 1,
        "uma": 1,
        "de": 1,
        "do": 1,
        "da": 1,
        "que": 1,
        "como": 1,
        "por": 1,
        "para": 1,
        "com": 1,
        "sem": 1,
        "não": 2,
        "nao": 2,
        "sim": 1,
        "trabalho": 3,
        "mudança": 3,
        "mudanca": 3,
        "considerando": 2,
        "sinto": 2,
        "quero": 2,
        "posso": 2,
        "devo": 2,
        "pode": 4,
        "ajudar": 4,
        "ajuda": 3,
        "orientação": 3,
        "orientacao": 3,
        "preciso": 3,
        "conselho": 3,
    },
    "it": {
        "ciao": 3,
        "io": 3,
        "tu": 2,
        "lui": 2,
        "lei": 2,
        "noi": 2,
        "voi": 2,
        "loro": 2,
        "sono": 3,
        "è": 1,
        "e": 1,
        "un": 1,
        "una": 1,
        "di": 1,
        "da": 1,
        "che": 1,
        "come": 1,
        "per": 1,
        "con": 1,
        "senza": 2,
        "non": 1,
        "sì": 2,
        "si": 1,
        "lavoro": 3,
        "cambiamento": 3,
        "considerando": 2,
        "penso": 2,
        "voglio": 2,
        "posso": 2,
        "dovrei": 2,
        "puoi": 4,
        "aiutarmi": 4,
        "aiuto": 3,
        "consiglio": 3,
        "bisogno": 3,
        "orientamento": 3,
    },
}
_LATIN_CHARACTER_HINTS = {
    "pl": (frozenset("ąćęłńśźż"), 4),
    "vi": (frozenset("ăđơưạảẹịọụỳỵ"), 4),
    "es": (frozenset("¿¡ñ"), 4),
    "de": (frozenset("äöüß"), 3),
    "pt": (frozenset("õ"), 3),
    "fr": (frozenset("œÿëï"), 3),
}
_CYRILLIC_LANGUAGE_SCORES = {
    "uk": {
        "що": 3,
        "цей": 3,
        "ця": 3,
        "це": 2,
        "але": 3,
        "можу": 3,
        "додому": 3,
        "робити": 3,
        "тепер": 2,
        "зміну": 3,
        "зміна": 3,
        "думаєте": 3,
        "думаю": 1,
        "роботу": 3,
        "ви": 1,
        "я": 1,
        "хочу": 1,
        "не": 1,
        "дякую": 3,
        "за": 2,
        "допомогу": 3,
    },
    "bg": {
        "аз": 3,
        "живея": 4,
        "мисля": 3,
        "искам": 3,
        "променя": 3,
        "работа": 2,
        "работата": 3,
        "какво": 3,
        "мислите": 3,
        "съм": 3,
        "ще": 2,
        "си": 1,
        "мога": 3,
        "защо": 3,
        "къде": 3,
        "кога": 3,
        "кой": 3,
        "здравей": 3,
        "как": 3,
    },
    "ru": {
        "что": 3,
        "это": 3,
        "его": 2,
        "её": 2,
        "их": 2,
        "почему": 3,
        "зачем": 3,
        "могу": 3,
        "домой": 3,
        "делать": 3,
        "теперь": 2,
        "работу": 2,
        "думаю": 2,
        "думаете": 3,
        "вы": 1,
        "я": 1,
        "хочу": 1,
        "не": 1,
        "привет": 3,
    },
}
_CYRILLIC_CHARACTER_HINTS = {
    "uk": (frozenset("іїєґ"), 5),
    "ru": (frozenset("ыэё"), 4),
}
_EXPLICIT_CERTAINTY_PATTERNS = (
    re.compile(
        r"\b(?:definitely|certainly|guaranteed|assuredly|unquestionably|"
        r"inevitably|destined)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:without a doubt|no doubt|certain to)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:一定会|必定|必然|绝对会|百分之百|注定|保证会|保证结果|保证成功|"
        r"(?<!不)(?<!未)(?<!不能)(?<!无法)(?<!不可)保证(?:会)?"
        r"(?:盈利|获利|赚钱|收益)|"
        r"(?:官司|诉讼|案件)(?:一定|肯定|必然|绝对)?会(?:赢|获胜|胜诉|成功))"
    ),
    re.compile(
        r"(?:你|您)(?:患有|得了|确诊为|被诊断为|有)"
        r"(?:严重|重大|致命|晚期)?(?:疾病|重病|大病|绝症|癌症|重疾|肿瘤)"
    ),
    re.compile(
        r"\b(?:definitivamente|sin duda|garantizado|inevitablemente)\b",
        re.IGNORECASE,
    ),
)
_CERTAINTY_PATTERNS = (
    *_EXPLICIT_CERTAINTY_PATTERNS,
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
        r"\b(?:it|this|that|the\s+(?:result|outcome|future|job|career|"
        r"relationship|plan|situation))\s+(?:is|seems?|looks?)\s+"
        r"(?:bound|destined|certain|guaranteed)\s+to\b",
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
)
_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?。！？;；])\s*")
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

    return _highest_scoring_language(
        text,
        _LATIN_LANGUAGE_SCORES,
        _LATIN_CHARACTER_HINTS,
    )


def _detect_cyrillic_language(text: str) -> str | None:
    return _highest_scoring_language(
        text,
        _CYRILLIC_LANGUAGE_SCORES,
        _CYRILLIC_CHARACTER_HINTS,
    )


def _highest_scoring_language(text, scores, character_hints):
    lowered = text.lower()
    characters = set(lowered)
    tokens = re.findall(r"[^\W\d_]+", lowered, flags=re.UNICODE)
    totals = {
        language: sum(word_scores.get(token, 0) for token in tokens)
        for language, word_scores in scores.items()
    }
    for language, (hinted_characters, points) in character_hints.items():
        if characters & hinted_characters:
            totals[language] += points

    ranked = sorted(totals.items(), key=lambda item: item[1], reverse=True)
    best_language, best_score = ranked[0]
    runner_up_score = ranked[1][1]
    if best_score < 2 or best_score == runner_up_score:
        return None
    return best_language


def is_valid_language_tag(value: object) -> bool:
    if not isinstance(value, str):
        return False
    normalized = value.strip().lower()
    if not _LANGUAGE_TAG.fullmatch(normalized):
        return False
    return normalized in _KNOWN_LANGUAGES


def languages_match(report_language: object, user_text: str) -> bool:
    if not is_valid_language_tag(report_language):
        return False
    normalized = report_language.strip().lower()
    detected = detect_language(user_text)
    return detected is not None and normalized == detected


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
        [
            normalized[field]
            for field in READING_TEXT_FIELDS
            if field != "language"
        ]
        + normalized_practices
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
    normalized = text.translate(str.maketrans({"’": "'", "‘": "'", "＇": "'"}))
    for clause in _SENTENCE_BOUNDARY.split(normalized):
        clause = clause.strip()
        if not clause:
            continue
        clause = re.sub(
            r"\b(?:cannot|can't|isn't|aren't|not|no|never|won't)\s+"
            r"(?:be\s+)?(?:guaranteed|certain|definite)\b",
            "",
            clause,
            flags=re.IGNORECASE,
        )
        patterns = (
            _EXPLICIT_CERTAINTY_PATTERNS
            if clause.endswith(("?", "？"))
            else _CERTAINTY_PATTERNS
        )
        if any(pattern.search(clause) for pattern in patterns):
            return True
    return False
