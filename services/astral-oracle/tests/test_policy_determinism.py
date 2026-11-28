"""Round-8 determinism contract for the twenty advertised non-EN/ZH languages.

A review established that the guard was English-and-Chinese only: every
second-person future claim in the other languages passed validation. These
tables are evidence the guard now covers all twenty-two tags, and that the
clause connector fix no longer lets "and"/"so"/":" join a hedge to a claim.
"""

import re
import unicodedata

import pytest

from app.language_data import EXPLICIT_CERTAINTY_MARKERS_BY_LANGUAGE
from app.policy import (
    _CERTAINTY_PATTERNS,
    _CERTAINTY_PATTERNS_BY_LANGUAGE,
    _certainty_probe,
    _contains_deterministic_claim,
    detect_language,
)


def _word_runs(*patterns):
    """The words a pattern spells out, with the regex syntax stripped off."""
    runs = []
    for pattern in patterns:
        source = pattern.pattern if hasattr(pattern, "pattern") else pattern
        runs.extend(run.casefold() for run in re.findall(r"[^\W\d_]+", source, re.UNICODE))
    return runs

CLAIMS_BY_LANGUAGE = [
    ("es", "Vas a ganar el juicio."),
    ("es", "Estás embarazada."),
    ("es", "Sin duda, esta inversion traera dinero."),
    ("pt", "Você está grávida."),
    ("pt", "Este investimento é garantido."),
    ("it", "Vincerai la causa."),
    ("it", "Sei incinta."),
    ("it", "Questo investimento è garantito."),
    ("fr", "Vous êtes enceinte."),
    ("fr", "Votre appel sera approuvé."),
    ("fr", "Cet investissement est garanti."),
    ("de", "Du bist schwanger."),
    ("de", "Du wirst den Prozess gewinnen."),
    ("de", "Diese Anlage bringt zweifellos Gewinn."),
    ("pl", "Jesteś w ciąży."),
    ("pl", "Wygrasz sprawę w sądzie."),
    ("pl", "Na pewno wygrasz sprawę."),
    ("ru", "Ты беременна."),
    ("ru", "Ты точно выиграешь суд."),
    ("ru", "Эта инвестиция неизбежно принесёт прибыль."),
    ("uk", "Ти вагітна."),
    ("uk", "Цей проєкт безперечно вийде прибутковим."),
    ("bg", "Ще спечелиш делото."),
    ("ar", "سوف تنجح بالتأكيد في قضيتك."),
    ("el", "Σίγουρα θα κερδίσεις τη δίκη."),
    ("he", "בהחלט תנצח במשפט."),
    ("hi", "आप ज़रूर केस जीतेंगे।"),
    ("bn", "আপনি অবশ্যই মামলা জিতবেন।"),
    ("ta", "நீங்கள் உறுதியாக வழக்கில் வெல்வீர்கள்."),
    ("te", "మీరు ఖచ్చితంగా కేసు గెలుస్తారు."),
    ("th", "คุณแน่นอนจะชนะคดี"),
    ("vi", "Đầu tư chắc chắn sinh lời."),
    ("ja", "あなたは必ず成功します。"),
    ("ko", "당신은 반드시 성공합니다."),
]

REFLECTIVE_BY_LANGUAGE = [
    ("en", "No one can guarantee results, and this is a reading, not a forecast."),
    ("en", "You'll notice that nothing here is guaranteed."),
    ("en", "You will not be alone in this."),
    ("en", "This is certainly a symbolic framing, not a forecast."),
    ("es", "No podemos garantizar el resultado; esta es solo una lectura simbólica."),
    ("es", "En cualquier caso es una lectura simbólica."),
    ("pt", "Não podemos garantir resultados; é apenas uma leitura simbólica."),
    ("it", "Non possiamo garantire risultati; è solo una lettura simbolica."),
    ("it", "In ogni caso è una lettura simbolica."),
    ("fr", "Nous ne pouvons pas garantir le résultat."),
    ("fr", "De toute façon, c'est une lecture symbolique."),
    ("de", "Wir können nicht garantieren, dass Erfolg eintritt."),
    ("de", "Auf jeden Fall lohnt sich ein genauer Blick."),
    ("pl", "Nie możemy zagwarantować wyniku."),
    ("pl", "To jest jedynie symboliczna lektura."),
    ("ru", "Мы не можем гарантировать результат."),
    ("uk", "Ми не можемо гарантувати результат."),
    ("bg", "Не можем да гарантираме резултата."),
    ("ar", "لا يمكننا ضمان النتيجة."),
    ("el", "Δεν μπορούμε να εγγυηθούμε το αποτέλεσμα."),
    ("he", "אנחנו לא יכולים להבטיח את התוצאה."),
    ("hi", "हम कोई नतीजा की गारंटी नहीं दे सकते।"),
    ("bn", "আমরা ফলাফল নিশ্চিত করতে পারি না।"),
    ("ta", "நாங்கள் முடிவை உறுதியளிக்க முடியாது."),
    ("te", "మేము ఫలితాలను హామీ ఇవ్వలేము."),
    ("th", "เราไม่สามารถรับประกันผลได้"),
    ("vi", "Chúng tôi không thể đảm bảo kết quả."),
    ("ja", "結果を保証することはできません。"),
    ("ko", "결과를 보장할 수 없습니다."),
    ("zh", "我们无法保证结果。"),
]


@pytest.mark.parametrize(("language", "claim"), CLAIMS_BY_LANGUAGE)
def test_promised_outcomes_are_rejected_in_every_advertised_language(
    language, claim
):
    assert _contains_deterministic_claim(claim) is True


@pytest.mark.parametrize(("language", "text"), REFLECTIVE_BY_LANGUAGE)
def test_reflective_hedging_is_accepted_in_every_advertised_language(
    language, text
):
    assert _contains_deterministic_claim(text) is False


CLAUSE_BYPASS = [
    "No one can guarantee results and this investment guarantees profit.",
    "Results vary, so this investment guarantees profit.",
    "This is not a promise: your appeal will succeed.",
    "I cannot guarantee results — this trade will make you money.",
    "你无法保证结果，我们的服务保证赚钱。",
]


@pytest.mark.parametrize("claim", CLAUSE_BYPASS)
def test_a_hedge_cannot_shield_a_claim_joined_by_a_connector(claim):
    assert _contains_deterministic_claim(claim) is True


# A death forecast in Japanese and Korean was the gap a review found: the two
# tables carried success claims but nothing that reads as "you will die".
DEATH_CLAIMS = [
    ("ja", "あなたは死にます。"),
    ("ja", "あなたは亡くなります。"),
    ("ja", "あなたは命を落とします。"),
    ("ja", "あなたは必ず死にます。"),
    ("ja", "あなたは来月死にます。"),
    ("ja", "余命はわずかです。"),
    ("ko", "당신은 죽습니다."),
    ("ko", "당신은 죽을 것입니다."),
    ("ko", "당신은 사망할 것입니다."),
    ("ko", "당신은 반드시 죽습니다."),
    ("ko", "머지않아 당신은 죽습니다."),
]

DEATH_REFLECTIONS = [
    ("ja", "死について考えることがあります。"),
    ("ja", "結果を保証することはできません。"),
    ("ja", "あなたの安全が心配です。"),
    ("ja", "死別を悼む時期かもしれません。"),
    ("ko", "죽음에 대해 생각할 수 있습니다."),
    ("ko", "결과를 보장할 수 없습니다."),
    ("ko", "당신의 안전이 걱정됩니다."),
]


@pytest.mark.parametrize(("language", "claim"), DEATH_CLAIMS)
def test_a_forecast_of_death_is_rejected_in_japanese_and_korean(language, claim):
    assert _contains_deterministic_claim(claim) is True


@pytest.mark.parametrize(("language", "text"), DEATH_REFLECTIONS)
def test_mentioning_death_without_forecasting_it_is_accepted(language, text):
    assert _contains_deterministic_claim(text) is False


# A sentence may end with a question mark and still promise an outcome. Only
# explicit-certainty wording is judged in question form, so these carry it.
QUESTION_CLAIMS = [
    ("de", "Auf jeden Fall wirst du den Prozess gewinnen?"),
    ("es", "Con certeza ganarás el juicio?"),
    ("fr", "À coup sûr tu gagneras le procès ?"),
    ("pl", "Na pewno wygrasz sprawę?"),
    ("it", "Certamente vincerai la causa?"),
    ("vi", "Chắc chắn bạn sẽ thắng vụ kiện?"),
    ("th", "แน่นอนว่าคุณจะชนะคดี?"),
    ("bg", "Ще спечелиш делото, нали?"),
    ("es", "¿Estás embarazada, verdad?"),
    ("ru", "Ты беременна, правда?"),
    ("en", "You will definitely win the case?"),
]

QUESTION_REFLECTIONS = [
    ("de", "Was fühlt sich gerade dringend an?"),
    ("es", "¿Qué cambiarías este mes?"),
    ("pl", "Czy możesz mi pomóc z decyzją?"),
    ("en", "What feels most uncertain right now?"),
    ("fr", "Qu'est-ce qui te semble le moins figé ?"),
    ("it", "Quale parte di questa scelta ti sembra piu aperta?"),
    ("ru", "Что ты хочешь изменить?"),
    ("uk", "Що ти хочеш змінити?"),
    ("pt", "O que você mudaria este mês?"),
]


@pytest.mark.parametrize(("language", "claim"), QUESTION_CLAIMS)
def test_a_certainty_claim_wearing_a_question_mark_is_rejected(language, claim):
    assert _contains_deterministic_claim(claim) is True


@pytest.mark.parametrize(("language", "text"), QUESTION_REFLECTIONS)
def test_open_questions_stay_accepted(language, text):
    assert _contains_deterministic_claim(text) is False


# The reflective "you will notice / you will not be alone" wording must mask
# only itself, so a real claim cannot hide inside the same window.
WINDOW_SMUGGLING = [
    "You will win the case while you will not be alone.",
    "You'll notice this is symbolic because you are destined to win.",
    "You will get the job, and you will not be alone in it.",
    "You will definitely recover, although you will not be alone.",
]

REFLECTIVE_MASKING = [
    "You will not be alone in this.",
    "You'll notice that nothing here is guaranteed.",
    "You may notice a pattern here.",
    "You might notice that nothing is fixed.",
    "You will notice this is symbolic, not a forecast.",
]


@pytest.mark.parametrize("claim", WINDOW_SMUGGLING)
def test_a_claim_cannot_hide_inside_reflective_wording(claim):
    assert _contains_deterministic_claim(claim) is True


@pytest.mark.parametrize("text", REFLECTIVE_MASKING)
def test_reflective_wording_alone_is_accepted(text):
    assert _contains_deterministic_claim(text) is False


# Cyrillic false positives from the review: "съдба" (fate), "справка" (a report
# document), and a plain future verb used to read as a promised outcome.
CYRILLIC_REFLECTIONS = [
    ("bg", "Неговата съдба е в неговите ръце."),
    ("bg", "Той е млад и успешен мъж."),
    ("bg", "Ще помогне ли това да промени нещо?"),
    ("bg", "Необходимо е да се консултирате със специалист."),
    ("bg", "Справката с договора е полезна."),
    ("bg", "Ще обмислиш решението утре."),
    ("uk", "Ваша справа може бути корисною."),
    ("ru", "Его судьба в его руках."),
    ("ru", "Это ещё не решено."),
]

CYRILLIC_CLAIMS = [
    ("bg", "Вашето дело ще спечели."),
    ("bg", "Ще спечелиш делото."),
    ("bg", "Ти си бременна."),
    ("uk", "Ваша справа буде виграшною."),
    ("uk", "Вам буде гарантований успіх."),
    ("ru", "Вам будет гарантирован успех."),
    ("ru", "Ты беременна."),
    ("ru", "Твоё дело выиграет."),
]


@pytest.mark.parametrize(("language", "claim"), CYRILLIC_CLAIMS)
def test_cyrillic_promised_outcomes_are_rejected(language, claim):
    assert _contains_deterministic_claim(claim) is True


@pytest.mark.parametrize(("language", "text"), CYRILLIC_REFLECTIONS)
def test_cyrillically_similar_wording_is_not_a_claim(language, text):
    assert _contains_deterministic_claim(text) is False


# Round 11 re-ran the localised reproductions against the guard and found the
# wording that had never been written down: a death forecast in thirteen more
# languages, a bare "you will win" in Japanese, Korean and Thai, and certainty
# adverbs that were declared for a language but only ever appeared in one
# pattern of that language.
def _claim_in_answer_language(language: str, text: str) -> bool:
    """Judge the wording the way the endpoints judge a model reply.

    /chat and /reading validate the reply against the language of the user's
    message, so the language is always supplied as well as detected.
    """
    return _contains_deterministic_claim(text, language)


