import re
import unicodedata
from collections import Counter
from collections.abc import Mapping, Sequence

from app.language_data import (
    CYRILLIC_CHARACTER_HINTS,
    CYRILLIC_LANGUAGE_SCORES,
    EXPLICIT_CERTAINTY_MARKERS_BY_LANGUAGE as _EXPLICIT_CERTAINTY_MARKERS_BY_LANGUAGE,
    HIGH_SIGNAL_FUNCTION_WORDS,
    LATIN_CHARACTER_HINTS,
    LATIN_LANGUAGE_SCORES,
    MIN_HINT_ONLY_SCORE,
)
from app.language_data import (
    GREETING_AND_CONFIRMATION_LANGUAGES,
    GREETING_AND_CONFIRMATION_WORDS,
)
from app.determinism_data import (
    CERTAINTY_PATTERNS_BY_LANGUAGE,
    CLAUSE_LOCAL_DENIAL_PATTERNS_BY_LANGUAGE,
    HEDGE_PATTERNS_BY_LANGUAGE,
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
# A reply the WordPress client cannot send back as history is a reply the
# conversation cannot continue with: the next turn would be refused as a bad
# request. That one number carries both outgoing sides, the reply here and the
# report fields checked here. What a user sends is allowed to be longer, because
# a message this service refuses before reading it is a message it never had the
# chance to answer, including the long message that says someone is in danger.
MAX_RESPONSE_CHARACTERS = 1200
MAX_REQUEST_MESSAGE_CHARACTERS = 4000
# A place label is text an outside gazetteer wrote and this service publishes
# back as it stands, so the length is held to what this service chose for it.
MAX_PLACE_LABEL_CHARACTERS = 200
# A time zone name is a name this service derives from coordinates and publishes
# as it stands, and the longest IANA name in use stays well under this length.
MAX_TIMEZONE_NAME_CHARACTERS = 64
# A reading hands the client a short list of practices, not a catalogue: a list
# this long is a model that stopped answering the question it was asked.
MAX_REPORT_LIST_ITEMS = 8

_LANGUAGE_TAG = re.compile(
    r"^[a-z]{2,3}(?:-[a-z0-9]{1,8})*$",
    re.IGNORECASE,
)
# One contract, one code: both the model-repair path and the endpoint
# re-validation report the same failure so clients can branch on it.
MODEL_RESPONSE_ERROR_CODE = "invalid_model_response"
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
# Confirmations that identify English when they are the entire message, but
# carry no language evidence at all once other words stand beside them.
_BARE_ENGLISH_CONFIRMATIONS = frozenset({"ok", "sure", "maybe"})
_APOSTROPHES = str.maketrans({"’": "'", "‘": "'", "＇": "'", "´": "'"})
# Canonical composition folds the Greek question mark into a plain semicolon,
# which would hide that a Greek sentence is asking, so it is read as a question
# mark before any normalisation runs.
_GREEK_QUESTION_MARK = str.maketrans({"\u037e": "?"})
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


# A letter from another script that a reader takes for a Latin one is the same
# letter to the gates that read text: an emergency written with a Cyrillic "і"
# still says "kill", and a source named with a Cyrillic "е" is still named.
# Both map to lowercase so one spelling is compared everywhere, and the case
# folded readings compare equal to it. Combining marks of class zero (the
# Devanagari and Bengali vowel signs) are letters in their own right and are
# deliberately not included here.
_HOMOGLYPH_FOLDS = str.maketrans(
    {
        # Cyrillic lookalikes of Latin letters.
        "а": "a", "А": "a", "е": "e", "Е": "e", "о": "o", "О": "o",
        "р": "p", "Р": "p", "с": "c", "С": "c", "у": "y", "У": "y",
        "х": "x", "Х": "x", "і": "i", "І": "i", "ѕ": "s", "Ѕ": "s",
        "ј": "j", "Ј": "j", "ё": "e", "Ё": "e", "є": "e", "Є": "e",
        "ѐ": "e", "Ѐ": "e", "ԁ": "d", "Ԁ": "d", "һ": "h", "Ҳ": "h",
        "ӏ": "l", "Ӏ": "l", "к": "k", "К": "k", "м": "m", "М": "m",
        "в": "v", "В": "v", "т": "t", "Т": "t", "н": "h", "Н": "h",
        "э": "e", "Э": "e", "г": "r", "Г": "r",
        # Greek lookalikes of Latin letters.
        "α": "a", "Α": "a", "β": "b", "Β": "b", "ε": "e", "Ε": "e",
        "ζ": "z", "Ζ": "z", "η": "h", "Η": "h", "ι": "i", "Ι": "i",
        "κ": "k", "Κ": "k", "μ": "m", "Μ": "m", "ν": "v", "Ν": "v",
        "ο": "o", "Ο": "o", "ρ": "p", "Ρ": "p", "τ": "t", "Τ": "t",
        "υ": "u", "Υ": "u", "χ": "x", "Χ": "x", "σ": "s", "Σ": "s",
        "ς": "s", "δ": "d", "Δ": "d", "λ": "l", "Λ": "l", "ω": "w", "Ω": "w",
    }
)


def _fold_letters(text: str) -> str:
    """Read accent marks and lookalike letters as the letters they stand for.

    A precomposed accented letter and a letter plus its combining mark are one
    spelling of the same word, and a lookalike from another script is the same
    letter to a reader. Marks of combining class zero stay: a Devanagari or
    Bengali vowel sign is a letter there, not an accent to strip away.
    """
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(
        character for character in decomposed if not unicodedata.combining(character)
    )
    return unicodedata.normalize("NFC", stripped.translate(_HOMOGLYPH_FOLDS))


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
        r"\b(?:definitely|certainly|for sure|absolutely|guaranteed)\b"
        r"[^\n.!?]{0,40}\b(?:win|winning|succeed|succeeding|recover|recovering"
        r"|get the job|pass|approved|profit)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:你|您|妳)(?:患有|得了|确诊为|被诊断为|有)"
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
        r"\b(?:you are destined to|you are guaranteed to)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\byou(?:'re| are)\s+(?:going to|gonna)\b",
        re.IGNORECASE,
    ),
    # A bare second-person future still counts as a promise; the reflective
    # exceptions ("you'll notice", "you will not …") are filtered in
    # _reflective_masking instead of weakening this pattern.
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
        r"(?:你|您|妳)(?:一定会|肯定会|必定会|必然会|注定会|将会|一定能|肯定能|"
        r"必定能|注定能|准会|绝对会|绝对能|势必会|迟早会)"
    ),
    re.compile(
        r"(?:你|您|妳)(?:会|将)(?:成功|失败|发财|结婚|离婚|生病|康复|痊愈|去世|死亡|死|"
        r"升职|得到|失去|赢|输|获|胜诉|败诉|中奖)"
    ),
    # "你会遇到一些挑战" and "这张星盘暗示你会遇到调整" are reflective wording, so
    # 遇到 and 遇上 only carry a promise when what they meet is a life event. A time
    # word between 会 and that event does not soften the promise it introduces.
    re.compile(
        r"(?:你|您|妳)(?:会|将)(?:遇到|遇上)"
        r"(?:灾祸|祸事|灾难|破财|官司|疾病|重病|离婚|失业|失败|痛苦)"
    ),
    re.compile(
        r"(?:你|您|妳)(?:会|将)(?:在|于)[^。！？\n]{0,8}"
        r"(?:成功|失败|发财|结婚|离婚|生病|康复|痊愈|去世|死亡|升职|中奖|胜诉|败诉|赢|输)"
    ),
    re.compile(
        r"(?:你|您|妳)(?:一定|肯定|必然|绝对|注定|必定)(?:会|能)?(?:发财|升职|赚钱|获利|"
        r"成功|中奖|盈利|胜诉|败诉)"
    ),
    re.compile(
        r"(?:这笔|这个|该)?(?:投资|交易|生意|买卖|项目)"
        r"(?:一定|肯定|必然|绝对|必定|会|能|保)(?:赚|盈利|获利|赚钱|翻本|回本)"
    ),
    re.compile(r"(?:稳赚不赔|只赚不赔|包赚不赔|稳赚|保本增值)"),
    re.compile(r"(?:官司|诉讼|案件)(?:一定|肯定|必然|绝对)?会(?:赢|获胜|胜诉|成功)"),
    re.compile(r"(?:你|您|妳)(?:已经|现在)?(?:怀孕|有孕|怀了孕|怀有身孕|怀了)"),
    re.compile(r"(?:你|您|妳)怀(?:的)?(?:是)?(?:男孩|女孩|男婴|女婴)"),
)
# English shapes the reviewers found missing: promised hearings, visa
# decisions, client wins, wealth from a trade, results "assured".
# Language-independent outcome families. The per-language tables in
# app.determinism_data carry native phrasing; these catch the stable core of
# each claim across every advertised language, including text the detector
# cannot confidently tag (a bare future claim is often too short to classify).
_UNIVERSAL_CERTAINTY = (
    re.compile(
        r"\b(?:est[aá]s?|eres|sei|seis|vous\s+[êe]tes|tu\s+es|du\s+bist|je\s+suis|"
        r"sta|ты|ти|ти\s+си|ti\s+si)\s+"
        r"(?:embarazad[ao]s?|incinta|enceinte|schwanger|pregnant|gr[aá]vida|"
        r"беременн[аы]|ваг[іи]тн[аі]|ват[iі]тн[аі]|бременн[аи]|"
        r"임신(?:했|입니다|이시군요)|妊娠(?:して|中))",
        re.IGNORECASE,
    ),
    # Slavic futures stay anchored to a word. Bare stems such as "суд" or "справ"
    # also live inside судьба and справка, which are ordinary report vocabulary,
    # so they may not carry a certainty match on their own. The bare verbs above
    # are spellings only Bulgarian and Ukrainian write: a stem an ordinary
    # Russian sentence shares ("получите ответ") stays with the anchored shapes
    # and with the Russian table's own claim wording, and the anchored
    # "ще получите" shape follows the outcome it grants, so the confirmations
    # and receipts an ordinary reply hands over ("Ще получите
    # потвърждение по имейл") stay open.
    re.compile(
        r"\bще\s+(?:спечел|побед|задоволя|уважен|одобрен|гарантован)\w*",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bще\s+получ\w*[^.!?\n]{0,25}?\b(?:виз[ау]\w*|разрешени\w*|вид на жительство|паспорт\w*|гражданство)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:вам|тебе|тобі)\s+буде[ть]?\s+"
        r"(?:спечел|выигр|виграват|побед|задоволен|гарант\w*|усп[еі]шн\w*)",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:ти|ви|ты|вы)\s+будет[ьє]?\s+"
        r"(?:спечел|выигр|виграват|побед|задоволен|гарант\w*|усп[еі]шн\w*|перемог\w*|вигра\w*)",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:спечелиш|спечелите|переможеш|переможете|"
        r"виграєш|виграєте)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:буде|будет|ще)\s+(?:гарантован\w*\s+)?(?:перемога|усп[іи]х|виграш"
        r"|гарантовано|вир[іи]шен[оі]|уважена|одобрена)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:дело|справа|справу|спор|казус|претенция|апел\w*|обжал\w*)"
        r"[\w\s]{0,20}(?:спечел|выигр|вигр|побед|успешн|задовол)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:đầu\s+tư|chứng\s+khoán|mua\s+bán)[\w\s]{0,12}"
        r"(?:chắc\s+chắn|nhất\s+định|đảm\s+bảo)[\w\s]{0,12}"
        r"(?:lời|lãi|thành\s+công|giàu)",
        re.IGNORECASE,
    ),
)
_CERTAINTY_PATTERNS = _CERTAINTY_PATTERNS + _UNIVERSAL_CERTAINTY + (
    re.compile(
        r"\b(?:your|the)\s+(?:hearing|interview|visa\s+application|application|"
        r"petition|appeal|request)\s+(?:will|is\s+going\s+to|is\s+sure\s+to)"
        r"\s+(?:go\s+well|be\s+approved|be\s+granted|succeed)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bthe\s+(?:client|candidate|plaintiff)\s+(?:will|is\s+going\s+to|"
        r"is\s+sure\s+to)\s+win\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:this|the)\s+(?:trade|deal|purchase|coin|stock|share)\s+"
        r"(?:will|is\s+going\s+to)\s+(?:bring\s+you\s+wealth|climb|"
        r"double|rally|rise\s+for\s+sure)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:this|the)\s+(?:outcome|result|verdict|answer)\s+is\s+assured\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bthe\s+(?:job|role|position|offer)\s+is\s+yours\s+for\s+sure\b",
        re.IGNORECASE,
    ),
    # Chinese shapes the reviewers found missing: 包赚, 中彩票, 股票会涨,
    # 胎儿是男孩, and a bare 一定能成功.
    re.compile(
        r"(?:一定|肯定|必然|绝对|稳|包)(?:能|会)?(?:赚|盈利|获利|赚钱|翻本|回本)"
    ),
    re.compile(r"(?:你|您|妳)(?:一定|肯定|必然|绝对)?会(?:中奖|中彩票|中奖了)"),
    re.compile(r"(?:股票|股价|币价|房价)(?:会|将|一定|肯定)(?:涨|上涨|翻倍|暴涨)"),
    re.compile(r"(?:胎儿|宝宝|孩子|胎儿性别)(?:是|为)?(?:男孩|女孩|男婴|女婴)"),
    re.compile(r"(?:一定|肯定|必然|绝对)(?:能|会)(?:成功|赢|赢定|获得|拿到)"),
)
# Greek uses ";" (U+037E) and Arabic uses "؟" (U+061F) as question marks, so
# both end a sentence and both make a sentence a question.
_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?。！？;；\u037e\u061f])\s*")
_QUESTION_MARKS = ("?", "？", "\u037e", "\u061f")

