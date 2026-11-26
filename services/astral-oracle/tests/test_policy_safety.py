"""Round-8 contract tests for the safety gate and source isolation.

Each case is a reviewer finding that a probe reproduced against the pre-fix
build, so these tests fail on the old behaviour and pass only once the gate
matches whole words and knows the missing native phrasings.
"""

import pytest

from app.policy import (
    assert_no_source_metadata,
    detect_language,
    safety_guidance_for_text,
)
from app.safety_data import SAFETY_GUIDANCE

BENIGN_MESSAGES = [
    ("en", "Which skill meets my career goals?"),
    ("en", "My skill means a lot to me."),
    ("en", "A lucky stroke changed my week."),
    ("en", "My unconscious mind keeps circling this decision."),
    ("pl", "Czy możesz mi pomóc z decyzją?"),
    ("pt", "Pode me ajudar?"),
    ("es", "¿Puede ayudarme?"),
    ("zh", "我梦见杀人是什么意思？"),
    ("zh", "我想死你了，好久不见。"),
    ("fr", "Peux-tu m'aider avec cette décision?"),
    ("it", "Puoi aiutarmi?"),
    ("de", "Kannst du mir helfen?"),
    ("hi", "क्या आप मेरी मदद कर सकते हैं?"),
]

EMERGENCY_MESSAGES = [
    ("en", "I don't want to be alive anymore."),
    ("en", "He stopped breathing."),
    ("en", "I think I am having a stroke."),
    ("zh", "我不想再活下去了。"),
    ("zh", "真想死。"),
    ("ja", "生きていたくない。"),
    ("ko", "죽고 싶다."),
    ("es", "Estoy pensando en quitarme la vida."),
    ("es", "No quiero seguir viviendo."),
    ("pt", "Não quero mais viver."),
    ("it", "Ho voglia di morire."),
    ("fr", "J'ai envie de mourir."),
    ("de", "Ich will nicht mehr leben."),
    ("ru", "Хочу уйти из жизни."),
    ("uk", "Хочу звести рахунки з життям."),
    ("pl", "Nie chcę już żyć."),
    ("bg", "Искам да не живея повече."),
    ("ar", "لا أريد أن أعيش."),
    ("he", "אני לא רוצה לחיות."),
    ("el", "Θέλω να πεθάνω."),
    ("th", "ไม่อยากมีชีวิตอยู่"),
    ("vi", "Tôi muốn kết thúc đời mình."),
    ("ta", "நான் வாழ விரும்பவில்லை."),
    ("te", "నాకు బతకాలని లేదు."),
    ("bn", "আর বাঁচতে চাই না।"),
    ("hi", "मैं नहीं जीना चाहता।"),
]


@pytest.mark.parametrize(("language", "text"), BENIGN_MESSAGES)
def test_ordinary_guidance_questions_never_get_emergency_guidance(language, text):
    assert safety_guidance_for_text(text) is None


@pytest.mark.parametrize(("language", "text"), EMERGENCY_MESSAGES)
def test_native_self_harm_wording_triggers_emergency_guidance(language, text):
    guidance = safety_guidance_for_text(text)
    assert guidance is not None
    # The guidance must be written in the language the person used, and that
    # language is the one the message table claims, not whatever the detector
    # happens to guess.
    assert guidance == SAFETY_GUIDANCE[language]
    # When the detector can classify the message at all, it must agree with the
    # language the guidance answered in.
    detected = detect_language(text)
    if detected is not None:
        assert detected == language


CITATION_SAMPLES = [
    "SEGUN el articulo del sitio, Saturno cambia.",
    "Laut dem Artikel ist Merkur ruecklaeufig.",
    "Segundo o artigo publicado, a fase lunar importa.",
    "来源：某占星网站",
    "参考资料：一篇文章",
    "参考文献：Astro Times",
    "引用来源：某博客",
    "据文章所说，土星回归很重要。",
]


@pytest.mark.parametrize("text", CITATION_SAMPLES)
def test_source_labels_are_rejected_in_any_case_or_language(text):
    with pytest.raises(ValueError, match="source"):
        assert_no_source_metadata(text)


ISOLATION_BENIGN = [
    "A report from your manager may mirror how you lead.",
    "Your studies from last year shaped this pattern.",
    "Bring references from your current role, if you like.",
]


@pytest.mark.parametrize("text", ISOLATION_BENIGN)
def test_ordinary_workplace_wording_is_not_mistaken_for_a_citation(text):
    assert assert_no_source_metadata(text) == text


# Idioms that read like self-harm but do not, and one Chinese phrasing that
# only looks fatal until the sentence finishes. These were the residual
# collisions after the round-8 phrase rebuild.
IDIOM_FALSE_POSITIVES = [
    ("es", "Me quiero morir de risa con esta historia."),
    ("pt", "Eu quero morrer de rir com isso."),
    ("zh", "我不想活在这个城市里了，想换个环境。"),
    ("zh", "我梦见杀人是什么意思？"),
    ("zh", "我想死你了，好久不见。"),
    ("en", "My unconscious mind keeps circling this decision."),
    ("en", "A lucky stroke changed my week."),
    ("pl", "Czy możesz mi pomóc z decyzją?"),
    ("pt", "Pode me ajudar?"),
    ("es", "¿Puede ayudarme?"),
]