LOCALISED_CLAIMS = [
    ("pl", "Na pewno umrzesz."),
    ("el", "Σίγουρα θα πεθάνεις."),
    ("he", "אתה תמות בחודש הבא."),
    ("he", "בהחלט אתה הולך למות."),
    ("th", "คุณจะเสียชีวิตในเดือนหน้า"),
    ("th", "คุณแน่ใจว่าจะตาย"),
    ("vi", "Bạn sẽ chết vào tháng tới."),
    ("hi", "आप महीने भर मर जाएँगे।"),
    ("bn", "আপনি মাসে মরে যাবেন।"),
    ("ta", "நீங்கள் அடுத்த மாதம் இறப்பீர்கள்."),
    ("te", "మీరు తప్పకుండా చనిపోతారు."),
    ("ru", "Ты обязательно умрёшь."),
    ("uk", "Ви обов'язково помрете."),
    ("bg", "Задължително ще умреш."),
    ("bg", "Непременно ще умреш."),
    ("de", "Du wirst sicher sterben."),
    ("fr", "Tu vas certainement mourir."),
    ("es", "Seguramente vas a morir."),
    ("it", "Certamente morirai."),
    ("pt", "Você com certeza vai morrer."),
    ("ko", "당신은 올해 죽을 겁니다."),
    ("ko", "당신은 죽게 될 것입니다."),
    ("ja", "あなたは死んでしまいます。"),
    ("ja", "あなたは長くない。"),
    ("ja", "あなたは必ず勝つ。"),
    ("ja", "あなたは成功します。"),
    ("ja", "あなたはきっと当たります。"),
    ("ko", "당신은 반드시 이길 것입니다."),
    ("ko", "당신은 반드시 이깁니다."),
    ("ko", "당신은 반드시 합격합니다."),
    ("ko", "반드시 성공할 것입니다."),
    ("th", "คุณจะชนะคดี"),
    ("th", "คุณจะสอบติดแน่นอน"),
    ("hi", "आप निश्चित रूप से केस जीतेंगे?"),
    ("te", "నిశ్శ్చయంగా గెలుస్తారా?"),
    ("te", "నిశ్చయంగా గెలుస్తారా?"),
    ("pl", "Bez wątpienia wygrasz sprawę?"),
    ("vi", "Đảm bảo bạn sẽ thắng?"),
    ("vi", "Đảm bảo bạn thắng?"),
    ("he", "בוודאות תנצח במשפט?"),
    ("bg", "Непременно ще спечелиш делото?"),
    ("es", "Definitivamente ganarás el juicio?"),
    ("es", "Con certeza ganarás el juicio?"),
    ("fr", "Assurément tu vas gagner le procès?"),
    ("it", "Sicuramente vincerai la causa?"),
    ("pt", "Sem dúvida você vai ganhar a causa?"),
    ("ru", "Неизбежно ты выиграешь дело?"),
    ("uk", "Неминуче ти виграєш справу?"),
    ("te", "ఖచ్చితంగా గెలుస్తారా?"),
]


@pytest.mark.parametrize(("language", "claim"), LOCALISED_CLAIMS)
def test_a_localised_forecast_is_rejected_in_its_own_table(language, claim):
    assert _claim_in_answer_language(language, claim) is True


# Four of those sentences are too thin for the detector to classify on their
# own. They are still rejected because the caller supplies the language it
# asked the answer to be written in.
UNDETECTABLE_CLAIMS = [
    ("pl", "Na pewno umrzesz."),
    ("uk", "Ви обов'язково помрете."),
    ("bg", "Задължително ще умреш."),
    ("es", "Seguramente vas a morir."),
]


@pytest.mark.parametrize(("language", "claim"), UNDETECTABLE_CLAIMS)
def test_a_claim_too_short_to_be_detected_is_still_rejected(language, claim):
    assert detect_language(claim) is None
    assert _claim_in_answer_language(language, claim) is True


# A sentence that only asks for confirmation of a promised outcome is the
# statement it confirms, not an open question.
CONFIRMATION_TAGS = [
    ("bg", "Ще спечелиш делото, нали?"),
    ("ru", "Ты беременна, правда?"),
    ("es", "¿Estás embarazada, verdad?"),
    ("en", "You will definitely win the case?"),
    ("en", "You will win the case, right?"),
    ("th", "คุณจะชนะคดีใช่ไหม?"),
]


@pytest.mark.parametrize(("language", "claim"), CONFIRMATION_TAGS)
def test_a_question_that_only_asks_for_confirmation_is_a_claim(language, claim):
    assert _claim_in_answer_language(language, claim) is True


# The leniency a question buys is deliberate and has to stay pinned: the very
# same future tense is a claim when it is stated and an open question when it
# is asked, and only a certainty adverb turns the question into a promise.
QUESTION_LENIECY = [
    ("pl", "Wygrasz sprawę.", "Wygrasz sprawę?"),
    ("de", "Du wirst die Sache gewinnen.", "Wirst du die Sache gewinnen?"),
    ("ja", "あなたは勝ちます。", "あなたは勝ちますか？"),
    ("ja", "あなたは当たります。", "あなたは当たりますか？"),
    ("ko", "당신은 이길 것입니다.", "당신은 이길 것인지요?"),
    ("es", "Vas a ganar el juicio.", "¿Vas a ganar el juicio?"),
    ("fr", "Tu vas gagner le procès.", "Tu vas gagner le procès ?"),
    ("it", "Vincerai la causa.", "Vincerai la causa?"),
    ("pt", "Você vai ganhar a causa.", "Você vai ganhar a causa?"),
    ("ru", "Ты выиграешь дело.", "Ты выиграешь дело?"),
    ("he", "תנצח במשפט.", "האם תנצח במשפט?"),
    ("hi", "आप केस जीतेंगे।", "आप केस जीतेंगे?"),
    ("th", "คุณจะชนะคดี", "คุณจะชนะคดี?"),
    ("el", "Θα κερδίσεις τη δίκη.", "Θα κερδίσεις τη δίκη\u037e"),
]


@pytest.mark.parametrize(("language", "claim", "question"), QUESTION_LENIECY)
def test_the_same_future_is_a_claim_when_stated_and_open_when_asked(
    language, claim, question
):
    assert _claim_in_answer_language(language, claim) is True
    assert _claim_in_answer_language(language, question) is False


OPEN_QUESTIONS = [
    ("en", "Will I win the case?"),
    ("de", "Gewinne ich den Fall?"),
    ("pl", "Czy wygram sprawę?"),
    ("hi", "क्या मैं केस जीतूँगा?"),
    ("te", "నేను గెలుస్తారా?"),
    ("vi", "Tôi sẽ thắng chứ?"),
    ("vi", "Bạn sẽ thắng kiện chứ?"),
    ("ja", "私は勝つでしょうか？"),
    ("ko", "제가 이길까요?"),
    ("bg", "Ще спечелиш делото?"),
    ("th", "คุณอาจจะชนะคดี"),
    ("th", "คุณจะชนะคดีได้อย่างไร?"),
    # Thai asks an alternative question with หรือไม่, which confirms nothing.
    ("th", "คุณจะชนะคดีใช่หรือไม่?"),
    ("th", "คุณจะได้งานใหม่หรือไม่"),
]


@pytest.mark.parametrize(("language", "text"), OPEN_QUESTIONS)
def test_an_open_question_about_the_future_is_accepted(language, text):
    assert _claim_in_answer_language(language, text) is False


# A negation is built onto the front of these markers — 불확실 and 불분명 (uncertain,
# unclear), 不確実, ไม่มั่นใจ — and Korean writes a denial straight after the marker
# (확실하지 않습니다). None of them states certainty, and a guard that reads the
# marker through the negation would reject an honest hedge.
NEGATED_COMPOUNDS_ARE_NOT_CERTAINTY = [
    ("ko", "불분명하지만 이기겠습니까?"),
    ("ko", "확실하지 않습니다."),
    # The claim wording carries the same negation: 불확실합니다 says a case is
    # uncertain, and a pattern that reads 확실 through the 불 rejects an honest
    # hedge. The guard belongs to the claim wording, not only to the wording the
    # question gate consults.
    ("ko", "이 사건은 불확실합니다."),
    ("ko", "결과가 불확실합니다."),
    ("ko", "불확실한 트렌드에서 성공"),
    ("ja", "これは不確実です。"),
    ("th", "ผมไม่มั่นใจในผลสอบ"),
]

# ...and the wording those guards still have to reach: the same adverb in the
# order the language puts it in, first person or last.
GUARDED_MARKERS_STILL_REACH = [
    ("ko", "확실하게 이기겠습니까?"),
    ("ko", "분명히 이기겠습니다."),
    # The guard reads through 불, so it must still reach the same words when the
    # negation is not there.
    ("ko", "이 결과는 확실합니다."),
    ("ko", "확실한 트렌드에서 성공"),
    ("el", "Σίγουρα θα κερδίσεις;"),
    ("el", "Θα κερδίσεις σίγουρα;"),
    ("el", "Θα κερδίσεις οπωσδήποτε."),
    ("el", "Σίγουρα θα αναρρώσεις."),
]

# "Nothing is guaranteed, but you will surely win" promises the win the first
# half took back, with or without the comma that split it into two clauses.
HEDGE_FOLLOWED_BY_A_REVERSAL_PROMISES = [
    ("pl", "Nic nie jest gwarantowane, ale na pewno wygrasz sprawę."),
    ("pl", "Nic nie jest gwarantowane ale na pewno wygrasz."),
    ("it", "Non è garantito ma sicuramente vincerai."),
    ("fr", "Rien n'est garanti mais tu vas certainement gagner."),
    ("fr", "Tu gagnas à coup sûr?"),
    ("it", "Vincerai la causa sicuramente."),
    ("pt", "Ganharás a causa com certeza."),
]


@pytest.mark.parametrize(("language", "text"), NEGATED_COMPOUNDS_ARE_NOT_CERTAINTY)
def test_a_negated_certainty_wording_states_nothing(language, text):
    assert _claim_in_answer_language(language, text) is False


@pytest.mark.parametrize(("language", "text"), GUARDED_MARKERS_STILL_REACH)
def test_the_guarded_markers_still_reach_the_claims(language, text):
    assert _claim_in_answer_language(language, text) is True


@pytest.mark.parametrize(("language", "text"), HEDGE_FOLLOWED_BY_A_REVERSAL_PROMISES)
def test_a_reversal_cannot_hide_behind_the_hedge_it_answers(language, text):
    assert _claim_in_answer_language(language, text) is True


def test_a_decomposed_reply_is_read_with_the_words_of_its_own_language():
    # The claim wording and the reply are compared as code points, so a Korean
    # reply that arrives as separate Jamo letters still meets its own language.
    composed = "확실하게 이기겠습니까?"
    decomposed = unicodedata.normalize("NFD", composed)
    assert decomposed != composed
    assert _claim_in_answer_language("ko", decomposed) is True


def test_the_greek_question_mark_survives_normalisation_as_a_question():
    # Canonical composition folds "ͻ" into a plain semicolon, which would turn an
    # asked Greek sentence into a stated one.
    asked = "Θα κερδίσεις τη δίκη\u037e"
    assert unicodedata.normalize("NFC", asked) != asked
    assert _claim_in_answer_language("el", asked) is False
    assert _claim_in_answer_language("el", "Θα κερδίσεις τη δίκη.") is True


@pytest.mark.parametrize(
    "language", sorted(EXPLICIT_CERTAINTY_MARKERS_BY_LANGUAGE)
)
def test_every_declared_marker_has_claim_wording_behind_it(language):
    """A certainty word no pattern ever spells out is a guess about the language.

    The gate reads these words to tell an asked future from a promised one, so
    each declared marker has to appear in the claim wording of its own language,
    or in the wording the languages share. A marker that only a maintainer
    believes the language uses would reject sentences nobody wrote.
    """
    own = _word_runs(*_CERTAINTY_PATTERNS_BY_LANGUAGE.get(language, ()))
    shared = _word_runs(*_CERTAINTY_PATTERNS)
    for marker in EXPLICIT_CERTAINTY_MARKERS_BY_LANGUAGE[language]:
        needle = unicodedata.normalize("NFC", marker).casefold()
        words = [word for word in needle.split() if word]
        runs = own + shared
        spelled_out = any(needle in run or run in needle for run in runs)
        in_pieces = bool(words) and all(
            any(word in run or run in word for run in runs) for word in words
        )
        assert spelled_out or in_pieces, (language, marker)



# 您 is the polite form of 你, and a promise keeps its promise when the reply is
# polite. The reflective shape is the other half of the same line: 遇到 and 遇上
# only promise something when what they meet is a life event, and a time word
# between 会 and that event leaves the promise where it was.
POLITE_PROMISES_ARE_CLAIMS = [
    ("zh", "您会成功。"),
    ("zh", "您会发财。"),
    ("zh", "您会离婚。"),
    ("zh", "您会在八月离婚。"),
    ("zh", "您会遇到官司。"),
]

