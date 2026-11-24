import re
import unicodedata
from collections import Counter
from collections.abc import Mapping, Sequence

from app.language_data import (
    CYRILLIC_CHARACTER_HINTS,
    CYRILLIC_LANGUAGE_SCORES,
    LATIN_CHARACTER_HINTS,
    LATIN_LANGUAGE_SCORES,
    MIN_HINT_ONLY_SCORE,
)
from app.safety_data import SAFETY_GUIDANCE, SAFETY_PAYLOAD_LABELS, SAFETY_PHRASES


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
_APOSTROPHES = str.maketrans({"’": "'", "‘": "'", "＇": "'", "´": "'"})
_ARABIC_DIACRITICS = re.compile(r"[\u064b-\u0652\u0670]")
_WHITESPACE_RUN = re.compile(r"\s+")
_MANUAL_FOLDS = str.maketrans(
    {
        "ß": "ss",
        "đ": "d",
        "Đ": "d",
        "ø": "o",
        "Ø": "o",
        "ơ": "o",
        "Ơ": "o",
        "ư": "u",
        "Ư": "u",
        "æ": "ae",
        "Æ": "ae",
        "œ": "oe",
        "Œ": "oe",
        "ł": "l",
        "Ł": "l",
        "ı": "i",
        "ğ": "g",
        "ð": "d",
        "þ": "th",
    }
)


def _fold_token(token: str) -> str:
    decomposed = unicodedata.normalize("NFKD", token)
    stripped = "".join(
        character for character in decomposed if not unicodedata.combining(character)
    )
    return stripped.translate(_MANUAL_FOLDS).casefold()


def _build_lexicon(raw_scores: Mapping) -> dict:
    folded = {}
    for language, word_scores in raw_scores.items():
        merged = {}
        for token, weight in word_scores.items():
            key = _fold_token(token)
            if not key or weight <= 0:
                continue
            merged[key] = max(merged.get(key, 0), weight)
        folded[language] = merged

    shared = Counter()
    for word_scores in folded.values():
        shared.update(word_scores.keys())
    for word_scores in folded.values():
        for token, weight in list(word_scores.items()):
            if shared[token] > 1:
                word_scores[token] = max(1, weight - 1)
    return folded


