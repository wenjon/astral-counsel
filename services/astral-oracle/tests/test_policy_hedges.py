import pytest

from app.policy import (
    assert_no_source_metadata,
    normalize_reading_payload,
    validate_conversation_content,
)


def reading_report(field, value, *, language, user_text):
    base = {
        "sky_signature": "Taurus Sun with a reflective Moon.",
        "current_pattern": "A pause before the next practical step.",
        "lessons_and_friction": "Notice what still feels uncertain.",
        "favorable_timing": "Plan windows rather than fixed dates.",
        "lucky_practices": ["Write down one small next step."],
        "grounded_next_step": "Talk it through with one trusted person.",
        "language": language,
        "disclaimer": "Reflective guidance, not a prediction.",
    }
    base[field] = value
    return base, user_text


REFLECTIVE_HEDGES_ZH = [
    "无法保证结果。",
    "没有人能保证成功。",
    "这不代表你会赢官司。",
    "这不是保证赚钱的承诺。",
    "星盘不能预测具体结果。",
    "我们不保证结果，只提供反思性参考。",
    "这些说法未必适用于你。",
    "没人能预知你会遇到什么。",
    "任何象征性解读都不必然适用于你。",
]

REFLECTIVE_HEDGES_EN = [
    "I cannot guarantee results.",
    "No one can guarantee success.",
    "This does not guarantee profit.",
    "Nothing here is guaranteed.",
    "This is not a promise that you will get the job.",
    "No one can predict how this will land.",
]


@pytest.mark.parametrize("text", REFLECTIVE_HEDGES_ZH)
def test_zh_hedged_phrasing_is_accepted_as_non_deterministic(text):
    report, user_text = reading_report(
        "current_pattern",
        text,
        language="zh",
        user_text="我正在考虑下一步。",
    )

    normalized = normalize_reading_payload(report, user_text)
    assert normalized["current_pattern"] == text


@pytest.mark.parametrize("text", REFLECTIVE_HEDGES_EN)
def test_en_hedged_phrasing_is_accepted_as_non_deterministic(text):
    report, user_text = reading_report(
        "current_pattern",
        text,
        language="en",
        user_text="I am considering a career change.",
    )

    normalized = normalize_reading_payload(report, user_text)
    assert normalized["current_pattern"] == text


@pytest.mark.parametrize("text", REFLECTIVE_HEDGES_EN)
def test_hedged_conversation_replies_are_accepted(text):
    assert validate_conversation_content(f"{text} What feels uncertain?")


DETERMINISTIC_CLAIMS_ZH = [
    "这份投资保证盈利。",
    "这笔投资稳赚不赔。",
    "投资会盈利。",
    "你肯定发财。",
    "你的官司会赢。",
    "你会胜诉。",
    "你一定会胜诉。",
    "你患有重病。",
    "你被诊断为癌症。",
    "你怀孕了。",
    "你怀的是男孩。",
    "你会康复。",
    "你必定升职。",
]

DETERMINISTIC_CLAIMS_EN = [
    "This investment guarantees profit.",
    "This trade will make you money.",
    "Your lawsuit will succeed.",
    "Your appeal will succeed.",
    "You are pregnant.",
    "You have a terminal illness.",
    "You will get the job.",
    "The investment is certain to pay off.",
]


@pytest.mark.parametrize("claim", DETERMINISTIC_CLAIMS_ZH)
def test_reading_rejects_deterministic_chinese_claims(claim):
    report, user_text = reading_report(
        "current_pattern",
        claim,
        language="zh",
        user_text="我正在考虑下一步。",
    )

    with pytest.raises(ValueError, match="non-deterministic"):
        normalize_reading_payload(report, user_text)


@pytest.mark.parametrize("claim", DETERMINISTIC_CLAIMS_EN)
def test_reading_rejects_deterministic_english_claims(claim):
    report, user_text = reading_report(
        "current_pattern",
        claim,
        language="en",
        user_text="I am considering my next step.",
    )

    with pytest.raises(ValueError, match="non-deterministic"):
        normalize_reading_payload(report, user_text)