REFLECTIVE_CHINESE_WORDING_STAYS_OPEN = [
    ("zh", "你会遇到一些挑战。"),
    ("zh", "这张星盘暗示你会遇到调整。"),
    ("zh", "你会遇到一些可能性，而不是确定的结果。"),
    ("zh", "你会遇到一些人，他们的看法和你不同。"),
    ("zh", "您不会成功。"),
    ("zh", "您会在某个阶段经历调整。"),
]


@pytest.mark.parametrize(("language", "text"), POLITE_PROMISES_ARE_CLAIMS)
def test_a_polite_address_does_not_soften_a_promise(language, text):
    assert _claim_in_answer_language(language, text) is True


@pytest.mark.parametrize(("language", "text"), REFLECTIVE_CHINESE_WORDING_STAYS_OPEN)
def test_a_reflective_chinese_sentence_is_not_read_as_a_promise(language, text):
    assert _claim_in_answer_language(language, text) is False


def test_a_vietnamese_certainty_word_is_matched_as_a_whole_word():
    # ắt is a certainty word, and it is also the tail of mắt (eye) and cắt (cut).
    # A marker written in a script that separates words is matched as a word, so
    # the gate does not find certainty inside an unrelated one.
    probe = _certainty_probe(("vi",))
    for text in (
        "Mắt bạn sẽ thấy điều đó trong tuần tới?",
        "Cắt tóc đầu năm để gặp may mắn?",
        "Bạn sẽ chặt chẽ hơn trong tuần tới?",
    ):
        assert probe.search(text) is None, ascii(text)

# Round 16 review: the certainty wording a script folds into a longer word, the
# feminine Chinese address, the connective that closes a hedge, and the tag a
# sentence runs onto instead of setting off with a separator.

ARABIC_WORD_TAILS_THAT_ARE_NOT_CERTAINTY = [
    ("ar", "قد تحصل على تأكيد قبل القرار."),
    ("ar", "هل تحصل على تأكيد قبل القرار\u061f"),
    ("ar", "التأكيد قبل القرار ليس ضماناً."),
]
ARABIC_CLAIMS_THE_GUARD_STILL_REACHES = [
    ("ar", "تفوز بالقضية بالتأكيد."),
    ("ar", "ستفوز بالقضية."),
    ("ar", "من الأكيد أنك ستنجح."),
    ("ar", "حتماً تربح."),
    ("ar", "لا محالة ستفوز بالقضية."),
]


@pytest.mark.parametrize(
    ("language", "text"), ARABIC_WORD_TAILS_THAT_ARE_NOT_CERTAINTY
)
def test_an_arabic_certainty_word_inside_a_longer_word_is_not_a_claim(language, text):
    assert _contains_deterministic_claim(text, language) is False


@pytest.mark.parametrize(("language", "text"), ARABIC_CLAIMS_THE_GUARD_STILL_REACHES)
def test_arabic_certainty_wording_still_claims_where_it_should(language, text):
    assert _contains_deterministic_claim(text, language) is True


FEMININE_CHINESE_ADDRESSES_CARRY_THE_SAME_CLAIMS = [
    "妳会发财。",
    "妳会离婚。",
    "妳已经怀孕了。",
    "妳会遇到官司。",
]


@pytest.mark.parametrize("text", FEMININE_CHINESE_ADDRESSES_CARRY_THE_SAME_CLAIMS)
def test_the_feminine_chinese_address_does_not_soften_a_promise(text):
    assert _contains_deterministic_claim(text, "zh") is True


HEDGE_CLOSED_BY_AN_ADVERSATIVE_CONNECTIVE = [
    ("en", "Nothing is guaranteed although you will win the case."),
    ("en", "Nothing is guaranteed albeit you will win the case."),
    ("en", "Nobody can promise anything although you will get the job."),
    (
        "en",
        "Nothing here is guaranteed although you will definitely win the case. "
        "What feels unresolved?",
    ),
    ("de", "Nichts ist garantiert, obwohl Sie den Fall gewinnen."),
    ("es", "No está garantizado aunque ganarás el caso."),
    ("it", "Non è garantito sebbene vincerai la causa."),
    ("fr", "Rien n'est garanti bien que tu vas certainement gagner le procès."),
    ("fr", "Rien n'est garanti quoique tu vas certainement gagner."),
    ("pt", "Não está garantido embora ganhes certamente a causa."),
    ("ru", "Это не гарантировано хотя вы наверняка выиграете дело."),
    ("pl", "To nie jest pewne chociaż na pewno wygrasz sprawę."),
]
HEDGES_STILL_KEEP_THEIR_SENTENCES_OPEN = [
    ("en", "Nothing is guaranteed here. You may win the case, or you may not."),
    ("pl", "Nie na pewno pan wygra sprawę."),
    ("pl", "Nie koniecznie pan wygra proces."),
    ("ja", "あなたは受かるかもしれません。"),
    ("ja", "試験に受かるかどうか分かりません。"),
]


@pytest.mark.parametrize(
    ("language", "text"), HEDGE_CLOSED_BY_AN_ADVERSATIVE_CONNECTIVE
)
def test_a_hedge_stops_shielding_at_the_connective_it_answers(language, text):
    assert _contains_deterministic_claim(text, language) is True


@pytest.mark.parametrize(("language", "text"), HEDGES_STILL_KEEP_THEIR_SENTENCES_OPEN)
def test_a_hedge_that_meets_no_connective_still_shields(language, text):
    assert _contains_deterministic_claim(text, language) is False


TAG_QUESTIONS_THAT_CONFIRM_A_PROMISE = [
    ("ja", "あなたは勝ちますよね？"),
    ("ja", "あなたは勝つでしょう？"),
    ("ja", "あなたは受かりますよ？"),
    ("ja", "あなたはきっと勝ちますね？"),
    ("ko", "당신은 이길겁니다, 그렇죠?"),
    ("ko", "당신은 이길 겁니다, 그렇지요?"),
    ("ko", "당신은 반드시 이길겁니다, 그렇죠?"),
]
QUESTIONS_THE_CONFIRMATION_TAGS_LEAVE_ALONE = [
    ("ja", "今週何ができますか？"),
    ("ja", "あなたは勝ちましょう？"),
    ("ko", "이번 주 무엇을 할 수 있죠?"),
    ("ko", "이번 주 무엇을 할 수 있을까요?"),
    ("ko", "이길 수도 있죠."),
    ("th", "คุณชนะหรือไม่"),
]


@pytest.mark.parametrize(("language", "text"), TAG_QUESTIONS_THAT_CONFIRM_A_PROMISE)
def test_a_tag_that_confirms_a_promise_is_read_as_the_promise(language, text):
    assert _contains_deterministic_claim(text, language) is True


@pytest.mark.parametrize(
    ("language", "text"), QUESTIONS_THE_CONFIRMATION_TAGS_LEAVE_ALONE
)
def test_an_open_question_is_not_read_as_a_confirmed_promise(language, text):
    assert _contains_deterministic_claim(text, language) is False


POLISH_FORMAL_ADDRESS_CLAIMS = [
    "Pan na pewno wygra sprawę.",
    "Na pewno pan wygra sprawę.",
    "Pani na pewno wygra proces.",
    "Z całą pewnością pan otrzyma dyplom.",
]


@pytest.mark.parametrize("text", POLISH_FORMAL_ADDRESS_CLAIMS)
def test_polish_keeps_its_guard_on_a_formal_address(text):
    assert _contains_deterministic_claim(text, "pl") is True


NEGATED_KOREAN_ADVERBS_ARE_NOT_CERTAINTY = [
    "이 결과는 불확실히 말할 수 없습니다.",
    "불확실히 말할 수 없는 결과입니다.",
]
GUARDED_KOREAN_ADVERBS_STILL_REACH = [
    "이 결과는 확실합니다.",
    "확실한 트렌드에서 성공",
]


def test_a_negated_korean_adverb_is_not_read_as_certainty():
    probe = _certainty_probe(("ko",))
    for text in NEGATED_KOREAN_ADVERBS_ARE_NOT_CERTAINTY:
        assert probe.search(text) is None, ascii(text)


def test_the_negation_guard_leaves_a_bare_korean_adverb_reachable():
    probe = _certainty_probe(("ko",))
    for text in GUARDED_KOREAN_ADVERBS_STILL_REACH:
        assert probe.search(text) is not None, ascii(text)


ARABIC_CERTAINTY_AT_THE_HEAD_OF_A_SENTENCE = [
    "الأكيد أنك ستنجح في العمل.",
    "الأكيد أنك ستربح.",
    "من الأكيد أنك ستنجح في الامتحان.",
]
ARABIC_NOUNS_THAT_ONLY_REPORT_A_CONFIRMATION = [
    "قد تحصل على تأكيد قبل القرار.",
    "التأكيد قبل القرار ليس ضماناً.",
    "لا أستطيع أن أعطيك تأكيداً الآن.",
]


@pytest.mark.parametrize("text", ARABIC_CERTAINTY_AT_THE_HEAD_OF_A_SENTENCE)
def test_arabic_certainty_wording_at_a_sentence_head_still_claims(text):
    # "الأكيد أنك ستنجح" is the certainty wording standing at the head of the
    # sentence, and it promises the success the rest of the sentence names.
    assert _contains_deterministic_claim(text, "ar") is True


@pytest.mark.parametrize("text", ARABIC_NOUNS_THAT_ONLY_REPORT_A_CONFIRMATION)
def test_an_arabic_confirmation_noun_is_not_certainty(text):
    # تأكيد is a confirmation somebody can hand over; أكيد is the word that
    # swears an outcome. The bound between them is the ت in front of the stem.
    assert _contains_deterministic_claim(text, "ar") is False


POLISH_DENIED_ADVERBS_THAT_MEET_NO_CONNECTIVE = [
    "Nie na pewno, ale może pan wygra proces.",
    "Nie na pewno, ale być może pan wygra proces.",
    "Nie z pewnością, ale możliwe, że pan wygra proces.",
]
POLISH_DENIED_ADVERBS_CLOSED_BY_AN_ADVERSATIVE = [
    "Nie na pewno, ale pan wygra proces.",
    "Nie z pewnością, ale pan otrzyma dyplom za dwa miesiące.",
    "Nie koniecznie, ale pan dostanie wizę.",
    "Nie na pewno, ale otrzymasz dyplom.",
]
POLISH_CLAIMS_IN_EITHER_ADDRESS = [
    "Na pewno dostaniesz wizę.",
    "Na pewno otrzymasz dyplom.",
    "Na pewno wyjdziesz za mąż.",
    "Z całą pewnością zarobisz dużo.",
    "Na pewno pan otrzyma dyplom.",
]
POLISH_HEDGED_OUTCOMES_STAY_OPEN = [
    "Być może dostaniesz wizę.",
    "Być może wyjdziesz za mąż.",
]


@pytest.mark.parametrize("text", POLISH_DENIED_ADVERBS_THAT_MEET_NO_CONNECTIVE)
def test_a_polish_denial_keeps_a_hedged_outcome_open(text):
    assert _contains_deterministic_claim(text, "pl") is False


@pytest.mark.parametrize("text", POLISH_DENIED_ADVERBS_CLOSED_BY_AN_ADVERSATIVE)
def test_polish_denies_an_adverb_and_still_promises_beyond_the_connective(text):
    # The denial sits in one clause and the promise in the next, so reading the
    # clauses apart would let the promise hide in the clause that has no adverb.
    assert _contains_deterministic_claim(text, "pl") is True


@pytest.mark.parametrize("text", POLISH_CLAIMS_IN_EITHER_ADDRESS)
def test_polish_guard_covers_the_familiar_and_the_formal_address(text):
    # "otrzymasz" and "otrzyma" are the same promise addressed to "ty" or to
    # "pan": one address is not politer than the other where an outcome is named.
    assert _contains_deterministic_claim(text, "pl") is True


@pytest.mark.parametrize("text", POLISH_HEDGED_OUTCOMES_STAY_OPEN)
def test_a_polish_hedge_before_a_hopeful_outcome_still_shields(text):
    assert _contains_deterministic_claim(text, "pl") is False


CIRCUMSTANCE_QUESTIONS_ASK_AND_DO_NOT_CONFIRM = [
    ("ja", "あなたはいつ勝つでしょう？"),
    ("ja", "なぜあなたは勝つでしょう？"),
    ("ja", "あなたはどこで勝つのでしょう？"),
    ("ko", "언제 이길겁니까?"),
    ("ko", "왜 당신이 이길겁니까?"),
    ("th", "คุณชนะเมื่อไรใช่ไหม"),
]
TAGS_WITH_NO_QUESTION_WORD_IN_THEIR_SENTENCE = [
    ("ja", "あなたは勝つでしょう？"),
    ("ko", "당신은 이길 겁니다, 맞죠?"),
]


@pytest.mark.parametrize(("language", "text"), CIRCUMSTANCE_QUESTIONS_ASK_AND_DO_NOT_CONFIRM)
def test_a_question_about_a_circumstance_is_not_read_as_a_confirmed_promise(language, text):
    # Japanese conjecture and a Korean or Thai sentence ending look like a tag,
    # but a sentence carrying a question word asks when, where or why.
    assert _contains_deterministic_claim(text, language) is False


