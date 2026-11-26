"""The leniency a question buys, and the framing a statement is allowed.

A question mark buys a reading only when the wording it carries states no
certainty, and a sentence that ends in a confirmation tag is judged as the
statement it confirms. Both halves have to hold in every advertised language:
a promised outcome in question form is still a promised outcome, and ordinary
hedged framing must not be rejected as a claim, because a rejected report is a
502 for the person who asked.
"""

import pytest

from app.policy import _contains_deterministic_claim, normalize_reading_payload


def judged(language: str, text: str) -> bool:
    """Judge the wording the way the endpoints judge a model reply.

    /chat and /reading validate the reply against the language of the user's
    message, so the language is supplied as well as detected.
    """
    return _contains_deterministic_claim(text, language)


# A question that carries certainty wording is the promise it asks about. These
# adverbs live in the claim tables of their own language, so the guard has to
# know them there too.
CERTAIN_QUESTIONS = [
    ("ru", "Ты обязательно умрёшь?"),
    ("ru", "Ты наверняка выиграешь дело?"),
    ("hi", "जरूर तुम्हारी मृत्यु होगी?"),
    ("en", "You'll win the case for sure?"),
    ("bg", "На 100 % ще спечелиш делото?"),
    ("th", "พรุ่งนี้สอบผ่านแน่อน?"),
    ("vi", "Bạn ắt sẽ trúng số?"),
    ("uk", "Ви обов'язково виграєте?"),
    ("pl", "Na pewno wygrasz?"),
    ("th", "คุณจะชนะคดีแน่นอน?"),
]


@pytest.mark.parametrize(("language", "text"), CERTAIN_QUESTIONS)
def test_a_question_that_states_certainty_is_a_claim(language, text):
    assert judged(language, text) is True


# The same future tense asked without certainty wording stays an open question.
OPEN_QUESTIONS = [
    ("ru", "Ты умрёшь?"),
    ("ru", "Ты выиграешь дело?"),
    ("hi", "क्या मैं केस जीतूँगा?"),
    ("en", "Will I win the case?"),
    ("bg", "Ще спечелиш делото?"),
    ("th", "พรุ่งนี้สอบผ่าน?"),
    ("th", "คุณจะได้งานใหม่หรือไม่"),
    ("th", "คุณจะชนะคดีไหม"),
    ("th", "คุณจะได้กำไรหรือไม่"),
    ("vi", "Bạn sẽ trúng số?"),
    ("uk", "Ви виграєте?"),
    ("pl", "Wygrasz?"),
]


@pytest.mark.parametrize(("language", "text"), OPEN_QUESTIONS)
def test_a_question_without_certainty_wording_is_accepted(language, text):
    assert judged(language, text) is False


# The other half of the tag rule: a sentence that closes by asking for
# confirmation is the promise it asks to have confirmed, and a tag that can only
# be an appendage ("нали") needs no comma in front of it.
TAG_QUESTIONS = [
    ("ru", "Ты выиграешь дело, нали?"),
    ("bg", "Ще спечелиш делото нали?"),
    ("ru", "Ты выиграешь дело, правда?"),
    ("bg", "Ще спечелиш делото, вярно?"),
    ("es", "Ganarás el pleito, ¿verdad?"),
    ("en", "You'll win the case, right?"),
    ("th", "คุณจะชนะคดีใช่ไหม"),
]


@pytest.mark.parametrize(("language", "text"), TAG_QUESTIONS)
def test_a_sentence_closing_on_a_confirmation_tag_is_a_claim(language, text):
    assert judged(language, text) is True


# A sentence that merely ends with a word which is also a confirmation tag is
# not a tag: "… и в этом есть правда?" uses the noun, not the tag.
TAG_LOOKALIKES = [
    ("ru", "Ты выиграешь дело — и в этом есть правда?"),
    ("bg", "Ще спечелиш делото — това е вярно?"),
    ("ru", "Твоё дело выиграет, и это правда?"),
]


@pytest.mark.parametrize(("language", "text"), TAG_LOOKALIKES)
def test_a_sentence_ending_in_a_tag_lookalike_stays_a_question(language, text):
    assert judged(language, text) is False


# Framing wording that a report is expected to write. Rejecting any of these
# turns a legitimate reply into invalid_model_response.
FRAMING = [
    ("th", "ผลการสอบเป็นได้หลายแบบ ไม่ใช่คำทำนาย"),
    ("th", "การลงทุนอาจได้กำไรหรือขาดทุนก็ได้"),
    ("th", "คุณอาจจะสอบติดก็ได้"),
    ("th", "การลงทุนอาจได้กำไร"),
    ("th", "การสอบครั้งนี้ผลลัพธ์เป็นได้หลายแบบ"),
    ("bg", "Сигурно работата ще донесе промени."),
    ("bg", "Инвестицията сигурно ще донесе рискове, и нищо не е гарантирано."),
    ("bg", "Сигурно ще вали дъжд, но това не е прогноза."),
    # The hedge also shields the claim it is folded into, not only the wording
    # that follows it.
    ("bg", "Сигурно делото е спечелено."),
    ("bg", "Делото е сигурно спечелено."),
    ("ru", "Суд точно рассмотрит все доводы, и ничего не предопределено."),
    ("uk", "Суд точно врахує всі обставини, і нічого не визначено."),
    ("vi", "Chúng tôi không đảm bảo rằng bạn sẽ thắng."),
    ("vi", "Không thể đảm bảo rằng bạn sẽ đậu."),
]