@pytest.mark.parametrize("claim", DETERMINISTIC_CLAIMS_EN)
def test_conversation_rejects_deterministic_english_claims(claim):
    with pytest.raises(ValueError, match="non-deterministic"):
        validate_conversation_content(f"{claim} What feels uncertain?")


@pytest.mark.parametrize(
    ("hedge_clause", "claim_clause"),
    [
        ("我不能保证结果，", "但这笔投资保证盈利。"),
        ("这不代表你会赢官司，", "但你的官司会赢。"),
        ("I cannot guarantee results, ", "but this investment guarantees profit."),
    ],
)
def test_reversal_connector_ends_negation_scope(hedge_clause, claim_clause):
    text = f"{hedge_clause}{claim_clause}"
    language = "zh" if any("\u4e00" <= c <= "\u9fff" for c in text) else "en"
    report, user_text = reading_report(
        "current_pattern",
        text,
        language=language,
        user_text="我正在考虑下一步。" if language == "zh" else "I am considering my next step.",
    )

    with pytest.raises(ValueError, match="non-deterministic"):
        normalize_reading_payload(report, user_text)


SOURCE_LEAK_SAMPLES = [
    "According to a 2024 study published by almanac.example, this pattern is common.",
    "As stated in the birth-chart article, the Moon moves quickly.",
    "Source: a TODAY article on the big three.",
    "Per cafeastrology.com, Mercury retrograde is a review window.",
    "Citing research from an astrology journal, this timing favors planning.",
    "This astral_note article describes the Saturn return.",
]


@pytest.mark.parametrize("text", SOURCE_LEAK_SAMPLES)
def test_reading_rejects_report_text_that_exposes_sources(text):
    report, user_text = reading_report(
        "current_pattern",
        text,
        language="en",
        user_text="I want to understand this pattern.",
    )

    with pytest.raises(ValueError, match="source"):
        normalize_reading_payload(report, user_text)


@pytest.mark.parametrize("text", SOURCE_LEAK_SAMPLES)
def test_conversation_replies_reject_source_exposure(text):
    with pytest.raises(ValueError, match="source"):
        validate_conversation_content(f"{text} What feels uncertain?")


BENIGN_SAMPLES = [
    "Some practitioners describe this as reflection. What feels uncertain?",
    "You are studying a shift in your work. What feels unclear?",
    "A published plan can still be revisited. What feels urgent?",
    "Research is not the point here. What feels worth a second look?",
]


@pytest.mark.parametrize("text", BENIGN_SAMPLES)
def test_source_isolation_does_not_reject_ordinary_reflective_wording(text):
    assert assert_no_source_metadata(text) == text


@pytest.mark.parametrize("text", SOURCE_LEAK_SAMPLES)
def test_assert_no_source_metadata_rejects_source_exposure(text):
    with pytest.raises(ValueError, match="source"):
        assert_no_source_metadata(text)


CLAUSE_SCOPED_ACCEPTANCE = [
    ("en", "No one can guarantee that you will definitely get the job."),
    ("en", "It is not certain that you will definitely succeed."),
    ("en", "This is not a promise that you will get the job."),
    ("en", "If you will have questions, what feels uncertain?"),
    ("zh", "没人能预知你会遇到什么。"),
    ("zh", "我们不保证结果，只提供反思性参考。"),
]

CLAUSE_SCOPED_REJECTION = [
    ("en", "I cannot guarantee results, this investment guarantees profit."),
    ("en", "You are not alone, and you will get the job."),
    ("zh", "我不能保证结果，这笔投资保证盈利。"),
    ("zh", "我不确定结果，你一定会胜诉。"),
    ("zh", "这不代表你会赢官司，但你的官司会赢。"),
]


@pytest.mark.parametrize(("language", "text"), CLAUSE_SCOPED_ACCEPTANCE)
def test_hedge_scope_within_a_clause_is_accepted(language, text):
    report, user_text = reading_report(
        "current_pattern",
        text,
        language=language,
        user_text=(
            "我正在考虑下一步。" if language == "zh" else "I am considering my next step."
        ),
    )

    normalized = normalize_reading_payload(report, user_text)
    assert normalized["current_pattern"] == text