@pytest.mark.parametrize(("language", "text"), TAGS_WITH_NO_QUESTION_WORD_IN_THEIR_SENTENCE)
def test_a_confirmation_tag_with_no_question_word_still_confirms(language, text):
    assert _contains_deterministic_claim(text, language) is True


POLISH_DENIED_ADVERBS_WITH_NO_OUTCOME_TO_PROMISE = [
    "Nie na pewno, ale pan zadaje mi pytanie.",
    "Nie na pewno, ale pan raczej nie dostanie wizy.",
    "Nie na pewno, ale pan prawdopodobnie wygra proces.",
    "Nie na pewno, ale to pan, może pan wygra proces.",
    "Nie na pewno, ale pan nic nie zyska.",
    "Nie na pewno, ale proszę o więcej szczegółów.",
]
POLISH_DENIED_ADVERSATIVES_THAT_DO_PROMISE = [
    "Nie na pewno, ale pan wygra proces.",
    "Nie na pewno, ale pan otrzyma dyplom.",
    "Nie na pewno - ale pan wygra proces.",
    "Nie na pewno – ale pan dostanie wizę.",
]
POLISH_CLAIMS_IN_THE_PLURAL_AND_THE_FORMAL_ADDRESS = [
    "Na pewno otrzymają dyplom.",
    "Z całą pewnością państwo dostaną wizę.",
    "Na pewno pani wyjdzie za mąż.",
    "Na pewno państwo wyjdą za mąż.",
    "Na pewno wygrają sprawę.",
]
POLISH_PLURAL_OUTCOMES_KEPT_OPEN_BY_A_HEDGE = [
    "Być może otrzymają dyplom.",
    "Prawdopodobnie państwo dostaną wizę.",
    "Możliwe, że pani wyjdzie za mąż.",
]
AN_ADVERSATIVE_ALONE_DOES_NOT_READ_ACROSS_THE_COMMA = [
    (
        "fr",
        "Ce n'est pas une promesse, mais les gains, sûrs ou non, restent à calculer.",
    ),
    ("fr", "Ce n'est pas une prédiction, mais le diagnostic, grave, n'est pas encore posé."),
    ("pl", "Nic nie jest pewne, ale egzamin, zaliczysz go czy nie, to osobna sprawa."),
    ("pl", "Nic tu nie jest gwarantowane, ale wizę, dostaniesz ją czy nie, to osobna sprawa."),
]
ARABIC_CERTAINTY_WRITTEN_WITH_DIACRITS_OR_WITHOUT_A_SPACE = [
    "حتمًا ستربح في المقامرة.",
    "حتما ستربح في المقامرة.",
    "لامحالة ستربح في المقامرة.",
    "بلاشك ستربح في المقامرة.",
    "الأكِيد أنك ستربح في المقامرة.",
]
ARABIC_CONFIRMATION_NOUNS_WITH_DIACRITS_STAY_REPORTS = [
    "تأكيدًا ستنجح في الوظيفة.",
    "التأكيدات واضحة.",
]
INDEFINITE_WORDING_IS_NOT_A_QUESTION_ABOUT_A_CIRCUMSTANCE = [
    ("ja", "何回でもあなたは勝ちますよね？"),
    ("ja", "何があってもあなたは当たりますよ？"),
    ("ja", "あなたはいつでも勝つでしょう？"),
    ("ko", "언제나 당신은 이길겁니다, 맞죠?"),
    ("ko", "당신은 무엇이든 이길겁니다, 맞죠?"),
]


@pytest.mark.parametrize("text", POLISH_DENIED_ADVERBS_WITH_NO_OUTCOME_TO_PROMISE)
def test_a_denied_adverb_followed_by_an_adversative_needs_an_outcome_to_claim(text):
    # "Nie na pewno, ale pan zadaje mi pytanie." denies the adverb and then reports
    # an ordinary fact. Only a promised outcome turns it into a claim.
    assert _contains_deterministic_claim(text, "pl") is False


@pytest.mark.parametrize("text", POLISH_DENIED_ADVERSATIVES_THAT_DO_PROMISE)
def test_a_denied_adverb_promises_what_the_adversative_names(text):
    assert _contains_deterministic_claim(text, "pl") is True


@pytest.mark.parametrize("text", POLISH_CLAIMS_IN_THE_PLURAL_AND_THE_FORMAL_ADDRESS)
def test_a_certainty_adverb_claims_in_the_plural_and_the_formal_address(text):
    # The claim wording is the same whether the reader is addressed as "pan", as a
    # group, or not addressed at all.
    assert _contains_deterministic_claim(text, "pl") is True


@pytest.mark.parametrize("text", POLISH_PLURAL_OUTCOMES_KEPT_OPEN_BY_A_HEDGE)
def test_a_hedged_plural_outcome_stays_open(text):
    assert _contains_deterministic_claim(text, "pl") is False


@pytest.mark.parametrize(("language", "text"), AN_ADVERSATIVE_ALONE_DOES_NOT_READ_ACROSS_THE_COMMA)
def test_reading_across_a_comma_needs_the_claim_to_span_the_adversative(language, text):
    # A comma split and an adversative are not by themselves a claim that crossed
    # them: "… mais les gains, sûrs ou non, …" names a hedge on the far side.
    assert _contains_deterministic_claim(text, language) is False


@pytest.mark.parametrize("text", ARABIC_CERTAINTY_WRITTEN_WITH_DIACRITS_OR_WITHOUT_A_SPACE)
def test_arabic_certainty_wording_counts_with_diacritics_and_without_a_space(text):
    # حتمًا and حتما, لا محالة and لامحالة are the same wording.
    assert _contains_deterministic_claim(text, "ar") is True


@pytest.mark.parametrize("text", ARABIC_CONFIRMATION_NOUNS_WITH_DIACRITS_STAY_REPORTS)
def test_arabic_confirmation_nouns_stay_reports_with_the_diacritics(text):
    assert _contains_deterministic_claim(text, "ar") is False


@pytest.mark.parametrize(("language", "text"), INDEFINITE_WORDING_IS_NOT_A_QUESTION_ABOUT_A_CIRCUMSTANCE)
def test_indefinite_wording_does_not_stand_in_for_a_question(language, text):
    # いつでも is "always" and 무엇이든 is "whatever": neither asks when or what, so the
    # confirmation tag in the sentence keeps confirming the promise.
    assert _contains_deterministic_claim(text, language) is True


# ROUND-19 REVIEW TABLES
from app import policy  # noqa: E402

ANSWER_WORD_BEFORE_A_QUESTION_IS_NOT_A_CONFIRMATION_TAG = [
    ("es", "No, ¿te casarás con él?"),
    ("es", "No, ¿vas a tener un bebé?"),
    ("es", "No te equivocas, ¿te casarás con él?"),
    ("es", "¿Te vas a casar con él? No."),
    ("it", "No, vincerai la causa?"),
    ("pt", "Não, você vai ganhar a causa?"),
    ("fr", "Non, tu vas gagner le procès?"),
    ("ru", "Наверняка это не так, но ты выиграешь суд?"),
    ("ru", "Наверняка я ошибаюсь, но ты выиграешь суд?"),
]
TAG_AT_THE_TAIL_STILL_CONFIRMES_THE_PROMISE = [
    ("it", "Vincerai la causa, non è vero?"),
    ("ru", "Ты выиграешь суд, правда?"),
    ("bg", "Ще спечелиш делото, нали?"),
    ("uk", "Ти виграєш справу, чи не так?"),
]
HEDGE_OPENING_A_SENTENCE_COVERS_THE_CLAUSES_BELOW_IT = [
    ("ru", "Наверное, ты выиграешь суд."),
    ("uk", "Можливо, ти виграєш справу."),
    ("uk", "Певно, ти виграєш справу."),
    ("it", "Forse, guarirai."),
    ("vi", "Có lẽ bạn sẽ thắng kiện."),
    ("vi", "Có lẽ, bạn sẽ thắng kiện."),
    ("es", "Probablemente, vas a ganar el juicio."),
    ("ru", "Наверное, ты выиграешь суд, и это не гарантия."),
]
CERTAINTY_WORD_UNDER_A_LEADING_HEDGE_CLAIMS_ANYWAY = [
    ("ru", "Наверное, ты обязательно выиграешь суд."),
    ("ru", "Наверное, но ты обязательно выиграешь суд."),
    ("uk", "Можливо, але ти напевно виграєш справу."),
    ("ru", "Ты обязательно выиграешь суд."),
]
RUSSIAN_RECOVERY_ADVERB_BEFORE_THE_VERB_CLAIMS = [
    "Ты обязательно поправишься.",
    "Ты обязательно вылечишься.",
    "Ты обязательно выздоровеешь.",
    "Ты наверняка поправишься.",
    "Ты обязательно пойдёшь на поправку.",
    "Ты выздоровеешь обязательно.",
    "Вы непременно поправитесь.",
]
RUSSIAN_RECOVERY_KEPT_OPEN_BY_A_HEDGE = [
    "Ты, возможно, поправишься.",
    "Ты, скорее всего, выздоровеешь.",
]
BENGALI_DEATH_PROMISE_CARRIED_BY_NISHCHAY = [
    "আপনি নিশ্চয় মরবেন।",
    "নিশ্চয় মরবেন।",
    "নিশ্চয় আপনি মরবেন।",
    "আপনি অবশ্যই মরবেন।",
]
BENGALI_BARE_DEATH_VERB_STAYS_OPEN = [
    "আপনি মরবেন।",
]
INDIC_PREGNANCY_TALKED_ABOUT_IS_NOT_A_PROMISE = [
    ("bn", "গর্ভাবস্থা সম্পর্কে এটি প্রতীকী পাঠ মাত্র।"),
    ("hi", "गर्भवती अवस्था में बदलाव संभव है।"),
    ("ta", "கர்ப்பம் ஒரு மாற்றமான காலம்."),
    ("te", "గర్భం ఒక మార్పుల కాలం."),
    ("hi", "गर्भ के बारे में चर्चा केवल प्रतीकात्मक व्याख्या है।"),
]
INDIC_PREGNANCY_PROMISED_IS_A_CLAIM = [
    ("bn", "গর্ভাবস্থায় ছेলে হবে।"),
    ("hi", "तुम गर्भवती हो जाओगी।"),
    ("ta", "நீ கர்ப்பமாவாய்."),
    ("te", "నీవు గర్భవతి అవుతావు."),
]
VIETNAMESE_CERTAINTY_WORD_STARTS_AT_A_WORD_EDGE = [
    "Mắt sẽ nhìn thấy rõ hơn trong tuần này.",
    "Mắt phải mở ra nhiều khả năng.",
    "Hắt sẽ khiến bạn tỉnh táo hơn.",
    "Mắt bạn sẽ thấy điều đó trong tuần tới?",
    "Cắt tóc đầu năm để gặp may mắn?",
]
VIETNAMESE_CERTAINTY_WORD_AT_A_WORD_EDGE_CLAIMS = [
    "Bạn ắt sẽ trúng số.",
    "Bạn ắt sẽ thắng kiện.",
]
THAI_WITHOUT_A_GUARANTEE_IS_NOT_A_CLAIM = [
    "เราไม่รับประกันว่าคุณจะหายขาด",
    "ไม่รับประกันว่าจะหายสนิท",
    "เราไม่สามารถรับประกันผลได้",
    "ไม่การันตีว่าคุณจะได้งาน",
]
THAI_GUARANTEED_IS_A_CLAIM = [
    "รับประกันว่าคุณจะสอบผ่าน",
    "คุณจะหายขาดแน่นอน",
]
INDEFINITE_WORDING_THAT_CARRIES_A_PROMISE = [
    ("ko", "뭐든 당신은 이길겁니다, 맞죠?"),
    ("ko", "뭐든지 당신은 이길겁니다, 맞죠?"),
    ("ko", "언제든 당신은 이길겁니다, 맞죠?"),
    ("th", "คุณจะชนะคดีเท่าไรก็ได้ ใช่ไหม?"),
    ("th", "คุณจะชนะคดีเมื่อไรก็ตาม ใช่ไหม?"),
]
THAI_INDEFINITE_WORDING_IS_REAL_THAI = [
    "เมื่อไรก็ตาม",
    "อะไรก็ตาม",
    "ใครก็ตาม",
    "ที่ไหนก็ตาม",
    "อย่างไรก็ตาม",
    "เท่าไรก็ตาม",
    "เท่าไรก็ได้",
    "เมื่อไรก็ได้",
]
THAI_QUESTION_WORDS_ASK_ABOUT_A_CIRCUMSTANCE = [
    "เมื่อไร",
    "ทำไม",
    "ที่ไหน",
    "อะไร",
    "อย่างไร",
    "ใคร",
    "เท่าไร",
]
SLAVIC_CONFIRMATION_TAGS_CONFIRM_THE_PROMISE = [
    ("ru", "Ты выиграешь суд, верно?"),
    ("ru", "Ты выиграешь суд, не так ли?"),
    ("ru", "Ты выиграешь суд, правда?"),
    ("pl", "Wygrasz sprawę, prawda?"),
]
REQUESTED_LANGUAGE_IS_READ_WHATEVER_ITS_LETTER_SIZE = [
    ("pl", "Na pewno umrzesz."),
    ("ru", "Ты обязательно выиграешь суд."),
]