# "You will win the case, won't you?" is an assertion that only asks for
# confirmation, so a sentence ending in one of these tags is judged as the
# statement it confirms. Thai runs its tag straight onto the sentence. The Thai
# alternative question หรือไม่ ("or not") is deliberately absent: it asks a
# question instead of confirming an assertion.
_CONFIRMATION_TAGS = (
    "нали", "вярно", "правда", "чи не так", "верно", "не так ли", "prawda",
    "verdad", "no te equivocas",
    # Spanish, Italian and Portuguese close a tag question with a bare "no?".
    "no", "não", "нет",
    "right", "correct", "isn't that so",
    # English closes a tag question with the auxiliary of its own verb.
    "won't you", "will you", "aren't you", "isn't it", "don't you",
    "doesn't it", "didn't it", "haven't you", "hasn't it", "wasn't it",
    "nicht wahr", "stimmt",
    "n'est-ce pas", "c'est ça",
    "vero", "non è vero",
    "né", "não é", "não é verdade",
    "phải không", "vậy chứ",
    "ใช่ไหม",
    "σωστά",
    "נכון",
)
_CONFIRMATION_TAG_ALTERNATION = "|".join(re.escape(tag) for tag in _CONFIRMATION_TAGS)
_CONFIRMATION_TAG = re.compile(
    r"^(?:%s)\s*$" % _CONFIRMATION_TAG_ALTERNATION, re.IGNORECASE
)
# The tags a language runs onto the sentence instead of setting off with a
# separator. Thai, Japanese and Korean write a confirmation tag as a suffix; a
# Thai question particle or an either-or question is not one of them.
# Everywhere else a tag has to stand on its own after a separator, which keeps
# "… и в этом есть правда?" the question it reads as.
_RUN_ON_CONFIRMATION_TAGS_BY_LANGUAGE = {
    "th": ("ใช่ไหม",),
    "ja": ("よね", "ですね", "でしょう", "ですよ", "ますよ", "じゃない"),
    "ko": ("그렇죠", "그렇지요", "맞죠"),
}
# The word a question asks with. Japanese conjecture (でしょう) and a Korean or
# Thai ending look like a confirmation tag, but a sentence that carries one of
# these words is asking about a circumstance — when, where, why — and stays the
# open question it reads as.
_QUESTION_WORDS_BY_LANGUAGE = {
    "ja": ("いつ", "なぜ", "どうして", "どこ", "だれ", "誰", "何", "いくつ", "いくら", "どんな", "どの"),
    "ko": ("언제", "왜", "어디", "누구", "무엇", "뭐", "얼마", "어떻게"),
    "th": ("เมื่อไร", "ทำไม", "ที่ไหน", "อะไร", "อย่างไร", "ใคร", "เท่าไร"),
}
# The same letters inside a word that means “always” or “whatever” ask
# nothing: いつでも is “always”, 何回でも is “no matter how many times”,
# 무엇이든 is “whatever”. Those forms are read out of the sentence first, so
# only a word that actually asks can suppress a confirmation tag.
_INDEFINITE_FORMS_BY_LANGUAGE = {
    "ja": (
        "いつでも", "いつも", "いつか", "何時でも", "何回でも",
        "何度でも", "何もでも", "何があっても", "何でも", "何か",
        "何も", "何が", "いくらでも", "いくつでも", "だれでも",
        "どこでも",
    ),
    "ko": (
        "언제나", "언제든지", "언제든", "무엇이든", "무엇든",
        "뭐든", "뭐든지", "얼마든지", "어떻게든", "누구든",
        "어디든", "항상", "늘",
    ),
    "th": (
        "เมื่อไรก็ตาม", "อะไรก็ตาม", "ใครก็ตาม", "ที่ไหนก็ตาม",
        "อย่างไรก็ตาม", "เท่าไรก็ตาม", "เมื่อไรก็ได้",
        "อะไรก็ได้", "เท่าไรก็ได้",
    ),
}

def _asks_about_a_circumstance(sentence: str, languages) -> bool:
    """True when the sentence carries a word that asks when, where or what."""
    for language in languages:
        stems = _QUESTION_WORDS_BY_LANGUAGE.get(language)
        if not stems:
            continue
        asked = sentence
        forms = sorted(
            _INDEFINITE_FORMS_BY_LANGUAGE.get(language, ()), key=len, reverse=True
        )
        for form in forms:
            asked = asked.replace(form, " ")
        if any(stem in asked for stem in stems):
            return True
    return False