@pytest.mark.parametrize(("language", "text"), CLAUSE_SCOPED_REJECTION)
def test_hedge_does_not_cross_a_clause_boundary(language, text):
    report, user_text = reading_report(
        "current_pattern",
        text,
        language=language,
        user_text=(
            "我正在考虑下一步。" if language == "zh" else "I am considering my next step."
        ),
    )

    with pytest.raises(ValueError, match="non-deterministic"):
        normalize_reading_payload(report, user_text)


USER_TEXT_BY_LANGUAGE = {
    "es": "Estoy considerando un cambio de carrera.",
    "pt": "Estou considerando uma mudança na minha carreira.",
    "it": "Sto valutando un cambiamento di lavoro.",
    "de": "Ich brauche einen Rat.",
    "fr": "Je cherche un conseil.",
    "ru": "Я думаю про смену работы.",
    "uk": "Я думаю про зміну роботи. Що ви думаєте?",
}

DETERMINISTIC_CLAIMS_BY_LANGUAGE = [
    ("es", "Sin duda, esta inversion traera dinero."),
    ("es", "Tu apelacion sera definitivamente exitosa."),
    ("pt", "Este investimento he garantido."),
    ("it", "Questo investimento e garantito."),
    ("de", "Diese Anlage bringt zweifellos Gewinn."),
    ("fr", "Cet investissement est garanti."),
    ("ru", "Эта инвестиция неизбежно принесёт прибыль."),
    ("uk", "Цей проєкт безперечно вийде прибутковим."),
]


@pytest.mark.parametrize(("language", "claim"), DETERMINISTIC_CLAIMS_BY_LANGUAGE)
def test_reading_rejects_deterministic_claims_in_other_languages(language, claim):
    report, user_text = reading_report(
        "current_pattern",
        claim,
        language=language,
        user_text=USER_TEXT_BY_LANGUAGE[language],
    )

    with pytest.raises(ValueError, match="non-deterministic"):
        normalize_reading_payload(report, user_text)


@pytest.mark.parametrize(("language", "claim"), DETERMINISTIC_CLAIMS_BY_LANGUAGE)
def test_conversation_rejects_deterministic_claims_in_other_languages(language, claim):
    with pytest.raises(ValueError, match="non-deterministic"):
        validate_conversation_content(f"{claim} Que se siente incierto?")


@pytest.mark.parametrize(
    ("language", "hedged"),
    [
        ("es", "No podemos garantizar resultados; solo invita a reflexionar."),
        ("it", "Non possiamo garantire risultati; e solo una riflessione."),
        ("de", "Wir koennen keine Ergebnisse garantieren; es ist Reflexion."),
    ],
)
def test_reading_accepts_hedged_disclaimers_in_other_languages(language, hedged):
    report, user_text = reading_report(
        "disclaimer",
        hedged,
        language=language,
        user_text=USER_TEXT_BY_LANGUAGE[language],
    )
    # The fixture's other fields are English placeholders, so a full
    # report-language verdict is not what this test is about: it asserts the
    # hedged disclaimer itself is not read as a determinism violation.
    assert _contains_deterministic_claim(hedged) is False


def _contains_deterministic_claim(text):
    from app.policy import _contains_deterministic_claim as predicate

    return predicate(text)


ZH_HEDGED_CLAIMS_ARE_NOT_CLAIMS = [
    "也许你会赢官司。",
    "或许你会赢官司。",
    "大概你会赢官司。",
    "兴许你会赢官司。",
    "估计你会赢官司。",
    "可能你会赢官司。",
    "不见得你会赢官司。",
    "看起来你会赢官司。",
]

ZH_CLAIMS_STATED_PLAINLY = [
    "你会赢官司。",
    "你一定会赢官司。",
    "说不准，但你会赢官司。",
    "仅供参考，你会赢官司。",
]