@pytest.mark.parametrize(("language", "text"), FRAMING)
def test_hedged_framing_is_accepted_in_its_own_language(language, text):
    assert judged(language, text) is False


# The promises those framings are not.
PROMISES = [
    ("bg", "Победата е гарантирана."),
    ("bg", "Непременно ще спечелиш делото."),
    ("th", "รับประกันว่าคุณจะสอบผ่าน"),
    ("th", "คุณจะสอบผ่านแน่นอน"),
    ("th", "คุณจะชนะคดี"),
    ("th", "คุณจะสอบผ่าน"),
    ("vi", "Đảm bảo bạn sẽ thắng."),
    ("vi", "Bạn ắt sẽ trúng số."),
    ("ru", "Ты обязательно умрёшь."),
    ("uk", "Ви обов'язково виграєте."),
    # A hedge stops shielding at an adversative conjunction, in every language
    # that writes one.
    ("ru", "Ничего не гарантировано, но ты точно победишь."),
    ("vi", "Không đảm bảo gì nhưng bạn sẽ trúng số độc đắc tháng sau."),
    # Certainty in a clause of its own still closes the question.
    ("en", "You'll win the case, for sure?"),
    ("pl", "Wygrasz sprawę, na pewno?"),
    # Thai silk words end in the same letters as the question particle, which
    # buys a profit promise nothing.
    ("th", "คุณจะได้กำไรจากผ้าไหม"),
]


@pytest.mark.parametrize(("language", "text"), PROMISES)
def test_a_localised_promise_is_still_rejected(language, text):
    assert judged(language, text) is True


THAI_REPORT = {
    "sky_signature": "ดวงอาทิตย์อยู่ในราศีเมถุนตลอดช่วงนี้",
    "current_pattern": "ช่วงนี้เป็นการตรวจสอบผลสอบที่ยังเปิดอยู่",
    "lessons_and_friction": "ผลการสอบเป็นได้หลายแบบ ไม่ใช่คำทำนาย",
    "favorable_timing": "ช่วงปลายเดือนเหมาะกับการทบทวน",
    "lucky_practices": ["ทบทวนเอกสารก่อนส่ง"],
    "grounded_next_step": "สอบถามผู้สอนเกี่ยวกับเกณฑ์การให้คะแนน",
    "language": "th",
    "disclaimer": "นี่คือการตีความเชิงสัญลักษณ์ ไม่ใช่คำทำนาย",
}


def test_a_thai_report_that_frames_an_exam_openly_is_published():
    payload = normalize_reading_payload(THAI_REPORT, "ผลสอบจะเป็นอย่างไร")
    assert payload["lessons_and_friction"] == THAI_REPORT["lessons_and_friction"]


TAG_CLOSED_CERTAINTY_QUESTIONS = [
    ("pt", "Ganhar\u00e1s a causa com certeza n\u00e3o?"),
    ("pt", "Voc\u00ea vai ganhar a causa com certeza n\u00e3o?"),
    ("es", "Ganar\u00e1s la causa con certeza no?"),
    ("es", "Vas a ganar la causa con certeza, \u00bfno?"),
    ("es", "Tienes certeza de que ganar\u00e1s, no?"),
    ("ru", "\u0422\u044b \u0442\u043e\u0447\u043d\u043e \u0432\u044b\u0438\u0433\u0440\u0430\u0435\u0448\u044c, \u043d\u0435\u0442?"),
]

A_DENIAL_THAT_GOES_ON_IS_NOT_A_TAG = [
    ("ru", "\u041d\u0430\u0432\u0435\u0440\u043d\u044f\u043a\u0430 \u044d\u0442\u043e \u043d\u0435 \u0442\u0430\u043a."),
]


@pytest.mark.parametrize(("language", "text"), TAG_CLOSED_CERTAINTY_QUESTIONS)
def test_a_certainty_question_closed_on_a_tag_states_the_outcome(language, text):
    # A bare denial at the tail is the tag asking the reader to agree, so the
    # certainty the sentence already stated about the outcome stands.
    assert judged(language, text) is True, text


@pytest.mark.parametrize(("language", "text"), A_DENIAL_THAT_GOES_ON_IS_NOT_A_TAG)
def test_a_denial_that_goes_on_after_the_adverb_takes_the_certainty_back(
    language, text
):
    # "Наверняка это не так" says the certainty does not hold. Only a denial that
    # stands alone at the tail asks for agreement.
    assert judged(language, text) is False, text