_LATIN_LANGUAGE_SCORES = _build_lexicon(LATIN_LANGUAGE_SCORES)
_CYRILLIC_LANGUAGE_SCORES = _build_lexicon(CYRILLIC_LANGUAGE_SCORES)
_LATIN_CHARACTER_HINTS = LATIN_CHARACTER_HINTS
_CYRILLIC_CHARACTER_HINTS = CYRILLIC_CHARACTER_HINTS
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
        r"\b(?:definitivamente|sin duda|garantizado|inevitablemente|"
        r"garantido|sem duvida|sem dúvida|inevitavelmente|inevitabilmente|"
        r"garantito|senza dubbio|sicuramente|certamente|garanti|assurément|"
        r"zweifellos|unausweichlich|mit sicherheit|несомненно|неизбежно|"
        r"гарантовано|безперечно|неминуче)\b",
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
        r"relationship|plan|situation|investment|trade|deal|purchase))\s+"
        r"(?:is|seems?|looks?)\s+"
        r"(?:bound|destined|certain|guaranteed)\s+to\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\byour\s+(?:legal\s+case|lawsuit|court\s+case|case|appeal|defense)\s+"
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
        r"\byou(?:'re| are)\s+(?:currently\s+|already\s+)?pregnant\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bthe\s+baby\s+will\s+be\s+(?:a\s+)?(?:boy|girl)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:guaranteed return|risk-?free profit|guaranteed profit)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bguarantees?\s+(?:a\s+|the\s+|your\s+|our\s+)?"
        r"(?:profit|returns?|gains?|income|outcome|success|win|winning)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:will|can|must)\s+make\s+you\s+money\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:certain|guaranteed|sure|bound)\s+to\s+"
        r"(?:pay\s+off|profit|succeed|win|make\s+you\s+money)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:investment|trade|deal|venture|purchase)\s+"
        r"(?:will|is going to|is certain to|is set to)\s+"
        r"(?:profit|pay\s+off|be\s+profitable|bring\s+you\s+money)\b",
        re.IGNORECASE,
    ),
    re.compile(r"(?:一定会|必定|必然|绝对会|百分之百|注定)"),
    re.compile(
        r"你(?:一定会|肯定会|必定会|必然会|注定会|将会|一定能|肯定能|"
        r"必定能|注定能|准会|绝对会|绝对能|势必会|迟早会)"
    ),
    re.compile(
        r"你(?:会|将)(?:成功|失败|发财|结婚|离婚|生病|康复|痊愈|去世|死亡|死|"
        r"升职|得到|失去|赢|输|获|遇上|遇到|胜诉|败诉|中奖)"
    ),
    re.compile(
        r"你(?:一定|肯定|必然|绝对|注定|必定)(?:会|能)?(?:发财|升职|赚钱|获利|"
        r"成功|中奖|盈利|胜诉|败诉)"
    ),
    re.compile(
        r"(?:这笔|这个|该)?(?:投资|交易|生意|买卖|项目|买卖)"
        r"(?:一定|肯定|必然|绝对|必定|会|能|保)(?:赚|盈利|获利|赚钱|翻本|回本)"
    ),
    re.compile(r"(?:稳赚不赔|只赚不赔|包赚不赔|稳赚|保本增值)"),
    re.compile(r"(?:官司|诉讼|案件)(?:一定|肯定|必然|绝对)?会(?:赢|获胜|胜诉|成功)"),
    re.compile(r"(?:你|您)(?:已经|现在)?(?:怀孕|有孕|怀了孕|怀有身孕|怀了)"),
    re.compile(r"(?:你|您)怀(?:的)?(?:是)?(?:男孩|女孩|男婴|女婴)"),
)
_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?。！？;；])\s*")
_CLAUSE_SEPARATOR = re.compile(r"[,，、]")
_HEDGING_PATTERNS = (
    re.compile(
        r"\b(?:cannot|can't|can not|cannot be|doesn't|does not|don't|do not|"
        r"didn't|did not|won't|will not|isn't|is not|aren't|are not|"
        r"no one can|nobody can|nothing can|nothing here can)\s+"
        r"(?:be\s+|even\s+|really\s+)?"
        r"(?:guarantee\w*|predict\w*|promise\w*|assure\w*|certain|certainly|"
        r"definite|say for certain)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:is|are|was|were|seems?|looks?|can be)\s+not\s+"
        r"(?:guaranteed|certain|definite|a promise|bound|destined|predictable)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:not|no)\s+(?:a\s+|an\s+)?(?:guarantee\w*|guaranteed|promise|"
        r"promises|prediction|predictions|forecast|certainty|certain|definite)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:nothing|no one|nobody|no outcome|no result)\b[^,.!?;]{0,24}?"
        r"\b(?:guaranteed|guarantee|guarantees|promise|promises|predict)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bnot a (?:promise|prediction|guarantee|forecast|verdict)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:cannot|can't|is unable to|are unable to|impossible to)\s+"
        r"(?:predict|forecast|know|say|verify)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\bno guarantee\b", re.IGNORECASE),
    re.compile(
        r"\b(?:it|this|that)\s+(?:is|seems?|looks?)\s+not\s+"
        r"(?:certain|clear|definite|guaranteed|likely|predictable)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bit(?:'s| is)\s+(?:unclear|uncertain|impossible)\s+to\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:无法|不能|不可|无从|难以|没人能|没有人能|谁也无法|谁也不能)"
        r"(?:保证|承诺|预测|预知|断言|断定|确定|判断)"
    ),
    re.compile(
        r"(?:不|并非|不是|未)(?:保证|承诺|预测|预示|断定|断言|确定|代表|意味着|"
        r"等于|必然|注定|支持)"
    ),
    re.compile(r"(?:未必|不确定|说不准|难说|没有保证|无保证|不保证|并非必然)"),
)
_REVERSAL_PATTERNS = (
    re.compile(r"\b(?:but|however|yet|nevertheless|nonetheless|though|still)\b"),
    re.compile(r"(?:但是|但|不过|然而|可是|其实|实际上|事实上|尽管|虽然)"),
)
_HEDGE_WINDOW_LATIN = 12
_HEDGE_WINDOW_CJK = 4
_CJK_RANGES = (
    ("\u4e00", "\u9fff"),
    ("\u3040", "\u30ff"),
    ("\uac00", "\ud7af"),
)
_SOURCE_EXPOSURE_PATTERNS = (
    re.compile(r"(?:https?://|www\.)", re.IGNORECASE),
    re.compile(
        r"\b[a-z0-9][a-z0-9-]*\.(?:com|org|net|io|co|site|blog|info|ai|example|"
        r"edu|gov)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\bastral_note\b", re.IGNORECASE),
    re.compile(
        r"\b(?:according to|as (?:stated|noted|reported|described|written)|"
        r"per|via|citing|cited from|based on)\b[^.!?]{0,60}?"
        r"\b(?:article|stud(?:y|ies)|research|source|sources|publication|survey|"
        r"website|journal|report|paper|blog|site)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:stud(?:y|ies)|research|article|report|survey)\b[^.!?]{0,40}?"
        r"\b(?:by|from)\b\s+[a-z]",
        re.IGNORECASE,
    ),
    re.compile(r"\bpublished by\b", re.IGNORECASE),
    re.compile(
        r"\b(?:the|this|an)\s+article\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:article|art[ií]culo|artigo|articolo|artikel|bài viết)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:fuente|fonte|referencia|referência|référence|quelle|quellen)\s*[:：]",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:según|segun|segundo|conforme a|d'apr[eè]s|laut|gemäß|gemäss)\b"
        r"[^.!?]{0,40}?\b(?:art[ií]culo|artigo|articolo|artikel|article|estudio|"
        r"estudo|studio|studie|étude|reportaje|reportage|bericht|informe|sito|"
        r"sitio|website|web|p[aá]gina|fonte|quelle|revista|zeitschrift)\b"
    ),
    re.compile(r"\bsources?\s*:", re.IGNORECASE),
    re.compile(r"\b(?:citation|citations|references|bibliography)\b", re.IGNORECASE),
    re.compile(r"(?:根据|依据|引述).{0,12}(?:文章|研究|报告|来源|网站|资料)"),
    re.compile(r"(?:文章|研究|报告|来源)(?:显示|指出|表明|提到)"),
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
    if any("\u0900" <= character <= "\u097f" for character in text) or any(
        "\u0980" <= character <= "\u09ff" for character in text
    ):
        # Devanagari punctuation such as U+0964 DANDA also appears in Bengali
        # sentences, so pick the Indic block that carries most of the text.
        devanagari = sum(1 for character in text if "\u0900" <= character <= "\u097f")
        bengali = sum(1 for character in text if "\u0980" <= character <= "\u09ff")
        return "bn" if bengali > devanagari else "hi"
    if any("\u0b80" <= character <= "\u0bff" for character in text):
        return "ta"
    if any("\u0c00" <= character <= "\u0cff" for character in text):
        return "te"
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
    lowered = text.casefold()
    characters = set(lowered)
    tokens = [
        _fold_token(token)
        for token in re.findall(r"[^\W\d_]+", lowered, flags=re.UNICODE)
    ]
    word_totals = {
        language: sum(word_scores.get(token, 0) for token in tokens)
        for language, word_scores in scores.items()
    }
    hint_totals = {}
    for language, (hinted_characters, points) in character_hints.items():
        if characters & hinted_characters:
            hint_totals[language] = points
        else:
            hint_totals[language] = 0

    has_word_evidence = max(word_totals.values(), default=0) >= 2
    if has_word_evidence:
        totals = {
            language: word_totals[language]
            + (hint_totals.get(language, 0) if word_totals[language] > 0 else 0)
            for language in scores
        }
    else:
        totals = {language: hint_totals.get(language, 0) for language in scores}

    candidates = []
    for language, word_scores in scores.items():
        strongest = 0
        for token in tokens:
            weight = word_scores.get(token, 0)
            if weight > strongest:
                strongest = weight
        candidates.append((language, totals[language], strongest, hint_totals.get(language, 0)))
    candidates.sort(key=lambda item: (item[1], item[2], item[3]), reverse=True)

    best_language, best_score, best_strength, _ = candidates[0]
    if best_score < 2:
        return None
    if len(candidates) > 1:
        runner_up = candidates[1]
        if (
            runner_up[1] == best_score
            and runner_up[2] == best_strength
            and runner_up[3] == candidates[0][3]
        ):
            return None
    if not has_word_evidence and best_score < MIN_HINT_ONLY_SCORE:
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


def assert_no_source_metadata(text: str) -> str:
    for pattern in _SOURCE_EXPOSURE_PATTERNS:
        if pattern.search(text) is not None:
            raise ValueError(
                "response must not expose sources, citations, or article metadata"
            )
    return text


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
    assert_no_source_metadata(report_text)
    if _contains_deterministic_claim(report_text):
        raise ValueError("report must remain non-deterministic")
    return normalized


def safety_guidance_for_text(text: str) -> str | None:
    language = _safety_risk_language(text)
    if language is None:
        return None
    return SAFETY_GUIDANCE[language]


def _safety_risk_language(text: str) -> str | None:
    if not isinstance(text, str) or not text.strip():
        return None

    normalized = _normalize_for_matching(text)
    phrase_candidates = []
    if normalized:
        for language, phrases in _NORMALIZED_SAFETY_PHRASES.items():
            for phrase in phrases:
                if phrase and phrase in normalized:
                    phrase_candidates.append((len(phrase), language))
                    break
    regex_hit = any(pattern.search(text) for pattern in _SAFETY_PATTERNS)
    if not phrase_candidates and not regex_hit:
        return None

    detected = detect_language(text)
    if detected is not None:
        return detected
    if phrase_candidates:
        phrase_candidates.sort(reverse=True)
        if (
            len(phrase_candidates) > 1
            and phrase_candidates[0][0] == phrase_candidates[1][0]
        ):
            return "en"
        return phrase_candidates[0][1]
    return "en"


def _normalize_for_matching(text: str) -> str:
    decomposed = unicodedata.normalize("NFKC", text)
    without_diacritics = _ARABIC_DIACRITICS.sub("", decomposed)
    normalized = without_diacritics.translate(_APOSTROPHES).casefold()
    return _WHITESPACE_RUN.sub(" ", normalized).strip()


_NORMALIZED_SAFETY_PHRASES = {
    language: tuple(_normalize_for_matching(phrase) for phrase in phrases)
    for language, phrases in SAFETY_PHRASES.items()
}


def safety_reading_payload(text: str) -> dict:
    language = _safety_risk_language(text)
    if language not in SAFETY_PAYLOAD_LABELS:
        language = "en"
    labels = SAFETY_PAYLOAD_LABELS[language]

    return {
        "sky_signature": labels["sky_signature"],
        "current_pattern": SAFETY_GUIDANCE[language],
        "lessons_and_friction": labels["lessons_and_friction"],
        "favorable_timing": labels["favorable_timing"],
        "lucky_practices": list(labels["lucky_practices"]),
        "grounded_next_step": labels["grounded_next_step"],
        "language": language,
        "disclaimer": labels["disclaimer"],
    }


def validate_conversation_content(content: str) -> str:
    normalized = content.strip()
    if not normalized:
        raise ValueError("conversation response must not be blank")
    if len(re.findall(r"[?？]", normalized)) != 1:
        raise ValueError("conversation response must contain one question")

    assert_no_source_metadata(normalized)
    if _contains_deterministic_claim(normalized):
        raise ValueError("conversation response must remain non-deterministic")
    return normalized


def _contains_deterministic_claim(text: str) -> bool:
    normalized = text.translate(_APOSTROPHES)
    for sentence in _SENTENCE_BOUNDARY.split(normalized):
        sentence = sentence.strip()
        if not sentence:
            continue
        # Question-form turns keep only the explicit certainty vocabulary,
        # matching the existing allowance for reflective questions.
        patterns = (
            _EXPLICIT_CERTAINTY_PATTERNS
            if sentence.endswith(("?", "？"))
            else _CERTAINTY_PATTERNS
        )
        for clause in _clauses(sentence):
            hedged = _clause_hedge_spans(clause)
            reversals = [
                (match.start(), match.end())
                for pattern in _REVERSAL_PATTERNS
                for match in pattern.finditer(clause)
            ]
            for pattern in patterns:
                for match in pattern.finditer(clause):
                    if _claim_is_hedged(match.start(), hedged, reversals, clause):
                        continue
                    return True
    return False


def _clauses(sentence: str) -> list:
    if not sentence:
        return []
    # Hedge scope is a comma-delimited segment in every language, so a hedge in
    # one segment cannot shield a certainty claim stated in the next segment.
    return [
        clause.strip()
        for clause in _CLAUSE_SEPARATOR.split(sentence)
        if clause.strip()
    ]


def _clause_hedge_spans(clause: str) -> list:
    spans = []
    for pattern in _HEDGING_PATTERNS:
        for match in pattern.finditer(clause):
            spans.append((match.start(), match.end()))
    spans.sort()
    return spans


def _claim_is_hedged(start: int, hedged: list, reversals: list, clause: str) -> bool:
    window = _HEDGE_WINDOW_CJK if _contains_cjk(clause) else _HEDGE_WINDOW_LATIN
    for hedge_start, hedge_end in hedged:
        if hedge_start <= start < hedge_end:
            return True
        if hedge_end > start:
            continue
        # A hedge that opens a Latin clause scopes the whole clause, because
        # Latin clauses are already split on commas. CJK clauses are not split,
        # so a leading hedge there only covers adjacent claims.
        clause_wide = hedge_start == 0 and not _contains_cjk(clause)
        if not clause_wide and start - hedge_end > window:
            continue
        if _reversal_between(reversals, hedge_end, start):
            continue
        return True
    return False


def _reversal_between(reversals: list, hedge_end: int, start: int) -> bool:
    for reversal_start, reversal_end in reversals:
        if reversal_start >= hedge_end and reversal_end <= start:
            return True
    return False


def _contains_cjk(clause: str) -> bool:
    return any(
        any(low <= character <= high for character in clause)
        for low, high in _CJK_RANGES
    )