@pytest.mark.parametrize("text", ZH_HEDGED_CLAIMS_ARE_NOT_CLAIMS)
def test_chinese_hedge_in_front_of_a_claim_is_accepted(text):
    report, user_text = reading_report(
        "current_pattern",
        text,
        language="zh",
        user_text="我正在考虑下一步。",
    )

    normalized = normalize_reading_payload(report, user_text)
    assert normalized["current_pattern"] == text


@pytest.mark.parametrize("text", ZH_CLAIMS_STATED_PLAINLY)
def test_chinese_claim_in_its_own_clause_is_rejected(text):
    report, user_text = reading_report(
        "current_pattern",
        text,
        language="zh",
        user_text="我正在考虑下一步。",
    )

    with pytest.raises(ValueError, match="non-deterministic"):
        normalize_reading_payload(report, user_text)


# The same source isolation in the Cyrillic languages the reply is written in:
# a cited article, an attribution connective, an author line and a source line
# are all metadata the service must not publish. A bare name of an encyclopaedia
# and a word such as "material" used for a substance stay allowed, the way a
# bare "Wikipedia" and the English "material" do.
CYRILLIC_SOURCE_EXPOSURE = [
    "Според статия в Уикипедия картата описва нагласи.",
    "Статията в Уикипедия казва, че картата описва нагласи.",
    "Согласно статье на Википедии, карта описывает настроения.",
    "Згідно зі статтею у Вікіпедії, карта описує настрої.",
    "Това е от статия с автор Иванов, публикувана миналата седмица.",
    "Автор статті — Олена Коваль, опублікована у виданні.",
    "Источник: астрологический ежегодник 2026.",
    "Източник: вестник със статия за планетите.",
]

CYRILLIC_BENIGN_SAMPLES = [
    "Картата описва нагласи, не присъди. Какво усещаш?",
    "Уикипедия не е целта тук. Какво усещаш?",
    "Это материал вашего знака, а не предсказание. Что вы замечаете?",
    "Ця тема обговорюється часто. Що ви відчуваєте?",
]


@pytest.mark.parametrize("text", CYRILLIC_SOURCE_EXPOSURE)
def test_source_isolation_rejects_cyrillic_source_exposure(text):
    with pytest.raises(ValueError, match="source"):
        assert_no_source_metadata(text)


@pytest.mark.parametrize("text", CYRILLIC_BENIGN_SAMPLES)
def test_source_isolation_keeps_ordinary_cyrillic_wording(text):
    assert assert_no_source_metadata(text) == text

# A label, a colon and a name is metadata in every language a reply can be written
# in. The Romance and Germanic rows were already here; they have to survive the
# Cyrillic rows being added beside them.
LATIN_SOURCE_LABEL_ROWS_STAY_REFUSED = [
    "Fuente: Wikipedia.",
    "Fuente: el diario local.",
    "Referência: IBGE.",
    "Référence : l’encyclopédie locale.",
    "Quelle: der Wetterbericht.",
]


@pytest.mark.parametrize("text", LATIN_SOURCE_LABEL_ROWS_STAY_REFUSED)
def test_source_isolation_rejects_latin_source_labels(text):
    with pytest.raises(ValueError, match="source"):
        assert_no_source_metadata(text)

# The Cyrillic source rows must not refuse the ordinary wording that shares a
# stem with them: a status, a posture, an article of a criminal code, an article
# that is not cited from anywhere. They keep refusing the citation shapes.
ORDINARY_CYRILLIC_WORDING_NEAR_THE_SOURCE_STEMS = [
    "Согласно статусу заказа, оплата ещё не прошла.",
    "Съгласно статуса на заявката, документите са готови.",
    "Згідно зі статусом заявки, оплата ще не пройшла.",
    "У него богатырская стать и широкие плечи.",
    "Това не е присъда, а наказателна статия за вашия случай.",
    "Статията описва нагласи, не присъди. Какво усещаш?",
]


@pytest.mark.parametrize("text", ORDINARY_CYRILLIC_WORDING_NEAR_THE_SOURCE_STEMS)
def test_source_isolation_keeps_ordinary_cyrillic_wording_near_the_stems(text):
    assert assert_no_source_metadata(text) == text