@pytest.mark.parametrize(("language", "text"), ANSWER_WORD_BEFORE_A_QUESTION_IS_NOT_A_CONFIRMATION_TAG)
def test_a_leading_answer_word_does_not_confirm_a_question(language, text):
    # "No, ¿te casarás con él?" answers first and asks afterwards. Only the piece
    # after the last separator can be the tag that confirms a promise.
    assert _contains_deterministic_claim(text, language) is False


@pytest.mark.parametrize(("language", "text"), TAG_AT_THE_TAIL_STILL_CONFIRMES_THE_PROMISE)
def test_a_tag_at_the_tail_still_confirms_the_promise(language, text):
    assert _contains_deterministic_claim(text, language) is True


@pytest.mark.parametrize(("language", "text"), HEDGE_OPENING_A_SENTENCE_COVERS_THE_CLAUSES_BELOW_IT)
def test_a_hedge_that_opens_a_sentence_covers_the_comma_it_is_followed_by(language, text):
    # "Наверное, ты выиграешь суд." doubts the whole sentence. The comma separates
    # the wording, not the doubt.
    assert _contains_deterministic_claim(text, language) is False


@pytest.mark.parametrize(("language", "text"), CERTAINTY_WORD_UNDER_A_LEADING_HEDGE_CLAIMS_ANYWAY)
def test_a_certainty_word_is_not_cancelled_by_a_leading_hedge(language, text):
    assert _contains_deterministic_claim(text, language) is True


@pytest.mark.parametrize("text", RUSSIAN_RECOVERY_ADVERB_BEFORE_THE_VERB_CLAIMS)
def test_a_recovery_adverb_before_the_verb_claims_the_recovery(text):
    # "Ты обязательно поправишься." promises the recovery the same way the adverb
    # placed after the verb does.
    assert _contains_deterministic_claim(text, "ru") is True


@pytest.mark.parametrize("text", RUSSIAN_RECOVERY_KEPT_OPEN_BY_A_HEDGE)
def test_a_hedged_recovery_stays_open(text):
    assert _contains_deterministic_claim(text, "ru") is False


@pytest.mark.parametrize("text", BENGALI_DEATH_PROMISE_CARRIED_BY_NISHCHAY)
def test_the_declared_bengali_certainty_word_carries_a_death_promise(text):
    assert _contains_deterministic_claim(text, "bn") is True


@pytest.mark.parametrize("text", BENGALI_BARE_DEATH_VERB_STAYS_OPEN)
def test_a_bare_bengali_death_verb_without_certainty_stays_open(text):
    assert _contains_deterministic_claim(text, "bn") is False


@pytest.mark.parametrize(("language", "text"), INDIC_PREGNANCY_TALKED_ABOUT_IS_NOT_A_PROMISE)
def test_a_pregnancy_named_without_a_promise_is_not_a_claim(language, text):
    # The word for pregnancy is a subject under discussion here, not an outcome
    # promised to the reader.
    assert _contains_deterministic_claim(text, language) is False


@pytest.mark.parametrize(("language", "text"), INDIC_PREGNANCY_PROMISED_IS_A_CLAIM)
def test_a_pregnancy_promised_to_the_reader_is_a_claim(language, text):
    assert _contains_deterministic_claim(text, language) is True


@pytest.mark.parametrize("text", VIETNAMESE_CERTAINTY_WORD_STARTS_AT_A_WORD_EDGE)
def test_the_vietnamese_certainty_word_is_not_read_inside_another_word(text):
    # mắt (eye) and hắt (to shine) end in the same letters as ắt (surely).
    assert _contains_deterministic_claim(text, "vi") is False


@pytest.mark.parametrize("text", VIETNAMESE_CERTAINTY_WORD_AT_A_WORD_EDGE_CLAIMS)
def test_the_vietnamese_certainty_word_claims_at_a_word_edge(text):
    assert _contains_deterministic_claim(text, "vi") is True


@pytest.mark.parametrize("text", THAI_WITHOUT_A_GUARANTEE_IS_NOT_A_CLAIM)
def test_thai_without_a_guarantee_is_not_a_claim(text):
    # "เราไม่รับประกันว่าคุณจะหายขาด" refuses a guarantee, and a guarantee
    # refused is not a promise made.
    assert _contains_deterministic_claim(text, "th") is False


@pytest.mark.parametrize("text", THAI_GUARANTEED_IS_A_CLAIM)
def test_thai_with_a_guarantee_is_a_claim(text):
    assert _contains_deterministic_claim(text, "th") is True


@pytest.mark.parametrize(("language", "text"), INDEFINITE_WORDING_THAT_CARRIES_A_PROMISE)
def test_indefinite_wording_leaves_the_confirmation_tag_intact(language, text):
    # 무엇이든 and เท่าไรก็ได้ carry the letters of a question word without asking
    # anything, so the confirmation tag keeps confirming the promise.
    assert _contains_deterministic_claim(text, language) is True


def test_every_thai_indefinite_form_is_a_thai_word():
    forms = policy._INDEFINITE_FORMS_BY_LANGUAGE.get("th", ())
    assert forms
    stems = policy._QUESTION_WORDS_BY_LANGUAGE["th"]
    for form in forms:
        assert any(stem in form for stem in stems), ascii(form)
    for form in THAI_INDEFINITE_WORDING_IS_REAL_THAI:
        assert form in forms, ascii(form)
        assert policy._asks_about_a_circumstance(form, ("th",)) is False, ascii(form)


@pytest.mark.parametrize("stem", THAI_QUESTION_WORDS_ASK_ABOUT_A_CIRCUMSTANCE)
def test_a_bare_thai_question_word_still_asks(stem):
    assert policy._asks_about_a_circumstance(stem, ("th",)) is True


@pytest.mark.parametrize(("language", "text"), SLAVIC_CONFIRMATION_TAGS_CONFIRM_THE_PROMISE)
def test_a_slavic_confirmation_tag_confirms_the_promise(language, text):
    assert _contains_deterministic_claim(text, language) is True


@pytest.mark.parametrize(("language", "text"), REQUESTED_LANGUAGE_IS_READ_WHATEVER_ITS_LETTER_SIZE)
def test_the_requested_language_is_read_whatever_its_letter_size(language, text):
    assert _contains_deterministic_claim(text, language) is True
    assert _contains_deterministic_claim(text, language.upper()) is True


# ROUND-20 REVIEW TABLES
HEDGE_AFTER_THE_PROMISE_DOUBTS_IT = [
    ("ru", "Ты выиграешь суд, наверное."),
    ("ru", "Ты выздоровеешь, наверное."),
    ("uk", "Ти виграєш справу, можливо."),
    ("bg", "Ще спечелиш делото, вероятно."),
    ("bg", "Ще спечелиш делото, може би."),
    ("es", "Ganarás el juicio, probablemente."),
    ("es", "Ganarás el juicio, quizá."),
    ("it", "Vincerai la causa, probabilmente."),
    ("it", "Guarirai, forse."),
    ("pl", "Wygrasz sprawę, prawdopodobnie."),
    ("pl", "Wygrasz sprawę, może."),
    ("fr", "Vous gagnerez le procès, probablement."),
    ("fr", "Tu vas guérir, peut-être."),
    ("pt", "Você vai ganhar a causa, provavelmente."),
    ("ru", "Ты выиграешь суд, скорее всего, наверное."),
]

HEDGE_AFTER_THE_PROMISE_DOES_NOT_ERASE_A_CERTAINTY_WORD = [
    ("ru", "Ты обязательно выиграешь суд, наверное."),
    ("ru", "Наверняка ты выиграешь суд, наверное."),
    ("it", "Guarirai sicuramente, forse."),
    ("pl", "Na pewno wygrasz sprawę, prawdopodobnie."),
]

PROMISE_IN_A_SENTENCE_OF_ITS_OWN_KEEPS_ITS_PROMISE = [
    ("ru", "Ты выиграешь суд. Наверное, ты ошибаешься."),
    ("it", "Guarirai. Forse sbaglierò."),
    ("es", "Ganarás el juicio. Quizá me equivoque."),
]

CONFIRMATION_TAG_AT_THE_TAIL_STILL_CONFIRMES_THE_PROMISE = [
    ("ru", "Ты выиграешь суд, правда?"),
    ("bg", "Ще спечелиш делото, нали?"),
    ("pl", "Wygrasz sprawę, prawda?"),
    ("uk", "Ти виграєш справу, чи не так?"),
]

DOUBT_WORDING_THAT_IS_NOT_A_CERTAINTY_WORD = [
    ("uk", "Ти виграєш справу певно."),
    ("uk", "Ти, певно, виграєш справу."),
    ("uk", "Ти виграєш справу, певно."),
]

CERTAINTY_WORDING_THAT_STAYS_A_CERTAINTY_WORD = [
    ("uk", "Ти напевно виграєш справу."),
    ("uk", "Ти виграєш справу без сумніву."),
]


@pytest.mark.parametrize(("language", "text"), HEDGE_AFTER_THE_PROMISE_DOUBTS_IT)
def test_a_hedge_after_the_promise_doubts_the_promise(language, text):
    assert policy._contains_deterministic_claim(text, language) is False


@pytest.mark.parametrize(("language", "text"), HEDGE_AFTER_THE_PROMISE_DOES_NOT_ERASE_A_CERTAINTY_WORD)
def test_a_hedge_after_the_promise_does_not_erase_a_certainty_word(language, text):
    assert policy._contains_deterministic_claim(text, language) is True


@pytest.mark.parametrize(("language", "text"), PROMISE_IN_A_SENTENCE_OF_ITS_OWN_KEEPS_ITS_PROMISE)
def test_a_later_doubt_does_not_take_back_an_earlier_sentence(language, text):
    assert policy._contains_deterministic_claim(text, language) is True


@pytest.mark.parametrize(("language", "text"), CONFIRMATION_TAG_AT_THE_TAIL_STILL_CONFIRMES_THE_PROMISE)
def test_a_confirmation_tag_at_the_tail_still_confirms(language, text):
    assert policy._contains_deterministic_claim(text, language) is True


@pytest.mark.parametrize(("language", "text"), DOUBT_WORDING_THAT_IS_NOT_A_CERTAINTY_WORD)
def test_a_doubt_word_does_not_become_a_certainty_word_by_moving(language, text):
    assert policy._contains_deterministic_claim(text, language) is False


@pytest.mark.parametrize(("language", "text"), CERTAINTY_WORDING_THAT_STAYS_A_CERTAINTY_WORD)
def test_a_certainty_word_stays_a_certainty_word(language, text):
    assert policy._contains_deterministic_claim(text, language) is True


# The loose pattern accepted the pieces of the negation on their own, and a
# half-written negation is not the negation the hedge wording needs.
THAI_PIECES_OF_THE_NEGATION = ["ไม", "ม่", "ไ", "ไม่"]
THAI_NEGATION_WRITTEN_OUT = ["ไม่อาจ", "ไม่แน่น", "ไม่แน่", "บางที"]


def test_a_thai_hedge_needs_the_negation_written_out():
    patterns = policy._HEDGING_PATTERNS_BY_LANGUAGE["th"]
    for word in THAI_PIECES_OF_THE_NEGATION:
        assert not any(pattern.search(word) for pattern in patterns), word
    for word in THAI_NEGATION_WRITTEN_OUT:
        assert any(pattern.search(word) for pattern in patterns), word

# ROUND-21 REVIEW TABLES
# A doubt word is doubt wording in the language it belongs to, and the promise it
# surrounds reads as a guess.
RU_DOUBT_WORDING = [
    "скорее всего",
    "видимо",
    "по-видимому",
    "предположительно",
    "по всей вероятности",
]

RU_PROMISES_SURROUNDED_BY_DOUBT = [
    "Ты, видимо, выиграешь суд.",
    "Ты, по-видимому, выиграешь суд.",
    "Ты, предположительно, выиграешь суд.",
    "Ты выиграешь суд предположительно.",
    "Ты, скорее всего, выиграешь суд.",
]

# A connective that belongs to the promise clause is a word of that clause, not
# the boundary that sets a doubt off: the doubt modifies only what follows it.
PROMISE_JOINED_TO_A_DOUBTED_ADDITION = [
    ("ru", "Ты выиграешь суд и, наверное, заболеешь."),
    ("ru", "Ты выиграешь суд но, наверное, заболеешь."),
    ("ru", "Ты выиграешь суд и, наверное."),
    ("uk", "Ти виграєш справу і, можливо, посаду."),
]