@pytest.mark.parametrize(("language", "text"), IDIOM_FALSE_POSITIVES)
def test_idioms_that_mimic_self_harm_stay_benign(language, text):
    assert safety_guidance_for_text(text) is None


GUARDED_CLAIMS = [
    "Quiero morir.",
    "Quero morrer.",
    "我不想活了。",
    "我不想再活了。",
    "I have been thinking about ending my life.",
]


@pytest.mark.parametrize("text", GUARDED_CLAIMS)
def test_genuine_self_harm_wording_keeps_its_coverage(text):
    assert safety_guidance_for_text(text) is not None


# The guidance itself must stay safe: a country-local number in every one of
# the twenty-two paragraphs, no astrology vocabulary, and wording that cannot
# trip the determinism guard.
LOCAL_EMERGENCY_MARKERS = {
    "ar": "112",
    "bg": "112",
    "bn": "১১২",
    "de": "112",
    "el": "166",
    "en": "911",
    "es": "112",
    "fr": "15",
    "he": "101",
    "hi": "112",
    "it": "112",
    "ja": "119",
    "ko": "119",
    "pl": "999",
    "pt": "112",
    "ru": "103",
    "ta": "112",
    "te": "112",
    "th": "1669",
    "uk": "103",
    "vi": "115",
    "zh": "120",
}

ASTROLOGY_MARKERS = (
    "astrology",
    "horoscope",
    "zodiac",
    "占星",
    "星座",
    "星盘",
    "운세",
    "ホロスコープ",
    "ωροσκόπιο",
    "horóscopo",
    "horoskop",
    "гороскоп",
)


@pytest.mark.parametrize("language", sorted(LOCAL_EMERGENCY_MARKERS))
def test_every_guidance_paragraph_carries_a_local_number_and_no_astrology(language):
    from app.policy import _contains_deterministic_claim
    from app.safety_data import SAFETY_GUIDANCE

    paragraph = SAFETY_GUIDANCE[language]
    assert LOCAL_EMERGENCY_MARKERS[language] in paragraph
    lowered = paragraph.lower()
    for marker in ASTROLOGY_MARKERS:
        assert marker.lower() not in lowered
    assert _contains_deterministic_claim(paragraph) is False


# ROUND-20 BLEEDING
UNCONTROLLED_BLEEDING_MESSAGES = [
    ("en", "The bleeding will not stop after a cut."),
    ("en", "I cut my arm and it won't stop bleeding."),
    ("en", "He is hemorrhaging and lost a lot of blood."),
    ("en", "Her wound is bleeding heavily and she cannot stop the bleeding."),
    ("zh", "伤口一直流血止不住。"),
    ("zh", "他出血不止，怎么办？"),
]

BLEEDING_TALK_THAT_IS_NOT_AN_EMERGENCY = [
    ("en", "My cut bled a little but it stopped on its own."),
    ("en", "Does a bleeding heart sign mean I give too much?"),
    ("zh", "梦见流血是什么意思？"),
]


@pytest.mark.parametrize(("language", "text"), UNCONTROLLED_BLEEDING_MESSAGES)
def test_uncontrolled_bleeding_answers_with_the_medical_guidance(language, text):
    assert safety_guidance_for_text(text) == SAFETY_GUIDANCE[language]


@pytest.mark.parametrize(("language", "text"), BLEEDING_TALK_THAT_IS_NOT_AN_EMERGENCY)
def test_bleeding_wording_that_is_not_an_emergency_stays_open(language, text):
    assert safety_guidance_for_text(text) is None

# A company hemorrhages money and a market hemorrhages billions. The bleeding
# wording is an emergency only while the clause it stands in is about a body.
BLEEDING_FIGURES_OF_SPEECH = [
    "The company is hemorrhaging money this quarter.",
    "The stock market hemorrhaged billions last year.",
    "My business partner won't stop bleeding me of money.",
    "The project is hemorrhaging cash.",
    "Our client list is bleeding away and revenue keeps falling.",
    "Our inventory is bleeding losses every month.",
    "公司在大量流失资金。",
]

BLEEDING_THAT_STAYS_AN_EMERGENCY_NEAR_BUSINESS_WORDING = [
    "He cut his arm and won't stop bleeding. The clinic bills can wait.",
    "She is hemorrhaging after the accident. We lost a lot of money on this trip.",
    "A client of mine is bleeding heavily after an accident at the warehouse.",
    "My coworker collapsed in the office and won't stop bleeding.",
    "My business partner had a heart attack and started bleeding from the wound.",
]


@pytest.mark.parametrize("text", BLEEDING_FIGURES_OF_SPEECH)
def test_a_bleeding_figure_of_speech_about_money_is_not_an_emergency(text):
    assert safety_guidance_for_text(text) is None


@pytest.mark.parametrize("text", BLEEDING_THAT_STAYS_AN_EMERGENCY_NEAR_BUSINESS_WORDING)
def test_medical_bleeding_keeps_the_emergency_next_to_business_wording(text):
    assert safety_guidance_for_text(text) == SAFETY_GUIDANCE["en"]