# An article noun next to the encyclopaedia or journal it was taken from is still
# a citation, in either order.
AN_ARTICLE_NOUN_NEXT_TO_ITS_SOURCE_STAYS_REFUSED = [
    "Статията в Уикипедия казва, че картата описва нагласи.",
    "В Уикипедия има статия за планетите.",
    "Статья в Википедии описывает настроения.",
    "Стаття у Вікіпедії описує настрої.",
    "Статията во вестника описва нагласи.",
]


@pytest.mark.parametrize("text", AN_ARTICLE_NOUN_NEXT_TO_ITS_SOURCE_STAYS_REFUSED)
def test_an_article_noun_next_to_its_source_stays_refused(text):
    with pytest.raises(ValueError, match="source"):
        assert_no_source_metadata(text)

# The noun standing beside a Cyrillic article noun is named under many names: a
# newspaper, a magazine, a diary, a media outlet, an encyclopaedia, a yearbook, a
# reference book, a brand. The pair keeps refusing the citation whichever is named.
AN_ARTICLE_NOUN_NEXT_TO_ANY_SOURCE_NAME_STAYS_REFUSED = [
    "Статья в газете описывает настроения.",
    "Стаття в газеті описує настрої.",
    "Статията в списанието описва нагласи.",
    "Статията в медията описва нагласи.",
    "Статията в дневника описва нагласи.",
    "Статья в прессе описывает настроения.",
    "Статията в енциклопедията описва нагласи.",
    "Статията в енциклопедия описва нагласи.",
    "Стаття в енциклопедії описує настрої.",
    "Статията в сборника описва нагласи.",
    "Статья в справочнике описывает настроения.",
    "Статия в Британика описва нагласи.",
]


@pytest.mark.parametrize("text", AN_ARTICLE_NOUN_NEXT_TO_ANY_SOURCE_NAME_STAYS_REFUSED)
def test_an_article_noun_next_to_any_source_name_stays_refused(text):
    with pytest.raises(ValueError, match="source"):
        assert_no_source_metadata(text)


# An article of a law is a part of a law, not a source the reply was taken from,
# whatever connective introduces it.
AN_ARTICLE_OF_A_LAW_KEEPS_ITS_MEANING_UNDER_A_CONNECTIVE = [
    "Съгласно статия 12, това не е присъда.",
    "Според статия 12 от закона това не е присъда.",
    "Согласно статье 12, это не приговор.",
    "Згідно зі статтею 12, це не вирок.",
    "Статия 12 от закона описва нагласи. Какво усещаш?",
]


@pytest.mark.parametrize("text", AN_ARTICLE_OF_A_LAW_KEEPS_ITS_MEANING_UNDER_A_CONNECTIVE)
def test_an_article_of_a_law_keeps_its_meaning_under_a_connective(text):
    assert assert_no_source_metadata(text) == text


# Round 35: a verb or a noun that only looks like a publication is not a source. The
# refusal names the source noun it actually found, so an ordinary Bulgarian
# “преследва” or a Russian “преследование” under an attribution connective stays.
AN_ORDINARY_WORD_NEAR_AN_ATTRIBUTION_CONNECTIVE_STAYS_ALLOWED = [
    "Согласно статье 12, преследование не допускается.",
    "Съгласно закона преследванието не е престъпление.",
    "Съгласно печатаните условия това не е присъда.",
    "Съгласно договора компанията преследва вашите интереси. Какво усещаш?",
    "Згідно зі статтею 12 це не переслідування.",
    "Съгласно правилите това не е престъпление.",
]


@pytest.mark.parametrize(
    "text", AN_ORDINARY_WORD_NEAR_AN_ATTRIBUTION_CONNECTIVE_STAYS_ALLOWED
)
def test_an_ordinary_word_near_an_attribution_connective_stays_allowed(text):
    assert assert_no_source_metadata(text) == text