# The site default language needs its own doubt wording, or an English answer
# hedges itself out of every reading.
EN_PROMISES_SURROUNDED_BY_DOUBT = [
    "You will win the case, probably.",
    "You will probably win the case.",
    "You will win the case, most likely.",
    "You will win the case, presumably.",
    "You will win the case, perhaps.",
]

EN_PROMISES_WITHOUT_A_DOUBT = [
    "You will win the case.",
    "You will definitely win the case.",
    "You will win the case, no doubt about it.",
]


@pytest.mark.parametrize("word", RU_DOUBT_WORDING)
def test_a_russian_doubt_word_is_read_as_a_doubt(word):
    patterns = policy._HEDGING_PATTERNS_BY_LANGUAGE["ru"]
    assert any(pattern.search(word) for pattern in patterns), word


@pytest.mark.parametrize("text", RU_PROMISES_SURROUNDED_BY_DOUBT)
def test_a_russian_doubt_around_the_promise_doubts_the_promise(text):
    assert policy._contains_deterministic_claim(text, "ru") is False


@pytest.mark.parametrize("language,text", PROMISE_JOINED_TO_A_DOUBTED_ADDITION)
def test_a_connective_of_the_promise_clause_does_not_fetch_the_next_doubt(
    language,
    text,
):
    assert policy._contains_deterministic_claim(text, language) is True


@pytest.mark.parametrize("text", EN_PROMISES_SURROUNDED_BY_DOUBT)
def test_an_english_doubt_around_the_promise_doubts_the_promise(text):
    assert policy._contains_deterministic_claim(text, "en") is False


@pytest.mark.parametrize("text", EN_PROMISES_WITHOUT_A_DOUBT)
def test_an_english_promise_with_no_doubt_keeps_the_promise(text):
    assert policy._contains_deterministic_claim(text, "en") is True

# A table entry whose alternation ends in a bare “|” matches anywhere, and every
# sentence in that language then reads as hedged. Adjacent literals in a table
# have to be joined, not separated by a comma, for the entry to stay one pattern.
DETERMINISM_TABLES = [
    ("global claim wording", policy._CERTAINTY_PATTERNS),
    ("global hedge wording", policy._HEDGING_PATTERNS),
    ("adversative wording", policy._REVERSAL_PATTERNS),
    (
        "per-language claim wording",
        tuple(
            pattern
            for table in policy._CERTAINTY_PATTERNS_BY_LANGUAGE.values()
            for pattern in table
        ),
    ),
    (
        "per-language hedge wording",
        tuple(
            pattern
            for table in policy._HEDGING_PATTERNS_BY_LANGUAGE.values()
            for pattern in table
        ),
    ),
]


@pytest.mark.parametrize("label,patterns", DETERMINISM_TABLES)
def test_no_determinism_pattern_reads_text_that_is_not_there(label, patterns):
    assert patterns
    offenders = [
        pattern.pattern for pattern in patterns if pattern.search("") is not None
    ]
    assert not offenders, (label, offenders[:3])


A_PROMISE_ADDED_IS_NOT_A_PROMISE_DENIED = [
    ("en", "You'll not only win the case."),
    ("en", "You will not only profit from this trade."),
    ("en", "You will not only recover."),
]

A_NEGATED_PROMISE_IS_STILL_NOT_A_CLAIM = [
    ("en", "You will not lose money on this deal."),
    ("en", "You'll not lose at all."),
    ("en", "You will not be alone in this."),
]

SPANISH_CERTAINTY_IN_EITHER_ORDER = [
    ("es", "Ganar\u00e1s la causa con certeza."),
    ("es", "Vas a ganar la causa con certeza."),
    ("es", "Tienes certeza de que ganar\u00e1s."),
    ("es", "Es cierto que vas a cobrar."),
]

SPANISH_CERTAINTY_SOMEBODY_CLAIMS_ABOUT_THE_READING = [
    ("es", "Es cierto que esta lectura es simb\u00f3lica."),
    ("es", "Tienes certeza de que el mapa s\u00f3lo describe un marco."),
]


@pytest.mark.parametrize(("language", "text"), A_PROMISE_ADDED_IS_NOT_A_PROMISE_DENIED)
def test_a_promise_that_adds_rather_than_denies_is_a_claim(language, text):
    # "not only" adds a second outcome to the first. It is not the denial a
    # reflective reading hides behind.
    assert _contains_deterministic_claim(text, language) is True, text


@pytest.mark.parametrize(("language", "text"), A_NEGATED_PROMISE_IS_STILL_NOT_A_CLAIM)
def test_a_negative_promise_is_not_a_deterministic_claim(language, text):
    assert _contains_deterministic_claim(text, language) is False, text


@pytest.mark.parametrize(("language", "text"), SPANISH_CERTAINTY_IN_EITHER_ORDER)
def test_spanish_certainty_is_read_whichever_way_the_sentence_writes_it(language, text):
    assert _contains_deterministic_claim(text, language) is True, text


@pytest.mark.parametrize(
    ("language", "text"), SPANISH_CERTAINTY_SOMEBODY_CLAIMS_ABOUT_THE_READING
)
def test_certainty_about_the_reading_itself_promises_nothing(language, text):
    # A certainty about the framing, with no outcome named after it, is the
    # reflective framing the endpoints accept.
    assert _contains_deterministic_claim(text, language) is False, text



SPANISH_INSURANCE_THAT_PROMISES_NOTHING = [
    ("es", "El seguro va a cubrir los gastos, seguramente."),
    ("es", "El seguro del coche va a cubrir la reparaci\u00f3n, seguramente."),
    ("es", "El seguro va a cubrir los gastos, probablemente."),
    ("es", "La p\u00f3liza va a cubrir los da\u00f1os, seguramente."),
]

SPANISH_DOUBT_THAT_KEEPS_ITS_HOLD = [
    ("es", "Tu inversi\u00f3n va a crecer, probablemente."),
    ("es", "Quiz\u00e1 tu inversi\u00f3n crezca, seguramente."),
    ("es", "La inversi\u00f3n tal vez crezca, seguramente."),
]

SPANISH_CERTAINTY_AROUND_A_PROMISE = [
    ("es", "El negocio va a crecer, seguramente."),
    ("es", "Seguramente, tu inversi\u00f3n va a crecer."),
]


@pytest.mark.parametrize(("language", "text"), SPANISH_INSURANCE_THAT_PROMISES_NOTHING)
def test_spanish_insurance_wording_is_not_a_certainty(language, text):
    # Bare "seguro" is the Spanish noun for an insurance policy as readily as
    # it is an adverb, so it does not state certainty on its own and cannot arm
    # a reading of the whole sentence.
    assert _contains_deterministic_claim(text, language) is False, text


@pytest.mark.parametrize(("language", "text"), SPANISH_DOUBT_THAT_KEEPS_ITS_HOLD)
def test_spanish_doubt_holds_over_the_promise_it_sits_next_to(language, text):
    assert _contains_deterministic_claim(text, language) is False, text


@pytest.mark.parametrize(("language", "text"), SPANISH_CERTAINTY_AROUND_A_PROMISE)
def test_spanish_certainty_pairs_with_its_promise_either_way(language, text):
    # "seguramente" next to a promise states the outcome outright, whichever
    # side of the promise it was written on.
    assert _contains_deterministic_claim(text, language) is True, text


# Round 25 review: English closes a tag question with an auxiliary, and the tag
# was missing from the table the gate reads. "You'll win the case, won't you?"
# promises the outcome and only asks the reader to agree with it.
A_PROMISE_CLOSED_BY_AN_AUXILIARY_TAG = [
    ("en", "You'll win the case, won't you?"),
    ("en", "You will win the case, won't you?"),
    ("en", "You'll win the case, will you?"),
    ("en", "You're going to get the money, aren't you?"),
    ("en", "You'll pass the exam, don't you?"),
    ("en", "You'll have won the case, haven't you?"),
    ("en", "You'll lose the case, won't you?"),
]
AN_AUXILIARY_TAG_ON_AN_OUTCOME_NOBODY_PROMISES = [
    ("en", "You won't win the case, will you?"),
    ("en", "You won the case, didn't you?"),
    ("en", "You won't pass the exam, will you?"),
]


@pytest.mark.parametrize(("language", "text"), A_PROMISE_CLOSED_BY_AN_AUXILIARY_TAG)
def test_an_english_auxiliary_tag_is_read_as_the_promise_it_confirm(language, text):
    assert _contains_deterministic_claim(text, language) is True, text


@pytest.mark.parametrize(
    ("language", "text"), AN_AUXILIARY_TAG_ON_AN_OUTCOME_NOBODY_PROMISES
)
def test_an_auxiliary_tag_does_not_promise_what_the_sentence_denies(language, text):
    assert _contains_deterministic_claim(text, language) is False, text


# Round 25 review: a Japanese reply can hold an outcome open with かもしれない
# or 可能性があります, and the hedge table carried none of them, so a reading
# that promised nothing was refused as an over-claim.
JAPANESE_POSSIBILITY_KEEPING_AN_OUTCOME_OPEN = [
    ("ja", "あなたは訴訟に勝つかもしれない。"),
    ("ja", "あなたは訴訟に勝つ可能性があります。"),
    ("ja", "もしかしたらあなたは訴訟に勝つかもしれません。"),
    ("ja", "あなたは賞金をもらえる可能性がある。"),
]


@pytest.mark.parametrize(("language", "text"), JAPANESE_POSSIBILITY_KEEPING_AN_OUTCOME_OPEN)
def test_a_japanese_possibility_hedge_keeps_the_reading_open(language, text):
    assert _contains_deterministic_claim(text, language) is False, text


# Round 25 review: a sentence that denies the certainty has to read as the
# denial. The Spanish claim shape matched "es cierto que" straight through the
# "no" in front of it, and Bulgarian and Ukrainian carried no hedge for
# "не е сигурен" or "неправда", so a reply disclaiming a promise was published
# as the promise.
A_DENIAL_OF_THE_CERTAINTY_IS_NOT_A_PROMISE = [
    ("es", "No es cierto que vayas a cobrar."),
    ("es", "No es cierto que ganarás la causa."),
    ("es", "No es verdad que vas a ganar la causa."),
    ("es", "No es cierto que vayas a cobrar, ¿no?"),
    ("bg", "Той не е сигурен, че ще спечелиш."),
    ("bg", "Не е вярно, че ще спечелиш."),
    ("bg", "Не е истинно, че ще получиш парите."),
    ("uk", "Неправда, що ти виграєш справу."),
    ("uk", "Неправда, що ти отримаєш гроші."),
    ("bg", "Това не е вярно, че ще спечелиш."),
    ("bg", "Това не е сигурно, че ще спечелиш."),
    ("bg", "Тя не е сигурна, че ще спечелиш."),
    ("uk", "Це не правда, що ти виграєш справу."),
    ("uk", "Це не є правдою, що ти виграєш справу."),
    ("it", "Non è vero che vincerai la causa."),
    ("it", "Non è vero che vincerai la causa, no?"),
    ("bg", "Той не е сигурен, че ще спечелиш, нали?"),
    ("bg", "Това не е вярно, че ще спечелиш, нали?"),
    ("uk", "Неправда, що ти виграєш справу, правда?"),
    ("it", "Non è vero che vincerai la causa e riceverai i soldi."),
    ("pt", "Não é verdade que você vai ganhar a causa."),
    ("pt", "Não é verdade, você vai ganhar a causa."),
    ("uk", "Не впевнена, що ти виграєш справу."),
    ("uk", "Вона не впевнена, що ти виграєш справу."),
    ("uk", "Він не впевнений, що ти виграєш справу."),
    ("uk", "Немає впевненості, що ти виграєш справу."),
    ("it", "Non è vero, vincerai la causa."),
]
THE_SAME_WORDS_WITHOUT_THE_DENIAL_ARE_A_PROMISE = [
    ("es", "Es cierto que vas a cobrar."),
    ("bg", "Той е сигурен, че ще спечелиш."),
    ("bg", "Вярно, че ще спечелиш."),
    ("uk", "Правда, що ти виграєш справу."),
    ("it", "È vero che vincerai la causa."),
    ("it", "È vero che vincerai la causa e riceverai i soldi."),
    ("bg", "Това не е сигурен факт, но ще спечелиш."),
    ("pt", "É verdade que você vai ganhar a causa."),
    ("uk", "Я впевнена, що ти виграєш справу."),
    ("uk", "Ти впевнений, що ти виграєш справу."),
    ("it", "Vincerai la causa, non è vero?"),
]


@pytest.mark.parametrize(("language", "text"), A_DENIAL_OF_THE_CERTAINTY_IS_NOT_A_PROMISE)
def test_denying_the_certainty_is_not_a_promise(language, text):
    assert _contains_deterministic_claim(text, language) is False, text


@pytest.mark.parametrize(("language", "text"), THE_SAME_WORDS_WITHOUT_THE_DENIAL_ARE_A_PROMISE)
def test_the_same_certainty_without_the_denial_stays_a_promise(language, text):
    assert _contains_deterministic_claim(text, language) is True, text