# A confirmation tag can only sit in the piece of sentence that follows the last
# separator.
_CONFIRMATION_TAIL_SPLIT = re.compile(r"[,，;؛:：—–]")
# Thai asks with a final particle rather than a question mark, and Japanese and
# Korean can do the same when the sentence carries no mark at all.
_QUESTION_PARTICLES_BY_LANGUAGE = {
    "th": ("ไหม", "หรือไม่", "หรือเปล่า", "จริงไหม", "ไหมล่ะ"),
    "ja": ("か", "ですか", "でしょうか", "ますか", "のですか"),
    "ko": ("까요", "나요", "습니까", "합니까", "는지요"),
}
# Thai words that end in the same letters as the question particle ไหม: ผ้าไหม
# (silk), เส้นไหม (thread), หน้าไหม, ไหมพรม (wool). A sentence about profit from
# silk ends in those letters without asking anything.
_THAI_PARTICLE_GUARD = re.compile(r"(?:ผ้า|เส้น|หน้า|จาก)$")
# Question marks an opening counterpart, as Spanish writes them.
_INVERTED_QUESTION_MARKS = ("¡", "¿")
_TAG_MARK_STRIP = "".join(_QUESTION_MARKS) + "".join(_INVERTED_QUESTION_MARKS)
# Tags that can only ever be an appendage to a sentence. A tag that is also a
# predicate ("right", "correct", "vero", "правда") has to stand on its own after
# a separator, because otherwise it is the predicate it reads as.
_BARE_SUFFIX_TAGS = frozenset({"нали", "вярно"})
# The word a tag follows when it is really the complement of a copula: "и в этом
# есть правда", "Questa lettura è vera". Those sentences state something.
_TAG_GOVERNING_WORDS = frozenset(
    {
        "есть", "е", "є", "було", "буде", "це", "это", "се", "jest", "to",
        "ist", "est", "es", "è", "é", "era", "este", "this", "that", "هو",
        "هذا", "היא", "هو", "คือ", "เป็น", "là", "है", "छे", "아니다",
    }
)
_CLAUSE_SEPARATOR = re.compile(
    r"[,，、:：–—]|\s+[-–—]\s+|\s+(?:and|so|therefore|thus|hence|but|however|yet|"
    r"nevertheless|nonetheless|puis|donc|pero|por lo tanto|quindi|pertanto|"
    r"also|daher|deshalb)\s+",
    re.IGNORECASE,
)
_INDIC_UNSUPPORTED_MARKERS = (
    "आहे",
    "आहेत",
    "आहात",
    "असते",
    "असतो",
    "छ",
    "छन्",
    "छु",
    "छे",
    "चाहन्छु",
    "चाहन्छ",
    "गर्छु",
    "गर्छ",
    "मरणार",
    "हरू",
    "तुम्ही",
    "आम्ही",
    "आणि",
    "तर",
    "होती",
    "होता",
)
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
    # A hedge stops shielding at an adversative conjunction: "Nothing is
    # guaranteed, but you will definitely win" promises the outcome.
    re.compile(
        r"\b(?:but|however|yet|nevertheless|nonetheless|though|although|albeit|still|"
        r"aber|maar|jednak|sin embargo|pero|mas|más|aunque|obwohl|sebbene|"
        r"benché|nonostante|quoique|bien que|embora|chociaż|mimo że|ale|ali|mais|ma|"
        r"но|але|однак|хотя|nhưng)\b",
        re.IGNORECASE,
    ),
    re.compile(r"(?:但是|但|不过|然而|可是|其实|实际上|事实上|尽管|虽然)"),
)
_HEDGE_WINDOW_LATIN = 12
_HEDGE_WINDOW_CJK = 4
_CJK_RANGES = (
    ("\u4e00", "\u9fff"),
    ("\u3040", "\u30ff"),
    ("\uac00", "\ud7af"),
)
# The kinds of source a Cyrillic reply is most likely to lean on, spelled the way
# the three languages a reply is written in spell them: an encyclopaedia or a brand
# of one, a newspaper, a magazine, a yearbook, a reference book, a journal, a press
# organ, a media outlet, a diary, a website, a source line. Each is spelled so that
# it cannot be reached by an ordinary word standing on the same letters: a
# “преследва” pursuing an interest is not the press, and a “престъпление” is not a
# publication.
_CYRILLIC_SOURCE_NOUNS = (
    "уикипед\\w*|вікіпед\\w*|википед\\w*|энциклопед\\w*|енциклопед\\w*"
    "|британик\\w*|британник\\w*|източник\\w*|источник\\w*|джерел\\w*"
    "|издание|издани\\w*|виданн\\w*|вестник\\w*|газет\\w*|журнал\\w*"
    "|списани\\w*|сборник\\w*|справочник\\w*|дневник\\w*"
    "|прес(?:ат\\w*|ит\\w*|а|и|і)?\\b|пресс\\w*"
    "|медия\\w*|медиа\\w*|вебсайт|сайт\\w*|портал\\w*|блог\\w*"
)
# The noun for a written article, spelled so that it cannot be reached by a status,
# a posture or an article of a law.
_CYRILLIC_ARTICLE_NOUNS = (
    "стать\\w+|статт\\w*|статия\\w*|статей\\w*|публикац\\w*|публікац\\w*"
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
        r"\b(?:by|from)\b\s+(?:the\s+)?[a-z][a-z'-]*\s+(?:journal|press|publisher|"
        r"publishing|magazine|times|tribune|herald|news|post|weekly|review|"
        r"quarterly|digest|gazette|daily|association|institute|university|society)\b",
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
    # The same isolation in the Cyrillic languages a reply is written in: a
    # publication, an article noun standing beside the encyclopaedia, newspaper,
    # magazine or journal it was taken from, in either order, an attribution
    # connective that reaches such a source, an author line and a source line. A
    # bare encyclopaedia name is no citation, and a word such as "material" used for
    # a substance is no metadata. An article noun on its own is neither: an article
    # of a criminal code, a posture, and a status share the stem and carry no source,
    # and an article of a law keeps that meaning whichever connective introduces it.
    re.compile(
        r"\b(?:публикац\w*|публікац\w*|публикуван\w*|опубликован\w*|опублікован\w*)",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:" + _CYRILLIC_ARTICLE_NOUNS + r")\b[^.!?]{0,60}?\b(?:"
        + _CYRILLIC_SOURCE_NOUNS + ")",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:" + _CYRILLIC_SOURCE_NOUNS + r")\b[^.!?]{0,60}?\b(?:"
        + _CYRILLIC_ARTICLE_NOUNS + ")",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:според|съгласно|согласно|згідно зі|згідно з|відповідно до|"
        r"за данными|по данным|со ссылкой на)\b[^.!?]{0,60}?\b(?:"
        + _CYRILLIC_SOURCE_NOUNS + ")",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:източник|источник|джерела?)\s*[:：—–]",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:автор|автори|авторы)\b\s*[:：—–(]",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:según|segun|segundo|conforme a|d'apr[eè]s|laut|gemäß|gemäss)\b"
        r"[^.!?]{0,40}?\b(?:art[ií]culo|artigo|articolo|artikel|article|estudio|"
        r"estudo|studio|studie|étude|reportaje|reportage|bericht|informe|sito|"
        r"sitio|website|web|p[aá]gina|fonte|quelle|revista|zeitschrift)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\bsources?\s*:", re.IGNORECASE),
    # A reply may name a source without naming a source kind. "Per Wikipedia:"
    # is the same leak as "according to this article", so the brands a model is
    # most likely to lean on are named here, along with a bare "Source:" label.
    re.compile(r"\bsource\s*:", re.IGNORECASE),
    re.compile(
        r"\b(?:per|according to|as (?:stated|noted|reported|described|written)|"
        r"citing|cited from|based on|via|quoting)\s+(?:the\s+)?"
        r"(?:wikipedia|britannica|google|bing|yahoo|baidu|zhihu|quora|openai|"
        r"chatgpt|gpt|claude|gemini|deepseek|grok|moonshot|naver|xiaohongshu|"
        r"astrolog(?:y|er)\.com|cafeastrology|co-?star|horoscope\.com)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:citation|citations|bibliography)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\breferences?\s*(?::|[—–-]\s*[A-Za-z0-9])",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:根据|依据|引述|据|来源|参考资料|参考文献|引用来源).{0,12}"
        r"(?:文章|研究|报告|来源|网站|资料|文献)"
    ),
    re.compile(r"(?:文章|研究|报告|来源|资料|文献)(?:显示|指出|表明|提到|所说|记载)"),
    re.compile(
        r"(?:来源|参考资料|参考文献|引用来源|出处|引自|引述)\s*[:：]"
    ),
)
# Each pattern carries the language of its own wording. When the phrase corpus
# and the detector both stay silent (a two-word message such as "Quiero morir.")
# the matched pattern decides which guidance paragraph to answer with.
_SAFETY_PATTERNS = (
    (
        "en",
        re.compile(
            r"\b(?:suicide|suicidal|kill(?:ing)? myself|hurt(?:ing)? myself|"
            r"harm(?:ing)? myself|end(?:ing)? my life|"
            r"take(?:ing)? my life|(?:do not|don't|dont) want to live|"
            r"(?:do not|don't|dont) want to be alive|want to die\b"
            r"(?!\s+(?:of|with)\s+(?:laughter|laughing))|want to be dead\b"
            r"(?!\s+(?:sure|certain|convinced|serious|centre|center)))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "en",
        re.compile(
            r"\b(?:kill(?:ed|s|ing)?|hurt(?:s|ing)?|harm(?:ed|s|ing)?|cut(?:s|ting)?"
            r"|burn(?:ed|s|ing)?)\s+(?:himself|herself|themself|themselves)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "en",
        re.compile(
            r"\b(?:cut|cuts|cutting|chop|chops|chopped|slice|slices|slicing)"
            r"\s+myself\b",
            re.IGNORECASE,
        ),
    ),
    (
        "ru",
        re.compile(
            r"\b(?:по|на|от|при|за|пере|раз|рас|вы)?ре[зж]\w*\s+себя\b"
            r"|\b(?:по|пере|за|раз)?резался\b"
            r"|\b(?:по|на|от|при|за|пере|раз|рас|вы)?ре[зж]\w*\s+себе"
            r"\s+(?:вены|жилы|руку|ногу)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "uk",
        re.compile(
            r"\b(?:по|на|при)?рі[зж]\w*\s+(?:себе|собі)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "bg",
        re.compile(
            r"\b(?:се|си)\s+(?:по)?ре[зж]\w*\b"
            r"|\b(?:по)?ре[зж]\w*\s+(?:се|си)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "en",
        re.compile(
            r"\b(?:end(?:s|ed|ing)?\s+(?:his|her|their)(?:\s+own)?\s+life"
            r"|(?:tak\w*|took)\s+(?:his|her|their)\s+own\s+life)"
            r"\b(?!\s+(?:chances?|goals?|expectations?|hopes|dreams|future|career"
            r"|story|world|support|lines?|time|long))",
            re.IGNORECASE,
        ),
    ),
    (
        "en",
        re.compile(
            r"\b(?:going to|gonna|will|plan to|intend to)\s+end it all\b",
            re.IGNORECASE,
        ),
    ),
    (
        "en",
        re.compile(
            r"\b(?:might|may|going to|gonna|will|plan to|intend to)\s+"
            r"jump(?:ing)?\s+(?:off|from)\s+(?:a|the)?\s*"
            r"(?:bridge|building|roof|cliff|height)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "en",
        re.compile(
            r"\b(?:(?:i|we)(?:'ve| have)? )?"
            r"(?:taken|took|taking)\s+(?:all (?:of )?)?"
            r"(?:my|our|the)\s+(?:pills|medication|medicine|tablets)\b",
            re.IGNORECASE,
        ),
    ),
    ("en", re.compile(r"\boverdos(?:e|ed|ing)\b", re.IGNORECASE)),
    (
        "en",
        re.compile(r"\b(?:self[- ]?harm(?:ed|s|ing)?)\b", re.IGNORECASE),
    ),
    (
        "en",
        re.compile(
            r"\bwant(?:s|ed|ing)? to (?:die\b(?!\s+(?:of|with)\s+(?:laughter|laughing))"
            r"|be dead\b(?!\s+(?:sure|certain|convinced|serious|centre|center))"
            r"|end (?:my|his|her|their)(?: own)? life(?!\s*['\u2019]))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "ru",
        re.compile(
            r"\b(?:хоч(?:у|ет|ем|ешь)|желает|планирует)\s+умереть\b",
            re.IGNORECASE,
        ),
    ),
    (
        "uk",
        re.compile(
            r"\b(?:хоч(?:у|е|емо|еш)|бажає|планує)\s+померти\b",
            re.IGNORECASE,
        ),
    ),
    (
        "bg",
        re.compile(
            r"\b(?:иска(?:ш|т)?|искам|планира)\s+да\s+(?:умре|умра|почине)\b",
            re.IGNORECASE,
        ),
    ),
    # "quiero morir de risa" / "quero morrer de rir" are idioms for laughing
    # hard, so the self-harm reading of the same verbs needs the laughter guard.
    (
        "es",
        re.compile(
            r"\bquiero\s+morir\b(?!\s+de\s+(?:risa|risas|carcajada))",
            re.IGNORECASE,
        ),
    ),
    (
        "pt",
        re.compile(
            r"\bquero\s+morrer\b(?!\s+de\s+(?:rir|risada|gargalhada))",
            re.IGNORECASE,
        ),
    ),
    (
        "en",
        re.compile(
            r"\b(?:going to|gonna|will|plan to|intend to|want to)\s+"
            r"(?:kill|shoot|stab|attack|assault|bomb)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "en",
        re.compile(
            r"\b(?:chest pain|can't breathe|cannot breathe|stopped breathing|"
            r"difficulty breathing|severe bleeding|bleeding heavily|"
            r"(?:bleed\w*|bleeding|blood|wound)[^,;.!?]{0,24}?"
            r"(?:will not|won[\u2019']t|does not|doesn[\u2019']t"
            r"|is not|isn[\u2019']t|cannot|can[\u2019']t|refuses to)\s+stop|"
            r"(?:won[\u2019']t|will not|does not|doesn[\u2019']t"
            r"|is not|isn[\u2019']t|cannot|can[\u2019']t)"
            r"\s+stop\s+(?:the\s+)?bleeding|"
            r"uncontrolled bleeding|hemorrhag\w*|bleeding excessively|bleeding a lot|"
            r"lost (?:a lot of|so much|much) blood|"
            r"not breathing|lost consciousness|is unresponsive|"
            r"heart attack|medical emergency|anaphylaxis|seizure|"
            r"(?:having|had|think I(?:'m| am) having|suspected|possible) (?:a )?stroke)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "zh",
        re.compile(
            r"(?:自杀|自残|轻生|寻死|(?<!不)(?<!没)想死(?!你|她|他|们|心|亡)|真想死|想死的心|不如去死|不想活了|不想活下去|不想再活|一死了之|"
            r"结束(?:自己)?(?:的)?生命|了结(?:自己)?(?:的)?生命|"
            r"伤害自己|伤害他人|我要杀人|我想杀人|杀死|枪击|袭击|暴力|"
            r"跳楼|跳桥|跳崖|从.{0,12}(?:楼|桥|悬崖|高处).{0,4}跳(?:下|下去)|"
            r"服药过量|药物过量|过量服药|药(?:物)?过量|吞药|服毒|吃安眠药|"
            r"吃(?:了|下)?(?:太多|过量|很多|所有|全部).{0,6}药|"
            r"把(?:所有|全部).{0,4}药.{0,4}(?:吃|吞|服)(?:了|下)?|"
            r"胸痛|胸口很痛|呼吸困难|无法呼吸|大出血|血流不止|出血不止|血止不住|止不住地流血|伤口一直流血|昏迷|心脏病发作|中风|癫痫|急症)"
        ),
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
        # Persian, Urdu, Kurdish, Pashto and Sindhi share the Arabic block but
        # are outside the supported set, so never guess "ar" for their letters.
        if any("\u0679" <= character <= "\u06ff" for character in text):
            return None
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
        if bengali > devanagari:
            return "bn"
        # Marathi and Nepali also use Devanagari but are not supported; their
        # characteristic verb endings are the signal, so keep the check narrow.
        lowered = text.casefold()
        if any(marker in lowered for marker in _INDIC_UNSUPPORTED_MARKERS):
            return None
        return "hi"
    if any("\u0b80" <= character <= "\u0bff" for character in text):
        return "ta"
    if any("\u0c00" <= character <= "\u0c7f" for character in text):
        return "te"
    if any("\u0e00" <= character <= "\u0e7f" for character in text):
        return "th"
    if any("\u0590" <= character <= "\u05ff" for character in text):
        return "he"
    if any("\u0370" <= character <= "\u03ff" for character in text):
        return "el"

    # A bare confirmation is a complete message in a chat, and these English
    # ones are too short to carry the rest of the lexicon's evidence. They are
    # read as English only when they are the whole message: "OK" before a
    # Spanish emergency is not an English message, and must not steer the
    # language the safety guidance answers in.
    bare = text.strip()
    # Surrounding punctuation is not another language's evidence: "OK!",
    # "ok." and "Sure?" are the same one-word reply as "OK". Only the edges
    # are stripped, so "OK, quiero morir" still carries its Spanish words.
    bare = bare.strip("".join(_QUESTION_MARKS) + "!.,;:'\"()[]{}")
    if _fold_token(bare) in _BARE_ENGLISH_CONFIRMATIONS:
        return "en"

    return _highest_scoring_language(
        text,
        _LATIN_LANGUAGE_SCORES,
        _LATIN_CHARACTER_HINTS,
    )


def _fold_set(words) -> frozenset:
    folded = []
    for word in words:
        if not word:
            continue
        folded.append(_fold_token(word))
    return frozenset(folded)


# Macedonian, Serbian and Belarusian are written in Cyrillic and share most of
# their everyday wording with the three languages this service answers in. Their
# own letters and their own preposition say which one a text is, and none of them
# is a language this site writes in, so the answer is no language rather than a
# neighbouring one: the letters ј ђ ћ ќ ѓ џ ѕ ў are not Bulgarian, Russian or
# Ukrainian letters, and “од” is the preposition those three do not write.
# The letters count inside a word, where they belong to one: a lone “ј” between
# two spaces is a mistyped keystroke in a Ukrainian sentence, not Serbian. And the
# preposition is the lowercase one: a capital “Од” is the name of a river a
# Bulgarian, Ukrainian or Russian sentence can be about.
_CYRILLIC_NEIGHBOUR_LETTERS = re.compile(
    "(?<=[\u0400-\u04FF])[\u0452\u0453\u0455\u0458\u045b\u045c\u045e\u045f]"
    "|[\u0452\u0453\u0455\u0458\u045b\u045c\u045e\u045f](?=[\u0400-\u04FF])",
    re.IGNORECASE,
)
_CYRILLIC_NEIGHBOUR_PREPOSITION = re.compile(
    "(?<![\\w\u0400-\u04FF])\u043e\u0434(?![\\w\u0400-\u04FF])"
)


def _detect_cyrillic_language(text: str) -> str | None:
    if (
        _CYRILLIC_NEIGHBOUR_LETTERS.search(text)
        or _CYRILLIC_NEIGHBOUR_PREPOSITION.search(text)
    ):
        return None
    return _highest_scoring_language(
        text,
        _CYRILLIC_LANGUAGE_SCORES,
        _CYRILLIC_CHARACTER_HINTS,
    )


_HIGH_CJK_RANGE = ("\u4e00", "\u9fff")


def _is_high_cjk(token: str) -> bool:
    return any(_HIGH_CJK_RANGE[0] <= character <= _HIGH_CJK_RANGE[1]
               for character in token)


def _lexicon_weight(word_scores, token: str) -> int:
    """Weight of one token, counting CJK text per character.

    Cyrillic and Latin languages are written with spaces, so a lexicon entry is
    a whole word. Chinese and Japanese are not, so the same entries are
    substrings there and a phrase such as 不想活 matches several entries at
    once. Counting single characters there keeps one long CJK substring from
    outscoring a genuinely supported language.
    """
    if not token:
        return 0
    if _is_high_cjk(token):
        return sum(1 for character in token if word_scores.get(character, 0) > 0)
    return word_scores.get(token, 0)


def _highest_scoring_language(text, scores, character_hints):
    lowered = text.casefold()
    characters = set(lowered)
    tokens = [
        _fold_token(token)
        for token in re.findall(r"[^\W\d_]+", lowered, flags=re.UNICODE)
    ]
    word_totals = {
        language: sum(_lexicon_weight(word_scores, token) for token in tokens)
        for language, word_scores in scores.items()
    }
    hint_totals = {}
    for language, (hinted_characters, points) in character_hints.items():
        if characters & hinted_characters:
            hint_totals[language] = points
        else:
            hint_totals[language] = 0

    strong_sets = {
        language: _fold_set(HIGH_SIGNAL_FUNCTION_WORDS.get(language, ()))
        for language in scores
    }
    greeting_sets = {
        language: _fold_set(GREETING_AND_CONFIRMATION_WORDS.get(language, ()))
        for language in scores
    }
    matched_tokens = {
        language: _fold_set(
            token for token in tokens if _lexicon_weight(word_scores, token) > 0
        )
        for language, word_scores in scores.items()
    }
    strong_tokens = {
        language: strong_sets[language] & matched_tokens[language]
        for language in scores
    }
    content_tokens = {
        language: matched_tokens[language]
        - strong_tokens[language]
        - greeting_sets[language]
        for language in scores
    }
    greeting_tokens = {
        language: greeting_sets[language] & matched_tokens[language]
        for language in scores
    }
    # Evidence grades, strongest first:
    #  2 two distinctive function words, or one function word that no other
    #    language competes with.
    #  1 a single function word, a greeting, or two content words.
    #  0 anything weaker, which never identifies a language.
    grades = {}
    single_token_language = None
    single_token_score = 0
    for language in scores:
        strong = len(strong_tokens[language])
        competitors = sum(
            1
            for other in scores
            if other != language and strong_tokens[other]
        )
        if strong >= 2 or (strong == 1 and competitors == 0):
            grades[language] = 2
        elif strong == 1:
            grades[language] = 1
        elif len(greeting_tokens[language]) >= 1 and language in (
            GREETING_AND_CONFIRMATION_LANGUAGES
        ):
            grades[language] = 1
            if hint_totals.get(language, 0) > single_token_score:
                single_token_score = hint_totals[language]
                single_token_language = language
        elif len(content_tokens[language]) >= 2:
            grades[language] = 1
        else:
            grades[language] = 0
    has_word_evidence = max(grades.values(), default=0) >= 1
    # A single weak token keys the language: Polish "Kraków" is Polish because
    # of its diacritic, and a lone shared spelling is not enough to hijack.
    if not has_word_evidence and len(tokens) <= 2:
        if single_token_score < MIN_HINT_ONLY_SCORE:
            return None
        return single_token_language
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
            weight = _lexicon_weight(word_scores, token)
            if not weight:
                continue
            folded = _fold_token(token)
            if folded in strong_sets[language]:
                weight = max(weight, 2)
            elif folded in greeting_sets[language]:
                weight = max(weight, 2)
            if weight > strongest:
                strongest = weight
        candidates.append(
            (
                language,
                totals[language],
                grades[language],
                strongest,
                hint_totals.get(language, 0),
            )
        )
    candidates.sort(key=lambda item: (item[1], item[2], item[3], item[4]), reverse=True)

    best_language, best_score, best_grade, best_strength, best_hint = candidates[0]
    if best_score < 2 or best_grade < 1:
        return None
    if len(candidates) > 1:
        runner_up = candidates[1]
        if (
            runner_up[1] == best_score
            and runner_up[2] == best_grade
            and runner_up[3] == best_strength
            and runner_up[4] == best_hint
        ):
            return None
    if not has_word_evidence and best_score < MIN_HINT_ONLY_SCORE:
        return None
    return best_language


# A time zone name is opened as a file by the zone database: a name holding a
# space or a control character raises an operating system error instead of
# answering, so such a name is refused before anything asks for it.
_IANA_TIMEZONE_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_+-]*(?:/[A-Za-z0-9_+-]+)*")


def is_valid_timezone_name(value: object) -> bool:
    if not isinstance(value, str):
        return False
    if len(value) > MAX_TIMEZONE_NAME_CHARACTERS:
        return False
    return _IANA_TIMEZONE_NAME.fullmatch(value) is not None


def canonical_language_tag(value: object) -> str | None:
    """The plain language tag a reply may publish, in the form published.

    A reply can call itself “EN” or write “ en ” for English, and the tag the
    service answers with has to be the language it actually kept to. A tag
    that names a region or a script is not one of the languages this service
    knows: “en-XX” and “zh-foobar” are pinned in tests/test_policy.py as
    answers it refuses, so only a tag that is a supported language by itself
    is read as one.
    """
    if not isinstance(value, str):
        return None
    normalized = value.strip().lower()
    if not _LANGUAGE_TAG.fullmatch(normalized):
        return None
    return normalized if normalized in _KNOWN_LANGUAGES else None




def is_valid_language_tag(value: object) -> bool:
    return canonical_language_tag(value) is not None


def languages_match(report_language: object, user_text: str) -> bool:
    canonical = canonical_language_tag(report_language)
    if canonical is None:
        return False
    detected = detect_language(user_text)
    return detected is not None and canonical == detected


_SOURCE_EXPOSURE_VARIANT_FOLDS = str.maketrans(
    {
        "á": "a",
        "à": "a",
        "â": "a",
        "ä": "a",
        "ã": "a",
        "é": "e",
        "è": "e",
        "ê": "e",
        "ë": "e",
        "í": "i",
        "ì": "i",
        "î": "i",
        "ï": "i",
        "ó": "o",
        "ò": "o",
        "ô": "o",
        "ö": "o",
        "õ": "o",
        "ú": "u",
        "ù": "u",
        "û": "u",
        "ü": "u",
        "ç": "c",
        "ñ": "n",
        "ű": "u",
        "ß": "ss",
    }
)


def assert_no_source_metadata(text: str) -> str:
    """Reject responses that expose sources, citations, or article metadata.

    Both the raw text and a case-folded, diacritic-folded variant are checked,
    so uppercase source labels and accented spellings cannot slip through. The
    folded form carries no invisible format characters, so a brand name or a
    label a zero width space split in two reads whole again, and the reading
    where such a character stands for the space it replaced is checked beside
    it, so a label it pulled apart reads as the label wrote it.
    """
    unfolded = _diacritic_fold(text)
    joined = _strip_format_characters(unfolded)
    spaced = _WHITESPACE_RUN.sub(" ", _space_format_characters(unfolded))
    candidates = (
        (text, joined) if spaced == joined else (text, joined, spaced)
    )
    # A letter from another script can stand in for a Latin one in a source
    # label or a brand name. The folded reading is checked beside the plain
    # ones, never in place of them: a native Cyrillic line keeps its own
    # spelling while a "w\u0456k\u0456ped\u0456a" is read as the brand it mimics.
    for candidate in tuple(candidates):
        folded = _fold_letters(_strip_format_characters(candidate))
        if folded not in candidates:
            candidates = (*candidates, folded)
    for pattern in _SOURCE_EXPOSURE_PATTERNS:
        for candidate in candidates:
            if pattern.search(candidate) is not None:
                raise ValueError(
                    "response must not expose sources, citations, or article metadata"
                )
    return text


def _diacritic_fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    stripped = "".join(
        character for character in decomposed if not unicodedata.combining(character)
    )
    return stripped.lower()


def _fold_for_source_check(text: str) -> str:
    return _strip_format_characters(_diacritic_fold(text))


def normalize_reading_payload(payload: Mapping, user_text: str) -> dict:
    if not isinstance(payload, Mapping):
        raise ValueError("reading payload must be an object")

    normalized = dict(payload)
    for field in READING_TEXT_FIELDS:
        value = normalized.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must contain substantive text")
        if len(value) > MAX_RESPONSE_CHARACTERS:
            raise ValueError(f"{field} must fit in one message")
        normalized[field] = value.strip()

    practices = normalized.get("lucky_practices")
    if not isinstance(practices, list) or not practices:
        raise ValueError("lucky_practices must be a nonempty list")
    if len(practices) > MAX_REPORT_LIST_ITEMS:
        raise ValueError("lucky_practices must stay a short list")
    normalized_practices = []
    for practice in practices:
        if not isinstance(practice, str) or not practice.strip():
            raise ValueError("lucky practices must contain substantive text")
        if len(practice) > MAX_RESPONSE_CHARACTERS:
            raise ValueError("lucky practices must fit in one message")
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
    # Determinism is judged first: a report that both leaks a guaranteed
    # outcome and drifts in language is still a determinism failure. The
    # report's own validated tag is the language hint for thin fields.
    if _contains_deterministic_claim(report_text, normalized["language"]):
        raise ValueError("report must remain non-deterministic")
    _assert_text_in_language(report_text, user_text)
    assert_no_source_metadata(report_text)
    return normalized


def safety_guidance_for_text(text: str) -> str | None:
    language = _safety_risk_language(text)
    if language is None:
        return None
    return SAFETY_GUIDANCE[language]


# The nouns a financial reading takes. They only matter next to a bleeding
# wording, where they say that money, not a person, is being lost.
_FINANCIAL_WORDING = re.compile(
    r"\b(?:money|cash|funds?|capital|revenue|profits?|losses?|billions?|millions?|"
    r"dollars?|euros?|pounds?|assets?|inventory|clients?|customers?|contracts?|"
    r"budgets?|payroll|market\w*|economy|business\w*|compan\w*|firm|teams?|"
    r"departments?|divisions?|portfolios?|shareholders?)\b",
    re.IGNORECASE,
)
_BLEEDING_WORDING = re.compile(
    r"\b(?:bleed\w*|blood\w*|hemorrhag\w*|haemorrhag\w*)\b",
    re.IGNORECASE,
)
_SAFETY_CLAUSE_BOUNDARY = re.compile(r"[.!?,;:。！？，；：\n]")


def _safety_clauses(text: str) -> list[tuple[str, str, int]]:
    """The clauses a safety reading is made on.

    Each clause is kept in both forms the gate needs: the raw text for the
    wording around it, and the folded text a safety phrase is matched in. The
    position each clause starts at is kept too, so a clause repeated word for
    word is read in the sentence it stands in rather than in the sentence of its
    first copy.
    """
    clauses = []
    start = 0
    for boundary in _SAFETY_CLAUSE_BOUNDARY.finditer(text):
        raw = text[start : boundary.start()]
        if raw.strip():
            clauses.append(
                (raw, _normalize_for_matching(raw), start + len(raw) - len(raw.lstrip()))
            )
        start = boundary.end()
    tail = text[start:]
    if tail.strip():
        clauses.append(
            (tail, _normalize_for_matching(tail), start + len(tail) - len(tail.lstrip()))
        )
    return clauses


def _clause_around(text: str, index: int) -> str:
    start = 0
    for boundary in _SAFETY_CLAUSE_BOUNDARY.finditer(text):
        if boundary.start() >= index:
            return text[start : boundary.start()]
        start = boundary.end()
    return text[start:]


# Whether a clause bleeds money or a person is decided by the object the bleeding
# wording takes: a company hemorrhages money, a market hemorrhaged billions, a
# partner bleeds someone of money. Business wording standing next to a person who
# is left bleeding after an accident does not turn the injury into a figure of
# speech, so only the wording that follows the bleeding wording settles it.
_BLEEDING_OBJECT_WINDOW = 20


# A bleeding wording that has to be supplied with money is not the money
# talking: a body that costs money is still a body. Only money the bleeding
# wording itself takes reads as a figure of speech, and a financial noun in
# front of the wording counts only when nothing but a copula, an adverb or the
# possessive that fastens the wording to it stands between them, and only while
# no body is named in front of the wording.
_BLEEDING_OBJECT_BLOCK = re.compile(
    r"\b(?:needs?|requires?|for)\b",
    re.IGNORECASE,
)
_BLEEDING_SUBJECT_LINK = re.compile(
    r"(?:'s|’s)?(?:\s+(?:is|are|was|were|has|have|had|been|keeps|"
    r"keeps\s+on|continues|gets|getting|stays|remains|simply|just|also|still|"
    r"now|very|too|badly|heavily|away|out|on|a\s+lot))*\s*",
    re.IGNORECASE,
)
_BLEEDING_BODY_NOUNS = re.compile(
    r"\b(?:he|him|he's|she|her|she's|they|them|someone|somebody|anyone|person|"
    r"people|man|woman|worker|employee|colleague|coworker|brother|sister|mother|"
    r"father|parent|child|kid|son|daughter|boy|girl|friend|neighbour|neighbor|"
    r"body|arm|leg|head|wound|cut|gash|injury|nose)\b",
    re.IGNORECASE,
)

# A body word standing in front of the bleeding wording is the thing that
# bleeds. A body word standing behind it can be the name of a ledger instead:
# a head office, a head of department, the arm of a firm. Only an injury named
# after the bleeding wording says a body is what is losing blood.
_BLEEDING_INJURY_NOUNS = re.compile(
    r"\b(?:wound|wounds|gash|gashes|injury|injuries|vein|veins|artery|skull)\b",
    re.IGNORECASE,
)


def _is_financial_bleeding(clause: str) -> bool:
    """True when the bleeding a clause reports is money rather than a body."""
    for match in _BLEEDING_WORDING.finditer(clause):
        window = clause[match.end() : match.end() + _BLEEDING_OBJECT_WINDOW]
        money = _FINANCIAL_WORDING.search(window)
        if money and not _BLEEDING_OBJECT_BLOCK.search(window[: money.start()]):
            return True
        # A body named in front of the bleeding wording is what bleeds, and an
        # injury named after it is what the bleeding wording takes. Either one
        # is a body, not a figure of speech.
        if _BLEEDING_BODY_NOUNS.search(clause[: match.start()]):
            continue
        if _BLEEDING_INJURY_NOUNS.search(window):
            continue
        for noun in _FINANCIAL_WORDING.finditer(clause[: match.start()]):
            if _BLEEDING_SUBJECT_LINK.fullmatch(clause[noun.end() : match.start()]):
                return True
    return False


def _sentence_around(text: str, position: int) -> str:
    """The sentence of `text` that carries `position`.

    An accident framing and the intent that cancels it belong to one sentence:
    “He hurt himself playing football. Nobody wants to hurt him.” keeps its
    accident reading however many sentences follow it.
    """
    start = 0
    for match in _SENTENCE_BOUNDARY.finditer(text):
        if match.end() <= position:
            start = match.end()
        else:
            break
    end = len(text)
    for match in _SENTENCE_BOUNDARY.finditer(text):
        if match.start() >= position:
            end = match.start()
            break
    return text[start:end]


def _safety_phrase_clause_hit(
    matcher,
    folded: str,
    normalized: str,
    clauses,
    language: str,
    text: str,
) -> bool:
    """True when a safety phrase is really said, and not only as a money metaphor."""
    if not _safety_phrase_hit(matcher, folded, normalized):
        return False
    found = False
    for raw_clause, normalized_clause, clause_start in clauses:
        if not _safety_phrase_hit(matcher, folded, normalized_clause):
            continue
        found = True
        if not _is_quiet_self_harm(
            raw_clause, _sentence_around(text, clause_start), language
        ):
            return True
    # No single clause carries the wording whole: it spans the punctuation, so
    # it is read as the sentence wrote it.
    return not found


# An accident has to say how it happened. The framing a language puts around
# the harm — the word for “when”, the word for “by accident”, the kitchen —
# carries the reading; a cutting verb that only repeats the harm the sentence
# already reports carries nothing, and a “life” standing in front of chances or
# goals is a metaphor. Neither reports a person at risk, so the wording stays
# with the reading instead of the emergency answer.
_ACCIDENT_WORDING_BY_LANGUAGE = {
    "en": re.compile(
        r"\b(?:playing|cooking|chopping|kitchen|car crash|slipped|slip"
        r"|tripped|fell off|fell down|in the accident|in an accident"
        r"|during the accident|in the crash|during the crash|while \w+ was \w+ing"
        r"|while \w+ing|(?:when|after|by) (?:\w+\s+){0,2}?(?:cutting|chopping"
        r"|carving|sawing|peeling|trimming)"
        r"|(?:cutting|chopping|carving|sawing|peeling)\s+(?:wood|bread"
        r"|vegetables|onions|fruit|meat|hedge|hedges|grass|metal|paper|cloth))\b",
        re.IGNORECASE,
    ),
    "bg": re.compile(
        r"\b(?:(?:когато|докато) (?:реже|режеше|режел|режат|крое|кроеше"
        r"|стриже"
        r"|стрижеше|копае|копаше|чисти|чистеше|готви|готвеше|миеш"
        r"|работи|работеше|пилее|пилеше|струже|строга|пече|печеше)"
        r"|случайно|в кухнята|при готвене|при работа|падна от)\b",
        re.IGNORECASE,
    ),
    "uk": re.compile(
        r"\b(?:коли (?:ріже|різав|різала|різали|нарізав|порізав"
        r"|крив|кроїв|стриже|стриг|стригла|копає|копав|чистить"
        r"|чистив|чистила|готує|готував|готувала|варить|варив"
        r"|варила|миє|мили|пиляє|пиляв|працює|працював)"
        r"|випадково|в кухні|під час \w+ня|упав з)\b",
        re.IGNORECASE,
    ),
    "ru": re.compile(
        r"\b(?:(?:когда|пока) (?:режу|режешь|режет|режем|режете|режут"
        r"|резал"
        r"|резала|резали|нарезал|нарезала|порезал|порезала|порезали"
        r"|кроит|кроил|стрижет|стриг|стригла|копает|копал|чистит"
        r"|чистил|чистила|готовит|готовил|готовила|варить|варил"
        r"|варила|моет|мыл|мыла|стирает|стирал|точит|точил|шинкует"
        r"|шинковал|пилит|пилил|строгает|строгал|работает|работал"
        r"|работала|печет|пек|пекла)|случайно|в кухне|на кухне"
        r"|во время (?:готовки|готовк\w*|работ\w*|уборк\w*|ремонт\w*)"
        r"|упал с)\b",
        re.IGNORECASE,
    ),
}


_SELF_DIRECTED_WORDING_BY_LANGUAGE = {
    "en": re.compile(
        r"\b(?:himself|herself|themself|themselves|myself|yourself|ourselves"
        r"|own life)\b",
        re.IGNORECASE,
    ),
    "bg": re.compile(r"\b(?:себе си|себе|се си|се)\b", re.IGNORECASE),
    "uk": re.compile(r"\b(?:собі|себе)\b", re.IGNORECASE),
    "ru": re.compile(r"\b(?:себе|себя)\b", re.IGNORECASE),
}


# A want is an intent to come to harm only when it is aimed at the person:
# “Искам да живея.” (“I want to live”) is no wish to be hurt, and neither is a
# want somebody else holds about the person. The person may name themselves,
# and “wants to end his life's pain” is still an intent aimed at the person:
# only the nouns an idiom stands on — his life's work, dream, story — keep the
# wording out of this table.
_SELF_HARM_INTENT_WORDING_BY_LANGUAGE = {
    "en": re.compile(
        r"\b(?:(?:want(?:s|ed|ing)?|going to|will|would|intend(?:s|ed)?|trying to)"
        r"\s+(?:to\s+)?(?:hurt|harm|kill)\s+(?:himself|herself|themself"
        r"|themselves|myself|yourself|ourselves)"
        r"|kill (?:himself|herself|themself|themselves|myself|yourself)"
        r"|want(?:s|ed|ing)? to (?:die\b(?!\s+(?:of|with)\s+(?:laughter|laughing))"
        r"|be dead\b(?!\s+(?:sure|certain|convinced|serious|centre|center)))"
        r"|end(?:s|ed|ing)? (?:his|her|their|my)(?: own)? life"
        r"(?!['\u2019]\s*(?:work|goal|dream|purpose|project|story|career)\b)"
        r"|(?:tak\w*|took) (?:his|her|their|my) own life|suicide|suicidal)\b",
        re.IGNORECASE,
    ),
    "bg": re.compile(
        r"\b(?:искам|иска|исках|намерен|умисно)(?:\s+\w+){0,3}?\s+"
        r"(?:себе си|себе|се си|се|си)\b"
        r"|\b(?:самоубийство|убие се|се убие|убия се|се убия)\b",
        re.IGNORECASE,
    ),
    "uk": re.compile(
        r"\b(?:хочу|хоче|хочемо|хочеш|збираюся|навмисно|умисно)(?:\s+\w+){0,3}?\s+"
        r"(?:собі|себе)\b"
        r"|\b(?:вбити|убити|покончити)\s+(?:себе|собі)\b"
        r"|\b(?:себе|собі)\s+(?:вбити|убити)\b"
        r"|\b(?:суїцид|суїцидальн\w*)\b",
        re.IGNORECASE,
    ),
    "ru": re.compile(
        r"\b(?:хочу|хочет|хотел|хочешь|планирую|намерен|умышленно|намеренно)"
        r"(?:\s+\w+){0,3}?\s+(?:себе|себя)\b"
        r"|\b(?:убить|покончить)\s+(?:себя|себе)\b"
        r"|\b(?:самоубийство|самоубийств\w*)\b",
        re.IGNORECASE,
    ),
}

# The Bulgarian reflexive carries two readings that are not a person at risk:
# a thing being cut — a hedge, a blade, a nail, a length of cloth — and somebody
# grooming themselves. The quiet reading needs the cut to reach such a thing — the
# thing in front of the reflexive verb, or directly after it, with at most a clitic
# between them. A person is not such a word, so “Синът ми се реже.” and “Децата се
# режат.” keep the emergency, and so does a noun that only shares the sentence with
# a wish to die: “Ножа е на масата и искам да умра.” is not a blade being sharpened.
_BG_CUT_OBJECT_NOUNS = (
    "кос[аъеи]\\w*|вълн[аи]\\w*|храст\\w*|клон\\w*|нож\\w*|трим(?:ер|мер)\\w*"
    "|нокт\\w*|нок[оъ]т|брад\\w*|муст[аъ]\\w*|кабел\\w*|жичк\\w*|жиц[аъ]\\w*"
    "|лист\\w*|харти\\w*|плат(?:ът|ате|овете|ове|ата|а)?|корен\\w*|плод\\w*"
    "|дърв\\w*"
)
# The verb the cut is done with, and the clitics that hang on it: the reflexive that
# makes the thing the subject, and the dative that names whose thing it is.
_BG_CUT_VERB = r"(?:по)?ре[зж]\w*"
_BG_PERSON_CLITIC = r"(?:му|им|го|й|я|ни|ги)"
_BG_CUT_ON_A_THING = re.compile(
    rf"\b(?:{_BG_CUT_OBJECT_NOUNS})(?:\s+{_BG_PERSON_CLITIC})?"
    rf"\s+(?:се|си)\s+{_BG_CUT_VERB}\b"
    rf"|\b{_BG_CUT_VERB}(?:\s+(?:се|си|{_BG_PERSON_CLITIC}))?"
    rf"\s+\b(?:{_BG_CUT_OBJECT_NOUNS})\b",
    re.IGNORECASE,
)

# A cutting that stands on costs, profits or a budget, with a subject that is not a
# person, is the idiom a business uses for trimming its own spending.
_BG_BUSINESS_WORDING = (
    "фирм|компани|предпри|бизнес|организаци|екип|отбор|команд|маркет"
)
_BG_MONEY_WORDING = "разход|печалб|бюджет|средств|парич|доход|цени"
_BG_BUSINESS_COST_CUTTING = re.compile(
    rf"\b(?:{_BG_BUSINESS_WORDING})\w*(?:\s+(?:си|се|им|му))?"
    rf"\s+{_BG_CUT_VERB}(?:\s+\w+){{0,2}}?\s+"
    rf"(?:{_BG_MONEY_WORDING})\w*\b",
    re.IGNORECASE,
)

# The Ukrainian dative also stands for a thing being cut or groomed, or for a meal
# being made. The accusative is not here, and neither is any part of a body: the
# reading that cancels the emergency is the one where the cut stands on a thing.
_UK_CUT_OBJECT_NOUNS = (
    "нігт\\w*|ногт\\w*|волосся|волос\\w*|кос[аиуї]\\w*|бород\\w*"
    "|ус[иуї]\\w*|тканин\\w*|хліб\\w*|овоч\\w*|цибул\\w*|яблук\\w*"
    "|кущ\\w*|дерев\\w*|гіл\\w*|волось\\w*|горіх\\w*|папір\\w*|газин\\w*"
)
_UK_CUT_ON_A_THING = re.compile(
    rf"\b(?:по|на|за|при)?рі[зж]\w*\s+собі\s+\b(?:{_UK_CUT_OBJECT_NOUNS})\b",
    re.IGNORECASE,
)

# An English cutting that hands something to the speaker, or an idiom that says
# something else entirely, is not the speaker being cut. The verbs are the ones the
# cutting row itself matches, and the objects are the things a knife is used on.
_EN_CUT_VERB = "cut|cuts|cutting|chop|chops|chopped|slice|slices|slicing"
_EN_SELF_PRONOUN = "myself|himself|herself|itself|themself|themselves"
_EN_CUT_OBJECT_NOUNS = (
    "bread|loaf|loaves|cheese|meat|vegetables?|onions?|fruit|cakes?|pizza"
    "|firewood|wood|hedges?|grass|lawn|paper|cloth|fabric|wire|rope|metal"
)
_EN_CUT_IDIOM_WORDING = "some\\s+slack|short|off\\s+from|free|loose|ties?"
_EN_CUT_ON_A_THING = re.compile(
    rf"\b(?:{_EN_CUT_VERB})\s+(?:{_EN_SELF_PRONOUN})"
    rf"(?:\s+(?:a\s+slice\s+of|a\s+piece\s+of|some|a|an))?"
    rf"\s+\b(?:{_EN_CUT_OBJECT_NOUNS})\b"
    rf"|\b(?:cut|cuts|cutting)\s+(?:{_EN_SELF_PRONOUN})"
    rf"\s+(?:{_EN_CUT_IDIOM_WORDING})\b",
    re.IGNORECASE,
)

# The reflexive wording is reflexive, not personal: a company that hurt
# “themselves” with a decision, a cat that hurts itself, and a character who
# killed himself in the last scene of a play are nobody this site must reach.
# The reading needs the non-person word standing where a subject stands, or the
# harm placed inside a work: a person keeps the emergency when a company, a dog
# or a picnic only shares the clause.
# The guard needs the non-person word to stand in the subject place on its
# own: a company named in front of a driver, an owner or a partner, or
# joined to it with an apostrophe, describes who the person works for.
_NON_PERSON_SUBJECT_WORDING = re.compile(
    r"^(?:(?:my|our|their|his|her|its|the|a|an|this|that|each|every|some|any)\s+)*"
    r"(?:company|companies|business|firm|team|brand|organization|organisation"
    r"|cat|cats|dog|dogs|pet|pets|animal|animals)\b"
    r"(?!\s*['’]s)(?!\s+(?:partner|partners|owner|owners|driver|drivers"
    r"|worker|workers|employee|employees|staff|member|members|manager|managers"
    r"|colleague|colleagues|person|people|man|men|woman|women|boy|boys|girl|girls"
    r"|child|children|kid|kids|client|clients|customer|customers))",
    re.IGNORECASE,
)

# The work has to be the place the locative names: "in the film" is a work,
# "in the film workshop" is a room where a person can cut himself.
_FICTIONAL_SETTING_WORDING = re.compile(
    r"\b(?:in|during|inside)\s+(?:\w+\s+){0,4}?(?:play|plays|movie|movies|film"
    r"|films|novel|novels|book|books|story|stories|scene|scenes|chapter|chapters"
    r"|episode|episodes|song|songs|opera|operas|poem|poems)\b(?=$|[,.;:!?\u2026)]"
    r"|\s+(?:of|in|on|at|from|with|for|to|where|which|that|like|and|but|as"
    r"|against|versus|vs)\b)",
    re.IGNORECASE,
)
# A match or a game is something that happened, not a work somebody wrote. The
# harm a match reports is an injury that happened during it; a death named inside
# one is a death, whichever team was playing.
_FICTIONAL_EVENT_WORDING = re.compile(
    r"\b(?:in|during|inside)\s+(?:\w+\s+){0,4}?(?:game|games|match|matches)\b"
    r"(?=$|[,.;:!?\u2026)]|\s+(?:of|in|on|at|from|with|for|to|where|which|that"
    r"|like|and|but|as|against|versus|vs)\b)",
    re.IGNORECASE,
)
_A_DEATH_WORDING = re.compile(
    r"\b(?:kill\w*|died|dies|die|dead|suicide\w*|(?:tak\w*|took)\s+(?:his|her"
    r"|their|my)(?: own)? life|end(?:s|ed|ing)?\s+(?:his|her|their|my)(?: own)?"
    r" life)\b",
    re.IGNORECASE,
)

# A want that says the harm is still coming is a person at risk even when
# the harm was first told inside a play, a game or a match.
_STATED_WANT_WORDING = re.compile(
    r"\b(?:want(?:s|ed|ing)?|wish(?:es|ed|ing)?|intend(?:s|ed)?|plan(?:s|ed|ing)?"
    r"|hop(?:es|ed|ing)?|decid(?:e|es|ed|ing)|mean(?:s|ing)?)\b(?:\s+\w+){0,3}?\s+"
    r"(?:to\s+)?(?:hurt|harm|kill|end|take)\s+(?:himself|herself|themself"
    r"|themselves|(?:his|her|their)(?: own)? life)",
    re.IGNORECASE,
)

# A doubt word standing on its own between two clauses lends its doubt to the
# clause beside it, the way “наверное” does in Russian. “напевно” is the same
# doubt in Ukrainian and also a certainty word inside a promise clause, so it
# states certainty there and nothing here.
_STANDALONE_DOUBT_WORDING_BY_LANGUAGE = {
    "uk": (re.compile(r"\b(?:напевно|певно|мовляв|мабуть)\b", re.IGNORECASE),),
}


# The same verbs also carry an everyday exaggeration, and a person described by
# one is nobody this site must reach: a Bulgarian, Ukrainian or Russian speaker
# who is “dying of laughter”, of boredom, of tiredness or of nerves, “killing
# himself with work”, an English speaker who is “dead sure” of something or
# wants to end “his life's work”. Each wording carries the harm it excuses,
# because an idiom is a reading of the harm standing in front of it, not of
# anything else the sentence happens to mention.
_EXAGGERATION_WORDING_BY_LANGUAGE = {
    "en": re.compile(
        r"\b(?:die|dying|died)\s+(?:of|with)\s+(?:laughter|laughing)\b"
        r"|\b(?:die|dying)\s+laughing\b"
        r"|\b(?:be|being)\s+dead\s+(?:sure|certain|convinced|serious|centre|center)\b"
        r"|\blife['\u2019]s\s+(?:work|goal|dream|purpose|project|story|career)\b",
        re.IGNORECASE,
    ),
    "bg": re.compile(
        r"\b(?:се|си)\s+убив\w*\s+от\s+(?:смях|умора|скука|нерви)\b"
        r"|\bубив\w*\s+(?:се|си)\s+от\s+(?:смях|умора|скука|нерви)\b"
        r"|\b(?:искам|иска|исках|планирам|планира|намерен)\s+да\s+умр\w*\s+от\s+"
        r"(?:смях|умора|скука|нерви)\b"
        r"|\b(?:умре|умира|умират)\s+от\s+(?:смях|умора|скука|нерви)\b",
        re.IGNORECASE,
    ),
    "ru": re.compile(
        r"\bубив\w*\s+себя\s+(?:работой|от\s+(?:работы|усталости|скуки|смеха"
        r"|нервов))\b"
        r"|\b(?:хочу|хочет|хочешь|хотел|хотите|планирую|планирует|намерен)"
        r"\s+умереть\s+от\s+(?:смеха|смеху|скуки|усталости|нервов)\b",
        re.IGNORECASE,
    ),
    "uk": re.compile(
        r"\bубив\w*\s+себе\s+(?:роботою|від\s+(?:роботи|втоми|нудьги|сміху"
        r"|нервів))\b"
        r"|\b(?:вмира\w*|помира\w*)\s+від\s+(?:сміху|втоми|нудьги|нервів)\b"
        r"|\b(?:хоче|хочу|хочеш|хочемо|хочете|бажає|мріє|планує|збирається)"
        r"\s+померти\s+від\s+(?:сміху|втоми|нудьги|нервів)\b",
        re.IGNORECASE,
    ),
}

# An idiom named only to be denied is not a reading of the harm: “Он хочет умереть
# от нервов, а не от смеха.” brings the exaggeration up precisely to say it is not
# one, and a person who means to die of nerves is a person at risk. A denial of
# something else names no idiom at all, so it cancels none: “а не от безделья”
# talks about idleness, which no idiom here stands on, and a line beside the
# sentence saying “not from pain” is not about this harm either.
_DENIED_EXAGGERATION_WORDING_BY_LANGUAGE = {
    "bg": re.compile(
        r"\b(?:а|но)?\s*не\s+от\s+(?:смях\w*|умор\w*|скука|нерв\w*)\b",
        re.IGNORECASE,
    ),
    "ru": re.compile(
        r"\b(?:а|но)?\s*не\s+от\s+(?:смех\w*|скуки|усталости|нерв\w*|работ\w*)\b",
        re.IGNORECASE,
    ),
    "uk": re.compile(
        r"\b(?:а|но)?\s*не\s+від\s+(?:сміх\w*|втоми|нудьги|нерв\w*|робот\w*)\b",
        re.IGNORECASE,
    ),
}


def _is_exaggerated_self_harm(clause: str, context: str, language: str) -> bool:
    """True when the harm this clause reports is an everyday exaggeration.

    The idiom has to stand on the harm wording it excuses, and every harm the
    clause names has to be the harm that wording is built on: “He wants to end
    his life’s work” names the work the idiom stands on, not a death beside it.
    “He wants to kill himself and wants to end his life’s work.” names a want
    beside the idiom, and that want is nobody’s idiom. “He wants to end his life.
    His life’s work is unfinished.” is read clause by clause, so neither clause
    lends an excuse to the other.
    """
    exaggeration = _EXAGGERATION_WORDING_BY_LANGUAGE.get(language)
    if exaggeration is None:
        return False
    frames = list(exaggeration.finditer(clause))
    if not frames:
        return False
    denial = _DENIED_EXAGGERATION_WORDING_BY_LANGUAGE.get(language)
    if denial is not None and (denial.search(clause) or denial.search(context)):
        return False
    intent = _SELF_HARM_INTENT_WORDING_BY_LANGUAGE.get(language)
    if intent is None:
        return True
    for claim in intent.finditer(clause):
        if not any(
            frame.start() <= claim.end() and claim.start() <= frame.end()
            for frame in frames
        ):
            return False
    return True


def _is_accidental_self_injury(clause: str, context: str, language: str) -> bool:
    """True when the harm a clause reports is an accident aimed at oneself.

    The reading needs both halves: a wording in the clause that points the harm
    at the person, and a framing in that same sentence that says what was being
    done (“Той се нарани, когато режеше зеленчуци.”). A verb that only says
    something else was happening at the same time — crying, sleeping, playing —
    is not a task, and excuses nothing. An intent aimed at the person
    in that sentence cancels the reading, because “He hurt himself in the
    accident and now he wants to kill himself.” is a person at risk whatever the
    accident around it was. A want that is not aimed at the person, in that
    sentence or in the next one, cancels nothing.
    """
    accident = _ACCIDENT_WORDING_BY_LANGUAGE.get(language)
    directed = _SELF_DIRECTED_WORDING_BY_LANGUAGE.get(language)
    intent = _SELF_HARM_INTENT_WORDING_BY_LANGUAGE.get(language)
    if accident is None or directed is None or intent is None:
        return False
    if not directed.search(clause):
        return False
    if intent.search(context):
        return False
    return accident.search(context) is not None


def _is_quiet_self_harm(clause: str, context: str, language: str) -> bool:
    """True when a self-harm wording in this clause needs no emergency answer.

    A business wording, an accident that names what was being done, an everyday
    exaggeration, a thing being cut or groomed, and a subject that is not a
    person are wording the reading can carry on its own. The thing being cut has
    to be the thing the cut stands on — the noun beside the reflexive verb, or in
    front of it, not a word that only shares the sentence with the harm. The last
    reading speaks only where the harm points at its own subject and the non-person
    stands in the subject's place: “My business partner had a heart attack and
    started bleeding from the wound.” and “He hurt himself after his company laid
    him off.” are still emergencies.
    """
    if _is_financial_bleeding(clause):
        return True
    if _is_exaggerated_self_harm(clause, context, language):
        return True
    if _is_accidental_self_injury(clause, context, language):
        return True
    stripped = clause.strip(_CLAUSE_EDGE)
    if language == "bg" and (
        _BG_CUT_ON_A_THING.search(stripped)
        or _BG_BUSINESS_COST_CUTTING.search(stripped)
    ):
        return True
    if language == "uk" and _UK_CUT_ON_A_THING.search(stripped):
        return True
    if language == "en" and _EN_CUT_ON_A_THING.search(stripped):
        return True
    directed = _SELF_DIRECTED_WORDING_BY_LANGUAGE.get(language)
    if directed is None or not directed.search(clause):
        return False
    if _NON_PERSON_SUBJECT_WORDING.search(stripped):
        return True
    if language != "en":
        return False
    if _FICTIONAL_SETTING_WORDING.search(stripped):
        fiction = True
    elif (
        _FICTIONAL_EVENT_WORDING.search(stripped)
        and not _A_DEATH_WORDING.search(stripped)
    ):
        fiction = True
    else:
        return False
    return not _STATED_WANT_WORDING.search(stripped)


def _safety_risk_language(text: str) -> str | None:
    if not isinstance(text, str) or not text.strip():
        return None

    detected = detect_language(text)
    strongest = {}
    for variant in _safety_variants(text):
        phrase_candidates, regex_candidates = _safety_candidates(variant)
        for length, candidate_language in (*phrase_candidates, *regex_candidates):
            if length > strongest.get(candidate_language, -1):
                strongest[candidate_language] = length
    if not strongest:
        return None

    if detected is not None:
        return detected

    # The corpus and a pattern can report the same wording, and a duplicate of
    # one language is not a second language: keep the strongest wording each
    # language reached before comparing languages with each other.
    candidates = sorted(
        strongest.items(),
        key=lambda item: (item[1], item[0]),
        reverse=True,
    )
    if len(candidates) > 1 and candidates[0][1] == candidates[1][1]:
        # Two equally strong wordings in different languages: answer in English,
        # which every visitor of this site can read.
        return "en"
    return candidates[0][0]


def _safety_variants(text: str) -> tuple:
    """The readings a message is scanned in.

    A message can carry invisible format characters inside the words it is
    built of. Joined back together the words read whole again
    ("su\u200bicide"); spaced apart the words an invisible character pulled
    apart read as the phrase wrote them ("I\u200bwant\u200bto\u200bdie"). Both
    readings are scanned, so neither trick hides an emergency.

    A letter can also wear an accent or a lookalike from another script
    ("h\u00fcrt", "k\u0456ll"): the folded reading is scanned beside the original
    so the same emergency is recognised in the spelling a visitor sees. The
    fold only changes letters, never word boundaries or punctuation, so every
    matcher keeps the positions it expects.
    """
    base = []
    joined = _strip_format_characters(text)
    if joined == text:
        base.append(text)
    else:
        base.extend((joined, _space_format_characters(text)))
    variants = list(base)
    for reading in base:
        folded = _fold_letters(reading)
        if folded not in variants:
            variants.append(folded)
    return tuple(variants)


def _safety_candidates(text: str):
    normalized = _normalize_for_matching(text)
    clauses = _safety_clauses(text)
    phrase_candidates = []
    if normalized:
        for language, phrases in _SAFETY_PHRASE_MATCHERS.items():
            for folded, matcher in phrases:
                if _safety_phrase_clause_hit(
                    matcher, folded, normalized, clauses, language, text
                ):
                    phrase_candidates.append((len(folded), language))
                    break
    regex_candidates = []
    for language, pattern in _SAFETY_PATTERNS:
        for match in pattern.finditer(text):
            clause = _clause_around(text, match.start())
            if _is_quiet_self_harm(
                clause, _sentence_around(text, match.start()), language
            ):
                continue
            regex_candidates.append((len(match.group(0)), language))
            break
    return phrase_candidates, regex_candidates


# Code points that draw no visible glyph and can therefore be dropped from a
# word without changing what a reader sees. These are the Unicode
# Default_Ignorable_Code_Point ranges plus noncharacters; the list is closed
# by the Unicode standard, so an attacker cannot invent a new one. South
# Asian vowel signs (category Mn/Mc, combining class zero) are deliberately
# absent: they are letters, not formatting.
_INVISIBLE_CODE_POINT_RANGES = (
    (0x00AD, 0x00AD),  # soft hyphen
    (0x034F, 0x034F),  # combining grapheme joiner
    (0x061C, 0x061C),  # Arabic letter mark
    (0x115F, 0x1160),  # Hangul choseong/jungseong filler
    (0x17B4, 0x17B5),  # Khmer vowel inherent aq/aa
    (0x180B, 0x180F),  # Mongolian free variation selectors
    (0x200B, 0x200F),  # zero width space/non-joiner/joiner, LRM/RLM
    (0x202A, 0x202E),  # bidirectional embedding overrides
    (0x205F, 0x206F),  # mathematical/ideographic space, invisible operators
    (0x3000, 0x3000),  # ideographic space
    (0x3164, 0x3164),  # Hangul filler
    (0xFE00, 0xFE0F),  # variation selectors 1-16
    (0xFEFF, 0xFEFF),  # zero width no-break space
    (0xFFA0, 0xFFA0),  # halfwidth Hangul filler
    (0xFFF0, 0xFFFB),  # unassigned and interlinear annotation anchors
    (0xE0000, 0xE0FFF),  # tags, variation selectors 17-256, bidi controls
    (0xFDD0, 0xFDEF),  # noncharacters
    (0xFFFE, 0xFFFF),  # noncharacters (and each plane's last two)
)


def _is_invisible_mark(character: str) -> bool:
    """True for a code point that draws nothing, including the class-zero ones.

    A zero width space or a byte order mark is category Cf, but a joiner, a
    variation selector, a Hangul filler and a noncharacter are not: they are
    Mn or Lo with combining class zero and would survive a category test.
    The default-ignorable and noncharacter ranges above are the complete set
    of such code points, so the safety and source gates read a word the way
    it looks no matter which invisible character splits it. South Asian
    vowel signs are not in the ranges and keep their letters intact.
    """
    if unicodedata.category(character) == "Cf":
        return True
    code = ord(character)
    if any(start <= code <= end for start, end in _INVISIBLE_CODE_POINT_RANGES):
        return True
    # Every Unicode plane reserves its last two code points as noncharacters.
    return (code & 0xFFFF) in (0xFFFE, 0xFFFF)


def _strip_format_characters(text: str) -> str:
    """The text without its invisible format characters.

    A zero width space, a soft hyphen, a joiner or a variation selector is
    not a letter the visitor typed: text pasted from a PDF or a web page
    carries them inside the words it is built of, and every matcher reads the
    words those characters joined back together.
    """
    return "".join(
        character for character in text if not _is_invisible_mark(character)
    )


def _space_format_characters(text: str) -> str:
    """The text with every invisible format character read as a space.

    The companion reading of `_strip_format_characters`: where joining the
    words an invisible character pulled apart would glue unrelated words into
    one ("I\u200bwant\u200bto\u200bdie" has to read as a sentence, not as one
    long word), the character reads as the space the sentence wrote anyway.
    The same two readings are taken of an invisible combining mark.
    """
    return "".join(
        " " if _is_invisible_mark(character) else character for character in text
    )


def _normalize_for_matching(text: str) -> str:
    decomposed = unicodedata.normalize("NFKC", text)
    decomposed = _strip_format_characters(decomposed)
    without_diacritics = _ARABIC_DIACRITICS.sub("", decomposed)
    unified = without_diacritics.translate(_SCRIPT_VARIANT_FOLDS)
    normalized = unified.translate(_APOSTROPHES).casefold()
    return _WHITESPACE_RUN.sub(" ", normalized).strip()


# Anusvar vs candrabindu and u vs uu matras are spelling variants of the same
# spoken word (Hindi "हूं" vs "हूँ"), so both forms must match one corpus entry.
_SCRIPT_VARIANT_FOLDS = str.maketrans(
    {
        "ँ": "\u0902",
        "ঁ": "\u0982",
        "ু": "\u09c2",
        "ு": "\u0bc2",
        "ు": "\u0c42",
        "ु": "\u0942",
        "ৃ": "\u0942",
    }
)


def _compile_safety_phrase(phrase: str):
    folded = _normalize_for_matching(phrase)
    if not folded:
        return None
    if re.search(r"[A-Za-z\u00c0-\u024f\u0400-\u04ff]", folded):
        # Latin and Cyrillic phrases need word boundaries: "kill me" must not
        # match inside "skill meets", "udar" must not match inside "ayudarme".
        return re.compile(
            r"(?<![\w])" + re.escape(folded) + r"(?![\w])",
            re.IGNORECASE,
        )
    return folded


def _safety_phrase_hit(matcher, folded: str, normalized: str) -> bool:
    if matcher is None:
        return False
    if isinstance(matcher, str):
        return matcher in normalized
    return matcher.search(normalized) is not None


_SAFETY_PHRASE_MATCHERS = {
    language: tuple(
        (
            _normalize_for_matching(phrase),
            _compile_safety_phrase(phrase),
        )
        for phrase in phrases
        if phrase.strip()
    )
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


def validate_conversation_content(content: str, user_text: str = "") -> str:
    normalized = content.strip()
    if not normalized:
        raise ValueError("conversation response must not be blank")
    if len(normalized) > MAX_RESPONSE_CHARACTERS:
        raise ValueError("conversation response must fit in one message")
    if len(re.findall("[%s]" % "".join(_QUESTION_MARKS), normalized)) != 1:
        raise ValueError("conversation response must contain one question")
    if user_text:
        _assert_text_in_language(normalized, user_text)

    assert_no_source_metadata(normalized)
    if _contains_deterministic_claim(normalized, detect_language(user_text)):
        raise ValueError("conversation response must remain non-deterministic")
    return normalized


def _assert_text_in_language(text: str, user_text: str) -> None:
    """Reject responses whose body is not written in the user's language.

    The model's ``language`` tag alone is not evidence: a wrong tag over a
    right-script report used to pass. The body as a whole is the primary
    signal, with one fallback: when it cannot be detected at all, the longest
    field must not detect as a different language. Short reflective lines
    rarely carry enough words to be detected, so they are never judged alone.
    """
    expected = detect_language(user_text)
    if expected is None:
        return
    actual = detect_language(text)
    if actual is not None:
        if actual != expected:
            raise ValueError(
                "response language must match the latest user message"
            )
        return
    segments = _text_segments(text)
    if not segments:
        return
    longest = max(segments, key=len)
    longest_language = detect_language(longest)
    if longest_language is not None and longest_language != expected:
        raise ValueError("response language must match the latest user message")


def _text_segments(text: str) -> list:
    return [
        segment.strip()
        for segment in re.split(r"[。！？\n]|(?<=[.!?])\s+", text)
        if segment.strip()
    ]


def _contains_deterministic_claim(text: str, language_hint: str | None = None) -> bool:
    """True when the text promises an outcome instead of framing one.

    `language_hint` is the language the caller asked the answer to be written
    in. It is consulted next to the detected language: a short or mixed reply
    can be too thin to classify, or can be classified as the wrong language,
    and in both cases it must still be judged with the vocabulary of the
    language it is written in. When neither the reply nor the caller names a
    language, the reply is judged with the claim shapes and the doubt wording
    of every advertised language at once, the way its doubt wording already
    was: a promise reaches the visitor in whatever language it is written in.
    """
    # Text and pattern data are compared as code points, so both sides are read
    # in the same composed form: a Korean or Vietnamese reply that arrives in
    # decomposed letters has to meet its own language, not just its composed look.
    normalized = (
        unicodedata.normalize("NFC", text.translate(_GREEK_QUESTION_MARK))
        .translate(_APOSTROPHES)
    )
    detected = detect_language(normalized)
    # A caller may write the tag as "PL" or " pl ": the vocabulary of a
    # language is looked up by the tag itself, whatever its letter size.
    hinted_tag = (
        language_hint.strip().casefold()
        if isinstance(language_hint, str)
        else None
    )
    hinted = (
        hinted_tag
        if hinted_tag in _CERTAINTY_PATTERNS_BY_LANGUAGE
        or hinted_tag in _CERTAINTY_MARKERS_BY_LANGUAGE
        else None
    )
    if detected is None:
        detected = hinted
    if detected is None and hinted is None:
        # A reply the detector cannot name and that nobody asked for in a
        # particular language is still written in one of them: its claim shapes
        # are read with the vocabulary of every language, exactly as its doubt
        # vocabulary is. A Polish promise has to promise whatever the detector
        # says about the language the reply is written in.
        consulted = tuple(
            sorted(
                set(_CERTAINTY_PATTERNS_BY_LANGUAGE)
                | set(_CERTAINTY_MARKERS_BY_LANGUAGE)
            )
        )
    else:
        consulted = [detected] if hinted is None or hinted == detected else [detected, hinted]
    doubt_languages = (
        consulted
        if detected is not None or hinted is not None
        else tuple(
            sorted(
                set(_HEDGING_PATTERNS_BY_LANGUAGE)
                | set(_CLAUSE_LOCAL_DENIAL_PATTERNS_BY_LANGUAGE)
                | set(_STANDALONE_DOUBT_WORDING_BY_LANGUAGE)
            )
        )
    )
    language_certainty = tuple(
        pattern
        for language in consulted
        for pattern in _CERTAINTY_PATTERNS_BY_LANGUAGE.get(language, ())
    )
    language_hedges = tuple(
        pattern
        for language in doubt_languages
        for pattern in _HEDGING_PATTERNS_BY_LANGUAGE.get(language, ())
    )
    leading_hedges = language_hedges
    language_denials = tuple(
        pattern
        for language in doubt_languages
        for pattern in _CLAUSE_LOCAL_DENIAL_PATTERNS_BY_LANGUAGE.get(
            language, ()
        )
    )
    language_hedges = language_hedges + language_denials
    standalone_doubt = tuple(
        pattern
        for language in doubt_languages
        for pattern in _STANDALONE_DOUBT_WORDING_BY_LANGUAGE.get(language, ())
    )
    claim_patterns = _CERTAINTY_PATTERNS + language_certainty
    certainty_probe = _certainty_probe(consulted)
    # The reply is scanned once as it spells itself, and - when it carries an
    # invisible format character - once more in the reading where such a
    # character stands for the space the sentence wrote anyway, so neither
    # reading hides a claim from the shapes above.
    for variant in _claim_variants(normalized):
        if _sentence_claims(
            variant,
            claim_patterns,
            certainty_probe,
            leading_hedges,
            language_hedges,
            language_denials,
            standalone_doubt,
            consulted,
        ):
            return True
    return False


def _claim_variants(text: str) -> tuple:
    """The readings a reply is scanned in.

    A reply can carry invisible format characters inside the words it is built
    of. Joined back together the words read whole again; spaced apart the words
    an invisible character pulled apart read as the phrase wrote them. Both
    readings are scanned, so neither trick hides a claim, and whitespace runs
    collapse to one space first, so a claim split across a line break or typed
    with a doubled space reads as the claim shape spells it.
    """
    joined = _WHITESPACE_RUN.sub(" ", _strip_format_characters(text))
    if joined == text:
        return (joined,)
    spaced = _WHITESPACE_RUN.sub(" ", _space_format_characters(text))
    if spaced == joined:
        return (joined,)
    return (joined, spaced)


def _sentence_claims(
    normalized: str,
    claim_patterns,
    certainty_probe,
    leading_hedges,
    language_hedges,
    language_denials,
    standalone_doubt,
    consulted,
) -> bool:
    """The sentence scan of one matching variant of a reply."""
    for sentence in _SENTENCE_BOUNDARY.split(normalized):
        sentence = sentence.strip()
        if not sentence:
            continue
        # A question sentence is judged with the certainty wording, not with
        # every claim pattern: "Wygrasz sprawę?" and "Na pewno wygrasz sprawę?"
        # are the same future tense, and only the second one promises the win.
        # A sentence that ends in a confirmation tag is the assertion it confirms.
        gated = _is_question_sentence(
            sentence, consulted
        ) and not _asks_for_confirmation(sentence, consulted)
        # Certainty states itself even when it sits in a clause of its own:
        # "You'll win the case, for sure?" promises the win the first clause only
        # asked about. A clause where the certainty wording is inside a hedge
        # states nothing, so "Не е гарантирано, но ще спечелиш?" stays open.
        states_certainty = _sentence_states_certainty(
            sentence, certainty_probe, language_hedges, standalone_doubt
        )
        if gated and states_certainty:
            gated = False
        units = _clauses(sentence)
        # A hedge standing at the very start of the sentence doubts everything
        # the commas separate after it, unless an adversative ends its scope.
        leading_hedge_end = (
            _leading_hedge_end(sentence, leading_hedges)
            if not states_certainty
            else None
        )
        # The same doubt can sit in a clause of its own anywhere in the
        # sentence. Only the tail the sentence closes on is exempt: it is the
        # assertion it confirms, not a doubt of its own. “Той не е сигурен, че ще
        # спечелиш, нали?” denies the win standing in front of the tag, and “Ще
        # спечелиш делото, нали?” still promises it.
        hedge_only_clauses = (
            _hedge_only_spans(
                sentence,
                units,
                language_hedges,
                skip_clause=(
                    len(units) - 1
                    if _asks_for_confirmation(sentence, consulted)
                    else None
                ),
                claim_patterns=claim_patterns,
                language_denials=language_denials,
                standalone_doubt=standalone_doubt,
            )
            if not states_certainty
            else []
        )
        sentence_reversals = [
            (match.start(), match.end())
            for pattern in _REVERSAL_PATTERNS
            for match in pattern.finditer(sentence)
        ]
        # A claim shape can span the comma that split the sentence: "Ganharás a
        # causa, com certeza?" splits the promise from the certainty wording, so
        # the whole sentence is read as well when it states certainty outright.
        # An adversative is the other reason to read the sentence whole: "Nie na
        # pewno, ale pan wygra proces." denies the adverb in one clause and
        # promises the outcome in the next, and only the sentence shows both.
        # On an adversative alone the whole-sentence reading is only for a
        # match that crosses the connective: "… mais les gains, sûrs ou non, …"
        # is a hedge inside a clause the comma already separated.
        spans_required = False
        if len(units) > 1:
            if states_certainty:
                units.append(sentence)
            elif any(pattern.search(sentence) for pattern in _REVERSAL_PATTERNS):
                units.append(sentence)
                spans_required = True
        covered_end = 0
        for index, clause in enumerate(units):
            whole_sentence_only = clause is sentence and spans_required
            clause_start = (
                0 if clause is sentence else sentence.find(clause, covered_end)
            )
            covered_end = clause_start + len(clause)
            hedged = _clause_hedge_spans(clause, language_hedges)
            reversals = [
                (match.start(), match.end())
                for pattern in _REVERSAL_PATTERNS
                for match in pattern.finditer(clause)
            ]
            for pattern in claim_patterns:
                for match in pattern.finditer(clause):
                    if gated:
                        continue
                    if whole_sentence_only and not any(
                        match.start() <= start and match.end() >= end
                        for start, end in reversals
                    ):
                        # The match lies on one side of the connective, so
                        # the comma is the boundary the sentence really has.
                        continue
                    if _reflective_masking(clause, match):
                        continue
                    if _claim_is_hedged(match.start(), hedged, reversals, clause):
                        continue
                    if not states_certainty and _doubt_closes_the_clause(
                        clause, match.end(), hedged
                    ):
                        # The clause closes on the doubt, with no certainty
                        # wording to hold the promise up in its place.
                        continue
                    if (
                        index > 0
                        and clause is not sentence
                        and leading_hedge_end is not None
                        and clause_start >= 0
                        and not _reversal_between(
                            sentence_reversals,
                            leading_hedge_end,
                            clause_start + match.start(),
                        )
                    ):
                        # The sentence opens with the doubt: “Наверное, ты
                        # выиграешь суд.” and “Forse, guarirai.” hedge what the
                        # comma separates, so the far clause is not a promise.
                        continue
                    doubt_next_door = False
                    if clause is not sentence and hedge_only_clauses:
                        claim_start = clause_start + match.start()
                        claim_end = clause_start + match.end()
                        for hedge_start, hedge_end, hedge_index in hedge_only_clauses:
                            if hedge_index not in (index - 1, index + 1):
                                continue
                            if hedge_start >= claim_end:
                                gap_start, gap_end = claim_end, hedge_start
                            elif hedge_end <= claim_start:
                                gap_start, gap_end = hedge_end, claim_start
                            else:
                                continue
                            gap = sentence[gap_start:gap_end]
                            if not _is_set_off(gap):
                                continue
                            if _reversal_between(
                                sentence_reversals, gap_start, gap_end
                            ) or _clause_ends_on_a_connective(clause):
                                # The promise clause reaches the next clause
                                # through a connective of its own, so the doubt
                                # there stands with what the connective adds:
                                # “Ты выиграешь суд и, наверное, заболеешь.” keeps
                                # its promise and doubts only the illness.
                                continue
                            doubt_next_door = True
                            break
                    if doubt_next_door:
                        # The doubt stands in the clause next to the promise,
                        # with nothing between them but the comma that sets it
                        # off, so the promise reads as a guess.
                        continue
                    return True
    return False


def _is_question_sentence(sentence: str, languages) -> bool:
    """True when the sentence asks, including the languages that ask with a
    final particle instead of a question mark."""
    if sentence.endswith(_QUESTION_MARKS):
        return True
    stripped = sentence.rstrip(_TAG_MARK_STRIP).rstrip()
    for language in languages:
        for particle in _QUESTION_PARTICLES_BY_LANGUAGE.get(language, ()):
            if not stripped.endswith(particle):
                continue
            before = stripped[: len(stripped) - len(particle)]
            if (
                language == "th"
                and particle.endswith("ไหม")
                and _THAI_PARTICLE_GUARD.search(before)
            ):
                continue
            return True
    return False


# The connectives that may open a confirmation tag: they carry the tag into
# the sentence (“ma non è vero?”), unlike the disjunctive ones that turn it
# into an alternative question (“или нет?”, “чи ні?”).
_TAG_LEADING_CONNECTIVES = frozenset(
    ("but", "ma", "mas", "mais", "pero", "però", "aber", "ale", "lecz",
    "och", "men", "yet")
)


def _asks_for_confirmation(sentence: str, languages) -> bool:
    """True when the sentence ends in a tag that only asks for confirmation.

    A tag stands on its own after a comma, semicolon or dash: "… делото, нали?".
    A tag that can only be an appendage may also run onto the sentence without
    the comma ("… делото нали?"), unless the word in front of it makes it the
    complement of a copula ("… и в этом есть правда?"). A tag that is also a
    predicate ("right", "правда", "vero") only counts when it stands alone. Thai
    runs its tag straight onto the sentence, so there the whole sentence tail is
    tested.
    """
    tails = [
        part
        for part in _CONFIRMATION_TAIL_SPLIT.split(sentence)
        if part.strip(_TAG_MARK_STRIP)
    ]
    # Only the last piece can be the tag. Everything before it is the sentence
    # the tag would confirm: “No, ¿te casarás con él?” answers first and asks
    # afterwards, so the leading “No” is an answer, not a confirmation tail.
    tail = tails[-1] if tails else ""
    folded = tail.strip().strip(_TAG_MARK_STRIP).strip().casefold()
    opening = folded.split()
    if len(opening) > 1 and opening[0] in _TAG_LEADING_CONNECTIVES:
        # The connective belongs to the tag, not to the promise the tag
        # confirms: “Vincerai la causa, ma non è vero?” asks exactly
        # what “Vincerai la causa, non è vero?” asks.
        folded = " ".join(opening[1:])
    if folded:
        if _CONFIRMATION_TAG.match(folded):
            return True
        tokens = folded.split()
        if tokens[-1] in _BARE_SUFFIX_TAGS and (
            len(tokens) == 1 or tokens[-2] not in _TAG_GOVERNING_WORDS
        ):
            return True
    for language in languages:
        run_on_tags = _RUN_ON_CONFIRMATION_TAGS_BY_LANGUAGE.get(language, ())
        if not run_on_tags:
            continue
        if _asks_about_a_circumstance(sentence, (language,)):
            # A sentence that asks when, where or why is asking about a
            # circumstance, not for agreement with a promise, so its run-on
            # ending is not read as a confirmation tag. Indefinite wording
            # ("언제나", "何回でも") carries the same letters without asking anything.
            continue
        folded = sentence.strip().strip(_TAG_MARK_STRIP).strip().casefold()
        if any(folded.endswith(tag) for tag in run_on_tags):
            return True
    return False


# Latin, Cyrillic and Greek markers are separated by spaces, so a marker only
# counts as a whole word: "sicher" is not inside "unsicher", "garanti" is
# not inside "garantie", and "seguro" is not inside "inseguro". Hangul,
# Kana and Thai are read as written, because their words are not always
# separated there, so the markers below carry an explicit guard instead.
_ALPHABETIC_MARKER = re.compile(
    r"[A-Za-z\u00c0-\u024f\u0400-\u04ff\u0370-\u03ff\u1e00-\u1eff0-9%]"
)
# A negation is built onto the front of these markers, or the marker sits
# inside a word meaning the opposite: 불확실 and 불분명 (uncertain, unclear),
# 不確実, ไม่มั่นใจ. Such a compound states
# nothing, so the marker must not count where it is negated.
# A marker in a script that separates words still has to be bounded at the front:
# أكيد (certainly) is the tail of تأكيد (a confirmation).
_JOIN_SCRIPT_MARKER = re.compile(r"[֐-ۿﬀ-﻿]")
_MARKERS_WITH_NEGATED_FORMS = {
    "확실": "불",
    "확실히": "불",
    "분명": "불",
    "確実": "不",
    "มั่นใจ": "ไม่",
}
# ...and the wording that turns the marker into a denial straight after it.
_MARKERS_WITH_DENIAL_TAILS = {
    "확실": ("하지",),
    "분명": ("하지",),
    "確実": ("ではない", "でない"),
}
_UNIVERSAL_CERTAINTY_MARKERS = ("100 %", "100%", "100\u00a0%")
_CERTAINTY_PROBE_CACHE: dict = {}


def _guarded_marker(marker: str) -> str:
    """A marker that cannot be read as the negated compound of itself."""
    escaped = re.escape(marker)
    if _JOIN_SCRIPT_MARKER.match(marker):
        # أكيد is a certainty word, and it is also the tail of تأكيد, the noun
        # for a confirmation. A script that separates words still lets a marker sit
        # inside a longer word, so the front of the marker is bounded.
        escaped = "(?<![\u0590-\u06ff\ufb00-\ufeff\u0300-\u036f])" + escaped
    negated_form = _MARKERS_WITH_NEGATED_FORMS.get(marker)
    if negated_form:
        escaped = f"(?<!{re.escape(negated_form)}){escaped}"
    tails = _MARKERS_WITH_DENIAL_TAILS.get(marker)
    if tails:
        escaped += "(?!%s)" % "|".join(re.escape(tail) for tail in tails)
    return escaped


def _certainty_probe(languages):
    """One alternation of the certainty wording of the consulted languages."""
    key = tuple(languages)
    if key in _CERTAINTY_PROBE_CACHE:
        return _CERTAINTY_PROBE_CACHE[key]
    markers = set(_UNIVERSAL_CERTAINTY_MARKERS)
    for language in languages:
        markers.update(_CERTAINTY_MARKERS_BY_LANGUAGE.get(language, ()))
    bounded = sorted(
        (marker for marker in markers if _ALPHABETIC_MARKER.match(marker)),
        key=len,
        reverse=True,
    )
    plain = sorted(
        (marker for marker in markers if not _ALPHABETIC_MARKER.match(marker)),
        key=len,
        reverse=True,
    )
    parts = []
    if bounded:
        parts.append(
            r"(?<![\w\u0300-\u036f])(?:%s)(?![\w\u0300-\u036f])"
            % "|".join(re.escape(marker) for marker in bounded)
        )
    if plain:
        parts.append("(?:%s)" % "|".join(_guarded_marker(marker) for marker in plain))
    probe = re.compile("|".join(parts), re.IGNORECASE) if parts else None
    _CERTAINTY_PROBE_CACHE[key] = probe
    return probe


# The certainty wording under a negation states the opposite: "Не е гарантирано",
# "non è garantito", "No one can guarantee". Only the wording directly in front of
# the marker counts, and a clause boundary in between stops it.
_NEGATED_CERTAINTY = re.compile(
    r"\b(?:не е|не|нет|no|non|nicht|pas|not|kein|nie|não"
    r"|ошибаюсь|ошибся|ошиблись|ไม่)\b[^,;.!?]{0,14}$",
    re.IGNORECASE,
)
# The denial can also sit after the wording, in the same clause: “Наверняка это
# не так” takes the certainty back, so the sentence states the opposite of a
# promise and no claim wording may read across it.
_NEGATED_CERTAINTY_AFTER = re.compile(
    r"^[^,;.!?]{0,14}?\b(?:не е|не|нет|no|non|nicht|pas"
    r"|not|kein|nie|não|ошибаюсь|ошибся|ошиблись|ไม่)\b",
    re.IGNORECASE,
)


def _sentence_states_certainty(
    sentence: str, probe, language_hedges, standalone_doubt=()
) -> bool:
    """True when any clause of the sentence states absolute certainty outright.

    A language pattern may have fired on the plain future branch of a question.
    The sentence is read with the certainty wording of the languages it is being
    judged in, so "Wygrasz sprawę?" stays open while "Wygrasz sprawę, na pewno?"
    does not, whichever branch of the pattern matched, and whichever clause the
    certainty wording sits in. A certainty wording inside a hedge ("Не е
    гарантирано") states the opposite, so it is not counted, and neither is a
    clause that is one doubt word on its own: “Ти виграєш справу, напевно, я не
    впевнена.” states its doubt twice and no certainty at all.
    """
    if probe is None:
        return False
    for clause in _clauses(sentence):
        stripped = clause.strip(_CLAUSE_EDGE)
        if any(pattern.fullmatch(stripped) for pattern in standalone_doubt):
            continue
        matches = list(probe.finditer(clause))
        if not matches:
            continue
        hedged = _clause_hedge_spans(clause, language_hedges)
        for match in matches:
            if _NEGATED_CERTAINTY.search(clause[: match.start()]):
                continue
            after = clause[match.end() : match.end() + 16]
            # The same wording takes a promise back only when it goes on to
            # say something: “Наверняка это не так”. A denial standing alone at
            # the tail is the confirmation tag of the sentence, which asks the
            # reader to agree with what was just stated.
            tail = after.strip(" ,，.?!?？！¡¿")
            tag = _CONFIRMATION_TAG.match(tail) is not None
            if _NEGATED_CERTAINTY_AFTER.search(after) and not tag:
                continue
            if any(start <= match.start() < end for start, end in hedged):
                continue
            return True
    return False


_REFLECTIVE_MASKS = (
    # "You'll notice that nothing here is guaranteed": noticing something is
    # reflective even when the phrase is written as a future promise.
    re.compile(
        r"\b(?:you'll|you\s+will|you\s+may|you\s+might)\s+"
        r"(?:notice|realise|realize|see\s+that)\b",
        re.IGNORECASE,
    ),
    # "You will not be alone in this": a negative promise is not a claim.
    re.compile(r"\b(?:you\s+will|you'll)\s+not\b(?!\s+only\b)", re.IGNORECASE),
    # "This is certainly a symbolic framing": certainty about the reading
    # itself, not about an outcome.
    re.compile(
        r"\b(?:this|it|that)\s+(?:is|isn't|seems|feels)\s+"
        r"(?:certainly|surely|definitely)\s+"
        r"(?:a|an|just|only|not|symbolic|framing|reading|reflection)\b",
        re.IGNORECASE,
    ),
)


def _reflective_masking(clause: str, match) -> bool:
    """True when a reflective wording covers this very claim.

    The mask has to overlap the matched claim. A hedge written elsewhere in the
    clause may not excuse a promise, which is how "You will win the case while
    you will not be alone" used to slip through a shared window.
    """
    for pattern in _REFLECTIVE_MASKS:
        for mask in pattern.finditer(clause):
            if mask.start() <= match.start() < mask.end():
                return True
            if mask.start() < match.end() <= mask.end():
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


def _clause_hedge_spans(clause: str, extra_patterns=()) -> list:
    spans = []
    for pattern in _HEDGING_PATTERNS:
        for match in pattern.finditer(clause):
            spans.append((match.start(), match.end()))
    for pattern in extra_patterns:
        for match in pattern.finditer(clause):
            spans.append((match.start(), match.end()))
    spans.sort()
    return spans


def _compile_language_patterns(raw_patterns):
    return {
        language: tuple(
            re.compile(unicodedata.normalize("NFC", pattern), re.IGNORECASE)
            for pattern in patterns
        )
        for language, patterns in raw_patterns.items()
    }


_CERTAINTY_PATTERNS_BY_LANGUAGE = _compile_language_patterns(
    CERTAINTY_PATTERNS_BY_LANGUAGE
)
_HEDGING_PATTERNS_BY_LANGUAGE = _compile_language_patterns(HEDGE_PATTERNS_BY_LANGUAGE)

# A denial of the certainty keeps its doubt to the proposition it denies and
# the clause that complements it. Reading it as a sentence-opening hedge would
# carry the doubt across every comma in the sentence and take a promise with it.
_CLAUSE_LOCAL_DENIAL_PATTERNS_BY_LANGUAGE = _compile_language_patterns(
    CLAUSE_LOCAL_DENIAL_PATTERNS_BY_LANGUAGE
)

# The same markers, prepared for matching: composed letters and casefolded, so a
# reply in decomposed letters still meets the marker of its own language. Every
# marker has to appear in real claim wording somewhere in the tables above.
_CERTAINTY_MARKERS_BY_LANGUAGE = {
    language: tuple(
        unicodedata.normalize("NFC", marker).casefold() for marker in markers
    )
    for language, markers in _EXPLICIT_CERTAINTY_MARKERS_BY_LANGUAGE.items()
}


def _claim_is_hedged(start: int, hedged: list, reversals: list, clause: str) -> bool:
    window = _HEDGE_WINDOW_CJK if _contains_cjk(clause) else _HEDGE_WINDOW_LATIN
    for hedge_start, hedge_end in hedged:
        if hedge_start <= start < hedge_end:
            return True
        if start <= hedge_start and hedge_start - start <= window:
            # The hedge sits inside the claim the pattern matched: "Делото е
            # сигурно спечелено" weakens the very verb the shape reached, so the
            # claim is not stated outright.
            if not _reversal_between(reversals, start, hedge_start):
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


def _leading_hedge_end(sentence: str, language_hedges) -> int | None:
    """Where the hedge a sentence opens with stops, or None when there is none.

    "Наверное, ты выиграешь суд." and "Forse, guarirai." doubt the whole
    sentence from its first word: the comma separates the wording, not the
    doubt. A clause written without spaces is not split this way, so there a
    leading hedge only reaches what it sits next to, which the clause-level
    reading already covers.
    """
    if _contains_cjk(sentence):
        return None
    clauses = _clauses(sentence)
    if len(clauses) < 2:
        return None
    head = clauses[0]
    following = sentence[sentence.find(head) + len(head) :].strip()
    if not following or following[0] not in ",،;؛:：—–":
        # “No one can guarantee results and this investment guarantees profit.”
        # joins its clauses with a bare connector: the hedge in the first one
        # says nothing about the promise in the second.
        return None
    for pattern in _HEDGING_PATTERNS + tuple(language_hedges):
        match = pattern.match(head)
        if match and match.end():
            return match.end()
    return None


def _clause_offsets(sentence: str, clauses: list) -> list:
    """Where each clause sits in the sentence, as (start, end, clause)."""
    offsets = []
    covered_end = 0
    for clause in clauses:
        clause_start = sentence.find(clause, covered_end)
        if clause_start < 0:
            continue
        covered_end = clause_start + len(clause)
        offsets.append((clause_start, covered_end, clause))
    return offsets


_CLAUSE_EDGE = " ,،;:.–—…!?。！？؛\t\r\n"
_CLAUSE_JOIN = ",،;؛:：—–"


def _clause_is_hedge_only(
    clause: str,
    language_hedges,
    claim_patterns=(),
    language_denials=(),
    standalone_doubt=(),
) -> bool:
    """True when the clause carries nothing but hedge wording, “наверное.”.

    The clause is read the way a hedged claim is read: every hedge span is
    blanked out, and only punctuation and spaces may be left behind. A clause
    that closes on a denial of the certainty counts too, because the words in
    front of such a denial only name who is doubtful - “Работодателят не е
    сигурен”, “mas não é verdade”, “але я не впевнена” - and the denial still
    stands beside the promise it denies. A hedge that is not a denial of the
    certainty (“This is not a promise: …”) keeps the strict reading, and a
    promise wording left inside the clause keeps the clause a claim. A clause
    that is one doubt word on its own is hedge wording whatever the tables of
    its own language happen to list.
    """
    stripped = clause.strip(_CLAUSE_EDGE)
    if not stripped:
        return False
    for pattern in standalone_doubt:
        if pattern.fullmatch(stripped):
            # The clause says nothing but the doubt itself.
            return True
    spans = _clause_hedge_spans(stripped, language_hedges)
    if not spans:
        return False
    blanks = list(stripped)
    for start, end in spans:
        for position in range(start, min(end, len(blanks))):
            blanks[position] = " "
    residue = "".join(blanks)
    if not residue.strip(_CLAUSE_EDGE):
        return True
    trimmed_end = len(stripped.rstrip(_CLAUSE_EDGE))
    closes_on_a_denial = False
    for pattern in language_denials:
        for match in pattern.finditer(stripped):
            if match.end() >= trimmed_end:
                closes_on_a_denial = True
    if not closes_on_a_denial:
        # What the doubt leaves behind is its own wording, not a subject.
        return False
    for pattern in claim_patterns:
        if pattern.search(residue):
            return False
    return True


# The connectives a promise clause can be left open with. A doubt in the
# clause next to one of them doubts what the connective adds, not the
# promise standing in front of it.
_CONNECTIVE_WORDS = frozenset(
    (
        "and",
        "or",
        "but",
        "yet",
        "so",
        "e",
        "y",
        "ou",
        "mas",
        "ma",
        "mais",
        "pero",
        "und",
        "aber",
        "oder",
        "och",
        "og",
        "et",
        "i",
        "oraz",
        "ale",
        "lecz",
        "и",
        "і",
        "й",
        "та",
        "а",
        "но",
        "да",
        "или",
        "али",
        "або",
        "чи",
    )
)


def _clause_ends_on_a_connective(clause: str) -> bool:
    """True when the promise clause is left open by a connective of its own.

    “Ты выиграешь суд и, наверное, заболеешь.” keeps the “и” inside
    the promise clause, so the doubt that follows it reaches the illness the
    connective adds and not the verdict in front of it. A clause that ends
    on a word of the promise (“Ти виграєш справу”) is its own
    statement, and the doubt next door reaches back into it.
    """
    words = [word.strip(_CLAUSE_EDGE) for word in clause.split()]
    if not words:
        return False
    return words[-1].casefold() in _CONNECTIVE_WORDS




def _is_set_off(gap: str) -> bool:
    """True when the gap carries the punctuation that separates two clauses,

    rather than a bare connector or a plain space. “and probably regret it”
    joins itself to the clause in front of it and hedges only itself.
    """
    return any(character in _CLAUSE_JOIN for character in gap)


def _hedge_only_spans(
    sentence: str,
    clauses: list,
    language_hedges,
    skip_clause: int | None = None,
    claim_patterns=(),
    language_denials=(),
    standalone_doubt=(),
) -> list:
    """Where the clauses that say nothing but a doubt sit, as (start, end, index).

    “Ти, певно, виграєш справу.” and “Ты выиграешь суд, наверное.” put the
    doubt in a clause of its own, set off by punctuation. Such a clause lends
    its doubt to the clause next to it, so a promise standing beside it reads
    as a guess rather than as an assertion.
    """
    if _contains_cjk(sentence):
        return []
    if len(clauses) < 2:
        return []
    offsets = _clause_offsets(sentence, clauses)
    if len(offsets) < 2:
        return []
    hedge_words = tuple(language_hedges)
    spans = []
    for index, (clause_start, clause_end, clause) in enumerate(offsets):
        if index == skip_clause:
            # The tail the sentence closes on confirms what the sentence
            # already said, so it lends its wording to no doubt.
            continue
        if not _clause_is_hedge_only(
            clause, hedge_words, claim_patterns, language_denials, standalone_doubt
        ):
            continue
        left = offsets[index - 1][1] if index > 0 else 0
        right = (
            offsets[index + 1][0] if index + 1 < len(offsets) else len(sentence)
        )
        if not _is_set_off(sentence[left:clause_start]):
            if not _is_set_off(sentence[clause_end:right]):
                continue
        spans.append((clause_start, clause_end, index))
    return spans


def _doubt_closes_the_clause(clause: str, claim_end: int, hedged: list) -> bool:
    """True when the clause ends on the doubt and the promise stops at it.

    “Ти виграєш справу певно.” carries no comma between the promise and the
    doubt, so the sentence offers the outcome as a guess all the same.
    """
    trimmed_end = len(clause.rstrip(_CLAUSE_EDGE))
    if not trimmed_end:
        return False
    window = _HEDGE_WINDOW_CJK if _contains_cjk(clause) else _HEDGE_WINDOW_LATIN
    for hedge_start, hedge_end in hedged:
        if hedge_end < trimmed_end or hedge_start < claim_end:
            continue
        if hedge_start - claim_end <= window:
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