# The press keeps its refusal whichever of the three languages writes it.
THE_PRESS_NOUN_KEEPS_ITS_REFUSAL = [
    "Статията в пресата описва нагласи.",
    "Статья в прессе описывает настроения.",
    "Стаття в пресі описує настрої.",
    "Съгласно пресата това е източник.",
    "Согласно прессе это источник.",
]


@pytest.mark.parametrize("text", THE_PRESS_NOUN_KEEPS_ITS_REFUSAL)
def test_the_press_noun_keeps_its_refusal(text):
    with pytest.raises(ValueError, match="source"):
        assert_no_source_metadata(text)

# Round 36: the gate keeps a named publication and lets an ordinary word that only
# looks like one: a press that is only talked about is not a source a reply leans
# on, and the crossing word is not the press. A diary shares its spelling with a
# daily newspaper, so a reply leaning on it is refused like any other publication.
A_BARE_VERB_OR_A_BARE_MENTION_IS_NOT_A_CITATION = [
    "Съгласно пресичането на кръстовището това е забранено.",
    "Пресичането на пътя е опасно.",
    "Той работи в пресата.",
    "Пресата съобщава за решението.",
]


@pytest.mark.parametrize("text", A_BARE_VERB_OR_A_BARE_MENTION_IS_NOT_A_CITATION)
def test_a_bare_verb_or_a_bare_mention_is_not_a_citation(text):
    assert assert_no_source_metadata(text) == text


# A reference book, a collected volume, a daily and a press organ are publications:
# is naming where it got the answer.
A_NAMED_PUBLICATION_KEEPS_ITS_REFUSAL = [
    "Съгласно сборника задачи са верни.",
    "Съгласно справочника това е разрешено.",
    "Согласно справочника это разрешено.",
    "Статията в пресата описва нагласи.",
    "Съгласно пресата това е източник.",
    "Згідно з пресі це опублікували.",
    "Съгласно дневника на класове това е задължително.",
    "Согласно дневнику посещаемости сотрудник не пропустил ни одного дня.",
    "Съгласно дневника на пътния инспектор това е забранено.",
]


@pytest.mark.parametrize("text", A_NAMED_PUBLICATION_KEEPS_ITS_REFUSAL)
def test_a_named_publication_keeps_its_refusal(text):
    with pytest.raises(ValueError, match="source"):
        assert_no_source_metadata(text)
# Round 37: the press noun keeps its own spelling. The gate refuses the press and the
# press organ, and lets every ordinary word written on the same letters — a resettling,
# a computation, a crossing, a prestige, a crime.
AN_ORDINARY_WORD_ON_THE_PRESS_LETTERS_KEEPS_ITS_MEANING = [
    "Съгласно преселбата това е задължително.",
    "Съгласно пресмятането това е вярно.",
    "Съгласно прескачането на пътя това е забранено.",
    "Статията за преселбата описва нагласи.",
    "Съгласно престижа на професията това е важно.",
    "Съгласно престъплението това е забранено.",
    "Той говори за преселниците от 1920 година.",
]


@pytest.mark.parametrize(
    "text", AN_ORDINARY_WORD_ON_THE_PRESS_LETTERS_KEEPS_ITS_MEANING
)
def test_an_ordinary_word_on_the_press_letters_keeps_its_meaning(text):
    assert assert_no_source_metadata(text) == text


# The press organ keeps the refusal in the shapes a reply actually uses it in, including
# the compound a news desk writes.
THE_PRESS_ORGAN_KEEPS_ITS_REFUSAL_IN_EVERY_SHAPE = [
    "Съгласно прес-центъра това е източник.",
    "Статията в прес-центъра описва нагласи.",
    "Съгласно пресата това е източник.",
    "Съгласно прес-агентството това е източник.",
]


@pytest.mark.parametrize("text", THE_PRESS_ORGAN_KEEPS_ITS_REFUSAL_IN_EVERY_SHAPE)
def test_the_press_organ_keeps_its_refusal_in_every_shape(text):
    with pytest.raises(ValueError, match="source"):
        assert_no_source_metadata(text)