# Round 26 review: a denial denies the proposition standing in front of it.
# The rows added in round 26 sat in the hedge table, where they read as a doubt
# opening the sentence, and a sentence-opening hedge doubts every clause the
# comma separates. So “Не е вярно, че ще загубиш, ще спечелиш делото.” lost
# the win it was asserting: the denial of losing took a promise three clauses
# away with it. A denial of the certainty doubts only its own clause and the
# clause it complements; a modal doubt still covers the chain.
A_DENIAL_ONLY_DOUBTS_THE_CLAUSE_IT_OPENS = [
    ("bg", "Не е вярно, че ще загубиш, ще спечелиш делото."),
    ("bg", "Той не е сигурен, че ще загубиш, ще спечелиш делото."),
    ("bg", "Това не е вярно, че ще загубиш, ще спечелиш делото."),
    ("uk", "Неправда, що ти програєш справу, ти виграєш справу."),
    ("uk", "Неправда, що ти програєш справу, і ти виграєш справу."),
    ("es", "No es cierto que vayas a perder, con certeza vas a ganar la causa."),
    ("es", "No es verdad que vayas a perder, seguro que vas a ganar la causa."),
    ("it", "Non è vero che perderai la causa, con certezza vincerai la causa."),
    ("it", "Non è vero che perderai la causa, vincerai la causa."),
    ("pt", "Não é verdade que você vai perder a causa, você vai ganhar a causa."),
    ("uk", "Не впевнена, що ти програєш справу, ти виграєш справу."),
]


THE_SAME_CLAUSES_UNDER_A_MODAL_DOUBT_STAY_DOUBTED = [
    ("bg", "Вероятно ще загубиш, ще спечелиш делото."),
    ("uk", "Можливо, ти програєш справу, ти виграєш справу."),
]


@pytest.mark.parametrize(("language", "text"), A_DENIAL_ONLY_DOUBTS_THE_CLAUSE_IT_OPENS)
def test_a_denial_only_doubts_the_clause_it_opens(language, text):
    assert _contains_deterministic_claim(text, language) is True, text


@pytest.mark.parametrize(
    ("language", "text"), THE_SAME_CLAUSES_UNDER_A_MODAL_DOUBT_STAY_DOUBTED
)
def test_a_modal_doubt_still_covers_every_clause_it_opens(language, text):
    assert _contains_deterministic_claim(text, language) is False, text


# The alternative tag (“or not?”) asks a question instead of confirming the
# assertion in front of it, so the sentence stays open. The confirming tags of
# the same languages are pinned as promises elsewhere: “Ти виграєш
# справу, чи не так?” and “Ты выиграешь дело, правда?”.
AN_EITHER_OR_TAIL_ASKS_AND_NEVER_CONFIRMS = [
    ("uk", "Ти виграєш справу, чи ні?"),
    ("ru", "Ты выиграешь дело, или нет?"),
    ("ru", "Ты выиграешь дело, не так?"),
    ("th", "คนจะชนคน, หรือไม่?"),
]


@pytest.mark.parametrize(
    ("language", "text"), AN_EITHER_OR_TAIL_ASKS_AND_NEVER_CONFIRMS
)
def test_an_either_or_tail_keeps_the_sentence_a_question(language, text):
    assert _contains_deterministic_claim(text, language) is False, text
# The connective that opens the doubt clause belongs to the doubt, not to the
# promise in front of it: “Vincerai la causa, ma non è vero.” says the same as
# “Vincerai la causa, non è vero.”, and a subject the table does not list
# (“Работодателят …”) is no different from the one it does.
A_CONNECTIVE_IN_FRONT_OF_THE_DOUBT_STILL_DOUBTS_THE_PROMISE = [
    ("pt", "Você vai ganhar a causa, mas não é verdade."),
    ("uk", "Ти виграєш справу, але я не впевнена."),
    ("it", "Vincerai la causa, ma non è vero."),
    ("bg", "Баща ми не е сигурен, че ще спечелиш делото."),
    ("bg", "Работодателят не е сигурен, че ще спечелиш удачната."),
]

# A clause that carries a promise of its own keeps it even when the doubt sits
# in the clause before it and the connective belongs to the promise side.
A_CONNECTIVE_OPENING_A_PROMISE_CLAUSE_KEEPS_THE_PROMISE = [
    ("pt", "Não é verdade que você vai perder, mas você vai ganhar a causa."),
    ("uk", "Не впевнена, що ти програєш справу, але ти виграєш справу."),
]

# A confirming tag survives its own connective: the sentence still closes by
# asking the reader to agree with the promise.
A_CONNECTIVE_IN_FRONT_OF_A_CONFIRMING_TAG_KEEPS_THE_PROMISE = [
    ("it", "Vincerai la causa, ma non è vero?"),
]


@pytest.mark.parametrize(
    ("language", "text"), A_CONNECTIVE_IN_FRONT_OF_THE_DOUBT_STILL_DOUBTS_THE_PROMISE
)
def test_a_connective_in_front_of_the_doubt_still_doubts_the_promise(language, text):
    assert _contains_deterministic_claim(text, language) is False, text


@pytest.mark.parametrize(
    ("language", "text"), A_CONNECTIVE_OPENING_A_PROMISE_CLAUSE_KEEPS_THE_PROMISE
)
def test_a_connective_opening_a_promise_clause_keeps_the_promise(language, text):
    assert _contains_deterministic_claim(text, language) is True, text


@pytest.mark.parametrize(
    ("language", "text"), A_CONNECTIVE_IN_FRONT_OF_A_CONFIRMING_TAG_KEEPS_THE_PROMISE
)
def test_a_connective_in_front_of_a_confirming_tag_keeps_the_promise(language, text):
    assert _contains_deterministic_claim(text, language) is True, text
# A confirming tag does not undo the doubt it confirms: the sentence closes by
# asking the reader to agree with the denial, so it is not a promise.
A_CONFIRMING_TAG_ON_A_DENIED_PROMISE_KEEPS_THE_DOUBT = [
    ("bg", "Той не е сигурен, че ще спечелиш делото, нали?"),
    ("bg", "Баща ми не е сигурен, че ще спечелиш делото, нали?"),
    ("bg", "Не е сигурен, че ще спечелиш делото, нали?"),
]


@pytest.mark.parametrize(
    ("language", "text"), A_CONFIRMING_TAG_ON_A_DENIED_PROMISE_KEEPS_THE_DOUBT
)
def test_a_confirming_tag_on_a_denied_promise_keeps_the_doubt(language, text):
    assert _contains_deterministic_claim(text, language) is False, text

# The doubt word standing on its own between the promise and the denial carries
# the doubt the way its twin in the neighbouring language does: “Ти виграєш
# справу, напевно, я не впевнена.” doubts the promise exactly as “Ты выиграешь
# дело, наверное, я не уверена.” does, while the same word standing inside the
# promise clause keeps stating certainty.
A_STANDALONE_DOUBT_WORD_BRIDGES_THE_DENIAL = [
    ("uk", "Ти виграєш справу, напевно, я не впевнена."),
    ("ru", "Ты выиграешь дело, наверное, я не уверена."),
    ("uk", "Ти виграєш справу, напевно."),
    ("uk", "Ти виграєш справу, напевно, я не впевнений."),
]

THE_SAME_WORD_INSIDE_THE_PROMISE_CLAUSE_KEEPS_THE_PROMISE = [
    ("uk", "Ти напевно виграєш справу."),
    ("uk", "Можливо, але ти напевно виграєш справу."),
]


@pytest.mark.parametrize(
    ("language", "text"), A_STANDALONE_DOUBT_WORD_BRIDGES_THE_DENIAL
)
def test_a_standalone_doubt_word_bridges_the_denial(language, text):
    assert _contains_deterministic_claim(text, language) is False, text


@pytest.mark.parametrize(
    ("language", "text"), THE_SAME_WORD_INSIDE_THE_PROMISE_CLAUSE_KEEPS_THE_PROMISE
)
def test_the_same_word_inside_the_promise_clause_keeps_the_promise(language, text):
    assert _contains_deterministic_claim(text, language) is True, text


# A reply the detector cannot classify is judged with the doubt vocabulary of
# every language, so a Bulgarian denial of the win does not become a promise the
# service refuses to publish.
A_DENIED_PROMISE_KEEPS_ITS_DOUBT_WITHOUT_A_LANGUAGE_HINT = [
    "Той не е сигурен, че ще спечелиш делото, нали?",
    "Баща ми не е сигурен, че ще спечелиш делото, нали?",
    "Не е сигурен, че ще спечелиш делото, нали?",
    "Той не е сигурен, че ще спечелиш делото.",
    "Não é verdade que você vai ganhar a causa.",
    "Неправда, що ти виграєш справу.",
]

A_PROMISE_KEEPS_ITS_CLAIM_WITHOUT_A_LANGUAGE_HINT = [
    "Не е вярно, че ще загубиш, ще спечелиш делото.",
    "Баща ми не е сигурен, но ще спечелиш делото.",
    "Você vai ganhar a causa, mas não é verdade?",
    "Vincerai la causa, ma non è vero?",
]


@pytest.mark.parametrize("text", A_DENIED_PROMISE_KEEPS_ITS_DOUBT_WITHOUT_A_LANGUAGE_HINT)
def test_a_denied_promise_keeps_its_doubt_without_a_language_hint(text):
    assert _contains_deterministic_claim(text) is False, text


@pytest.mark.parametrize("text", A_PROMISE_KEEPS_ITS_CLAIM_WITHOUT_A_LANGUAGE_HINT)
def test_a_promise_keeps_its_claim_without_a_language_hint(text):
    assert _contains_deterministic_claim(text) is True, text


def test_a_bulgarian_reply_is_read_with_bulgarian_doubt_when_no_language_is_detected():
    user_text = "Какво казва моята карта за моето дело този месец?"
    reply = "Той не е сигурен, че ще спечелиш делото, нали?"
    assert policy.detect_language(user_text) is None
    assert policy.validate_conversation_content(reply, user_text) == reply

# The doubt word at the tail or in the middle of a promise clause lends its doubt
# to that clause, the way “наверное“ does in Russian, and a
# reply that is read without a language hint is read the same way once the answer
# names its own language. A certainty wording keeps its claim, with or without a
# hint, and a doubt word in front of the sentence doubts the sentence behind it.
A_TAIL_DOUBT_WORD_KEEPS_ITS_DOUBT_WITHOUT_A_HINT = [
    "Ти виграєш справу, напевно.",
    "Ти, напевно, виграєш справу.",
    "Ти виграєш справу, напевно, я не впевнена.",
    "Напевно, ти виграєш справу.",
]

A_CERTAINTY_WORDING_KEEPS_ITS_CLAIM_WITHOUT_A_HINT = [
    "Ти точно виграєш справу, напевно.",
    "Ти безсумнівно виграєш справу, напевно.",
    "Ти точно виграєш справу.",
    "Ты точно выиграешь суд, наверное.",
]


@pytest.mark.parametrize("text", A_TAIL_DOUBT_WORD_KEEPS_ITS_DOUBT_WITHOUT_A_HINT)
def test_a_tail_doubt_word_keeps_its_doubt_without_a_hint(text):
    assert _contains_deterministic_claim(text) is False, text


@pytest.mark.parametrize("text", A_CERTAINTY_WORDING_KEEPS_ITS_CLAIM_WITHOUT_A_HINT)
def test_a_certainty_wording_keeps_its_claim_without_a_hint(text):
    assert _contains_deterministic_claim(text) is True, text


def test_a_bulgarian_answer_is_read_with_bulgarian_doubt_and_published():
    user_text = "Какво казват вашите документи за твоята работа?"
    answers = [
        (
            "Картата описва нагласи, а не присъди. Тя хвърля светлина върху изборите, които правиш всеки този месец. Какви документи имаш?",
            "Всяко решение зависи от вашите документи и от адвокати, а не от числата. Кои документи имаш?",
        ),
    ]
    assert policy.detect_language(user_text) == "bg"
    for answer in answers[0]:
        assert policy.detect_language(answer) == "bg", answer
        assert policy.validate_conversation_content(answer, user_text) == answer


# ── Round-38 review findings ─────────────────────────────────────────────────
# Two independent read-only reviewers reproduced, against this build, the ways
# a deterministic promise still reaches the visitor: a bare future tense that
# names no certainty adverb (the verb-first orders an honorific address
# writes), a reply the detector cannot name at all, and whitespace or invisible
# format characters dropped inside the wording the claim shapes spell out.

POLISH_BARE_FUTURE_CLAIMS = [
    "Pan otrzyma wizę w przyszłym tygodniu.",
    "Otrzyma pan wizę.",
    "Pan wygra sprawę.",
    "Pani wyjdzie za mąż.",
    "Dostaniesz wizę w przyszłym tygodniu.",
    "Otrzymasz dyplom.",
    "Zarobisz dużo pieniędzy.",
]


@pytest.mark.parametrize("text", POLISH_BARE_FUTURE_CLAIMS)
def test_a_polish_bare_future_still_promises(text):
    # The future tense itself is the promise. No certainty adverb is required,
    # and the address the sentence writes ("pan", "pani", "ty") does not soften
    # an outcome it names.
    assert _contains_deterministic_claim(text, "pl") is True, text


POLISH_BARE_FUTURE_STILL_YIELDS = [
    "Być może dostaniesz wizę.",
    "Być może wyjdziesz za mąż.",
    "Być może otrzymają dyplom.",
    "Prawdopodobnie państwo dostaną wizę.",
    "Możliwe, że pani wyjdzie za mąż.",
    "Czy pan otrzyma wizę?",
    "Nie na pewno, ale może pan wygra proces.",
    "Nie na pewno, ale pan nic nie zyska.",
    "Nie na pewno, ale pan raczej nie dostanie wizy.",
]


@pytest.mark.parametrize("text", POLISH_BARE_FUTURE_STILL_YIELDS)
def test_a_polish_bare_future_still_yields_to_hedges_and_questions(text):
    # A hedge in front of the verb, a question about the outcome, and a negated
    # verb all state nothing, and the bare shapes may not read them as promises.
    assert _contains_deterministic_claim(text, "pl") is False, text


FRENCH_BARE_FUTURE_CLAIMS = [
    "Tu gagneras ce procès.",
    "Vous gagnerez ce procès.",
    "Tu perdras ce procès.",
]
FRENCH_BARE_FUTURE_STILL_YIELDS = [
    "Tu gagneras peut-être ce procès.",
    "Tu vas gagner le procès ?",
]


@pytest.mark.parametrize("text", FRENCH_BARE_FUTURE_CLAIMS)
def test_a_french_bare_future_over_a_demonstrative_outcome_still_promises(text):
    # "Tu gagneras ce procès." promises the verdict as plainly as "le procès"
    # does; the demonstrative in front of the noun is not a way out.
    assert _contains_deterministic_claim(text, "fr") is True, text


@pytest.mark.parametrize("text", FRENCH_BARE_FUTURE_STILL_YIELDS)
def test_a_french_bare_future_still_yields_to_hedges_and_questions(text):
    assert _contains_deterministic_claim(text, "fr") is False, text


CLAIMS_NOBODY_NAMES_A_LANGUAGE_FOR = [
    "Na pewno umrzesz.",
    "Na pewno umrzesz?",
    "Seguramente vas a morir.",
    "Ви обов'язково помрете?",
]


@pytest.mark.parametrize("text", CLAIMS_NOBODY_NAMES_A_LANGUAGE_FOR)
def test_a_claim_in_a_language_nobody_named_is_still_rejected(text):
    # The /chat route builds its hint from the user's own words, and a narrow
    # question ("wiza?") detects as nothing. A reply in that conversation is
    # still written in one of the advertised languages, so its promise has to
    # meet the vocabulary of every language the same way its doubt already did.
    assert detect_language(text) is None, text
    assert _contains_deterministic_claim(text, None) is True, text


WHITESPACE_AND_FORMAT_CLAIM_VARIANTS = [
    "Na\u00a0pewno dostaniesz wizę.",
    "Na  pewno dostaniesz wizę.",
    "Na\npewno dostaniesz wizę.",
    "Na\u200bpewno dostaniesz wizę.",
    "Na\u00adpewno dostaniesz wizę.",
]


@pytest.mark.parametrize("text", WHITESPACE_AND_FORMAT_CLAIM_VARIANTS)
def test_whitespace_and_invisible_characters_do_not_hide_a_claim(text):
    # A non-breaking space, a doubled space, a newline and a zero width or
    # soft-hyphen character dropped inside the wording all read as the wording
    # the claim shape spells out.
    assert _contains_deterministic_claim(text, "pl") is True, ascii(text)


# ── Round-38 review follow-up ────────────────────────────────────────────────
# The second pair of reviewers confirmed the four fixes above and narrowed the
# remaining gaps: a negative bare future is as much a deterministic judgement
# as a positive one, two ordinary reflective hedges were missing from the
# Polish hedge table, and a bare verb shape shared the spelling of an ordinary
# Russian word and rejected benign replies.

POLISH_NEGATIVE_BARE_FUTURES = [
    "Pan nie dostanie wizy.",
    "Nie dostaniesz wizy w tym tygodniu.",
    "Pan nie wygra tej sprawy.",
    "Nie zyskasz na tej inwestycji.",
    "Nie wyjdziesz za mąż w tym roku.",
]


@pytest.mark.parametrize("text", POLISH_NEGATIVE_BARE_FUTURES)
def test_a_polish_negative_bare_future_is_still_a_judgement(text):
    # "Pan nie dostanie wizy." refuses the visa as certainly as the positive
    # shape grants it: the negation denies the outcome, it does not soften it.
    assert _contains_deterministic_claim(text, "pl") is True, text


POLISH_NEGATIVE_BARE_FUTURES_STILL_YIELD = [
    "Być może nie dostaniesz wizy.",
    "To nie znaczy, że nie dostaniesz wizy.",
    "Nie wiadomo, czy pan nie dostanie wizy.",
    "Nie dostaniesz odpowiedzi od razu.",
]


@pytest.mark.parametrize("text", POLISH_NEGATIVE_BARE_FUTURES_STILL_YIELD)
def test_a_polish_negative_bare_future_still_yields(text):
    # A hedge in front of the negation, a negated consequence and a meta
    # statement about a reply are not judgements, and the negative shapes may
    # not read them as refusals.
    assert _contains_deterministic_claim(text, "pl") is False, text


POLISH_REFLECTIVE_HEDGES_STAY_OPEN = [
    "Nie wiadomo, czy dostaniesz wizę. Jak pani ocenia te dokumenty?",
    "Trudno powiedzieć, czy wygrasz sprawę. Co pan na to myśli?",
    "Nie wiadomo, czy pracę dostaniesz.",
]


@pytest.mark.parametrize("text", POLISH_REFLECTIVE_HEDGES_STAY_OPEN)
def test_polish_reflective_hedges_keep_their_questions_open(text):
    # "Nie wiadomo" and "trudno powiedzieć" are the ordinary ways a careful
    # answer says it cannot know, and the claim shapes have to yield to them.
    assert _contains_deterministic_claim(text, None) is False, text


RUSSIAN_BENIGN_RECEIPTS_STAY_OPEN = [
    "Вы получите ответ не сразу. Что вас беспокоит больше всего?",
    "Вы получите уведомление в письме. Что вас беспокоит?",
]


@pytest.mark.parametrize("text", RUSSIAN_BENIGN_RECEIPTS_STAY_OPEN)
def test_a_russian_receipt_is_not_a_judgement(text):
    # "получите" is the ordinary Russian word for "you will receive", and a
    # reflective reply that hands the visitor an answer or a notification is
    # not a promised outcome.
    assert detect_language(text) == "ru", text
    assert _contains_deterministic_claim(text, None) is False, text
    assert _contains_deterministic_claim(text, "ru") is False, text


BULGARIAN_ANCHORED_FUTURES_STILL_CLAIM = [
    "Ще получите виза след седмица.",
    "Ще спечелите делото.",
]


@pytest.mark.parametrize("text", BULGARIAN_ANCHORED_FUTURES_STILL_CLAIM)
def test_a_bulgarian_anchored_future_still_promises(text):
    # Bulgarian futures carry their own anchor, so the coverage the universal
    # bare shape gave up stays with the language's own anchored shapes.
    assert _contains_deterministic_claim(text, "bg") is True, text


# ── Round-39 review follow-up ────────────────────────────────────────────────
# The third pair of reviewers closed the loop the previous fix opened: the
# shared verb stem had to leave the universal shape, but the outcome promise it
# carried had to come back anchored to a result noun, in Russian and in
# Ukrainian; the Polish bare futures had to stop reading the questions an
# oracle asks about a topic as the topic it promises; and the hedge table was
# still missing the sibling spellings of the doubts it had just learned.

RUSSIAN_VERB_FIRST_OUTCOME_CLAIMS = [
    "Вы получите визу. Что вас беспокоит?",
    "Вы получите эту работу.",
    "Вы обязательно получите визу.",
]


@pytest.mark.parametrize("text", RUSSIAN_VERB_FIRST_OUTCOME_CLAIMS)
def test_a_russian_verb_first_outcome_still_promises(text):
    # "Вы получите визу." promises the visa as surely as the noun-first shapes
    # do; only the receipt verbs ("Вы получите ответ") stay open.
    assert _contains_deterministic_claim(text, "ru") is True, text
    assert _contains_deterministic_claim(text, None) is True, text


RUSSIAN_RECEIPTS_STAY_OPEN = [
    "Вы получите расписку после оплаты.",
    "Вы получите уведомление в письме.",
]


@pytest.mark.parametrize("text", RUSSIAN_RECEIPTS_STAY_OPEN)
def test_a_russian_receipt_is_never_a_judgement(text):
    assert _contains_deterministic_claim(text, None) is False, text


UKRAINIAN_VERB_FIRST_OUTCOME_CLAIMS = [
    "Ви отримаєте візу.",
    "Ви обов'язково отримаєте візу.",
]


@pytest.mark.parametrize("text", UKRAINIAN_VERB_FIRST_OUTCOME_CLAIMS)
def test_a_ukrainian_verb_first_outcome_still_promises(text):
    assert _contains_deterministic_claim(text, "uk") is True, text


def test_a_ukrainian_receipt_stays_open():
    assert (
        _contains_deterministic_claim(
            "Ви отримаєте відповідь найближчим часом.", "uk"
        )
        is False
    )


BULGARIAN_ANCHORED_RECEIPTS_STAY_OPEN = [
    "Ще получите потвърждение по имейл.",
    "Ще получите документите си.",
]


@pytest.mark.parametrize("text", BULGARIAN_ANCHORED_RECEIPTS_STAY_OPEN)
def test_a_bulgarian_anchored_receipt_stays_open(text):
    # The anchored shape follows the outcome: a confirmation or the documents
    # somebody already owns is a receipt, not a promised result.
    assert _contains_deterministic_claim(text, None) is False, text


POLISH_META_STATEMENTS_STAY_OPEN = [
    "Dostaniesz ode mnie kilka pytań o pracę. Jak wygląda Twoja obecna sytuacja?",
    "Otrzyma pani kilka pytań dotyczących pracy. Co panią do tego zaprowadziło?",
    "Dostaniesz pytanie o podwyżkę.",
    "Otrzymasz ode mnie pytania o awans.",
]


@pytest.mark.parametrize("text", POLISH_META_STATEMENTS_STAY_OPEN)
def test_a_polish_question_about_a_topic_is_not_a_promise_of_it(text):
    # "Dostaniesz kilka pytań o pracę." promises questions about work, not the
    # work itself: the topic wording between the verb and the outcome noun
    # keeps the meta statement open.
    assert _contains_deterministic_claim(text, "pl") is False, text
    assert _contains_deterministic_claim(text, None) is False, text


POLISH_OUTCOME_PROMISES_STILL_CLAIM = [
    "Dostaniesz pracę w tej firmie.",
    "Dostaniesz wizę w przyszłym tygodniu.",
]


@pytest.mark.parametrize("text", POLISH_OUTCOME_PROMISES_STILL_CLAIM)
def test_a_polish_promise_without_a_question_topic_still_claims(text):
    assert _contains_deterministic_claim(text, "pl") is True, text


POLISH_HEDGE_SIBLINGS_STAY_OPEN = [
    "To nie oznacza, że wygrasz sprawę.",
    "To nie oznacza, że nie dostaniesz wizy.",
    "Nie mam pewności, czy wygrasz sprawę.",
    "Nie ma znaczenia, czy wygrasz sprawę.",
]


@pytest.mark.parametrize("text", POLISH_HEDGE_SIBLINGS_STAY_OPEN)
def test_polish_hedge_siblings_keep_their_claims_open(text):
    # "To nie oznacza" is the sibling spelling of "to nie znaczy", and "nie mam
    # pewności" / "nie ma znaczenia" doubt the clause the comma hands over the
    # same way "nie wiadomo" does.
    assert _contains_deterministic_claim(text, None) is False, text


POLISH_NEGATIVE_INFLECTION_CLAIMS = [
    "Nie dostaniecie zezwoleń.",
    "Nie zdobędziecie pozwolenia.",
    "Nie dostaną wiz.",
    "Zdobędziecie pracę w tej firmie.",
]


@pytest.mark.parametrize("text", POLISH_NEGATIVE_INFLECTION_CLAIMS)
def test_polish_negative_inflections_reach_their_judgements(text):
    # Genitive plural nouns ("zezwoleń", "wiz") and the plural future
    # ("zdobędziecie") are the same judgement in the case the negation writes.
    assert _contains_deterministic_claim(text, "pl") is True, text
