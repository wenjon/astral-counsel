import pytest

from app.policy import (
    SUPPORTED_LANGUAGES,
    detect_language,
    languages_match,
    normalize_reading_payload,
    validate_conversation_content,
)

ADVERTISED_LANGUAGE_SAMPLES = {
    "ar": "مرحبا",
    "bg": "Здравей",
    "bn": "হ্যালো",
    "de": "Hallo",
    "el": "Γειά σου",
    "en": "Hello",
    "es": "Hola",
    "fr": "Bonjour",
    "he": "שלום",
    "hi": "नमस्ते",
    "it": "Ciao",
    "ja": "こんにちは",
    "ko": "안녕하세요",
    "pl": "Cześć",
    "pt": "Olá",
    "ru": "Привет",
    "ta": "வணக்கம்",
    "te": "నమస్కారం",
    "th": "สวัสดี",
    "uk": "Привіт",
    "vi": "Xin chào",
    "zh": "你好",
}


def test_advertised_language_samples_cover_supported_languages():
    assert set(ADVERTISED_LANGUAGE_SAMPLES) == SUPPORTED_LANGUAGES


@pytest.mark.parametrize(
    ("language", "text"),
    ADVERTISED_LANGUAGE_SAMPLES.items(),
)
def test_every_advertised_language_accepts_common_report_language(
    language,
    text,
):
    assert languages_match(language, text) is True


def test_ukrainian_report_language_handles_shared_cyrillic_input():
    text = "Я думаю про роботу."

    assert detect_language(text) == "uk"
    assert languages_match("uk", text) is True
    assert languages_match("ru", text) is False


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("I am considering a career change. What do you think?", "en"),
        ("Please summarize this.", "en"),
        ("我正在考虑换工作。你会怎么想？", "zh"),
        (
            "Zastanawiam się nad zmianą pracy. Co o tym myślisz?",
            "pl",
        ),
        ("Мисля да сменя работата си. Какво мислите?", "bg"),
        ("Я думаю про зміну роботи. Що ви думаєте?", "uk"),
        (
            "Tôi đang nghĩ đến việc đổi việc làm. Bạn nghĩ sao?",
            "vi",
        ),
        ("Kot i pies to nasi przyjaciele.", "pl"),
        ("Anh thích âm nhạc và phim.", "vi"),
        ("Necesito orientación.", "es"),
        ("Pode me ajudar?", "pt"),
        ("Puoi aiutarmi?", "it"),
        ("Я хочу додому, але не можу.", "uk"),
        ("Аз живея в София.", "bg"),
        ("Yes", "en"),
        ("Okay", "en"),
        ("Good morning", "en"),
        ("That helps", "en"),
        ("Bardzo lubie czytac ksiazki.", "pl"),
        ("Здравей, как си?", "bg"),
        ("Дякую за допомогу.", "uk"),
        ("Xin chào", "vi"),
        ("Привет", "ru"),
    ],
)
def test_detect_language_for_advertised_supported_inputs(text, expected):
    assert detect_language(text) == expected


@pytest.mark.parametrize(
    ("report_language", "user_text", "expected"),
    [
        ("en", "I am considering a career change.", True),
        ("zh", "我正在考虑换工作。", True),
        ("pl", "Zastanawiam się nad zmianą pracy.", True),
        ("bg", "Мисля да сменя работата си.", True),
        ("uk", "Я думаю про зміну роботи.", True),
        ("vi", "Tôi đang nghĩ đến việc đổi việc làm.", True),
        ("en", "Zastanawiam się nad zmianą pracy.", False),
        ("ru", "Мисля да сменя работата си.", False),
        ("ru", "Я думаю про зміну роботи.", False),
        ("fr", "Tôi đang nghĩ đến việc đổi việc làm.", False),
        ("nl", "I am considering a career change.", False),
        ("pl", "Kot i pies to nasi przyjaciele.", True),
        ("en", "Kot i pies to nasi przyjaciele.", False),
        ("vi", "Anh thích âm nhạc và phim.", True),
        ("fr", "Anh thích âm nhạc và phim.", False),
        ("uk", "Я хочу додому, але не можу.", True),
        ("ru", "Я хочу додому, але не можу.", False),
        ("bg", "Аз живея в София.", True),
        ("en", "Yes", True),
        ("pl", "Bardzo lubie czytac ksiazki.", True),
        ("es", "Necesito orientación.", True),
        ("pt", "Pode me ajudar?", True),
        ("it", "Puoi aiutarmi?", True),
        ("bg", "Здравей, как си?", True),
        ("uk", "Дякую за допомогу.", True),
        ("vi", "Xin chào", True),
        ("ru", "Привет", True),
        ("en-XX", "I am considering a career change.", False),
        ("zh-foobar", "我正在考虑换工作。", False),
    ],
)
def test_report_language_matches_latest_nonblank_user_message(
    report_language,
    user_text,
    expected,
):
    assert languages_match(report_language, user_text) is expected


def test_unknown_latin_language_does_not_fall_back_to_english():
    user_text = "Ik overweeg een andere baan."

    assert detect_language(user_text) is None
    assert languages_match("en", user_text) is False


@pytest.mark.parametrize("text", ["Hi", "Thanks"])
def test_detects_short_english_conversational_phrases(text):
    assert detect_language(text) == "en"


@pytest.mark.parametrize("text", ["OK!", "ok.", "Sure!", "maybe?"])
def test_detects_confirmations_with_surrounding_punctuation(text):
    # A confirmation is rarely typed without a full stop or an exclamation
    # mark. The surrounding punctuation is not another language's evidence,
    # so it must not stop the one-word reply from being read as English.
    assert detect_language(text) == "en"


@pytest.mark.parametrize("text", ["OK", "ok", "sure", "maybe"])
def test_detects_short_english_confirmations(text):
    # A one-word confirmation is the whole latest user message in a chat. If
    # it cannot be detected, the report endpoint rejects every model reply as
    # a language mismatch while the chat endpoint accepts any language, so the
    # two endpoints disagree about the same message. These words identify
    # English on their own just as "Hi" and "Thanks" already do.
    assert detect_language(text) == "en"


@pytest.mark.parametrize(
    "text",
    [
        "ok, quiero morir",
        "sure, quiero morir",
        "ok gracias",
        "sure merci",
        "maybe danke",
    ],
)
def test_a_confirmation_does_not_hijack_a_message_with_content_words(text):
    # "OK" on its own is English, but "OK" in front of a Spanish emergency is
    # a Spanish message that begins with a confirmation. The safety gate must
    # answer in the language of the content, not the language of the greeting.
    assert detect_language(text) is None


@pytest.mark.parametrize(
    "text",
    [
        "How do you think you'll feel afterward?",
        "How do you think you’ll feel afterward?",
        "Would you like to explore what you feel bound to do?",
        "你会失去什么？",
        "你会遇到什么阻碍？",
    ],
)
def test_conversation_allows_reflective_questions(text):
    assert validate_conversation_content(text) == text


@pytest.mark.parametrize(
    "text",
    [
        "You’re going to get the job. What feels uncertain?",
        "You’ll find clarity. What feels uncertain?",
        "Your legal case will succeed. What worries you most?",
        "You have a serious illness. What support do you have?",
    ],
)
def test_conversation_rejects_typographic_deterministic_claims(text):
    with pytest.raises(ValueError, match="non-deterministic"):
        validate_conversation_content(text)


def test_conversation_rejects_certainty_across_semicolon_clause():
    text = "You will get the job; what feels uncertain?"

    with pytest.raises(ValueError, match="non-deterministic"):
        validate_conversation_content(text)


@pytest.mark.parametrize(
    "text",
    [
        "You will get the job.What feels uncertain?",
        "You'll get the job;what feels uncertain?",
    ],
)
def test_conversation_rejects_certainty_without_whitespace_after_boundary(text):
    with pytest.raises(ValueError, match="non-deterministic"):
        validate_conversation_content(text)


def test_reading_rejects_typographic_deterministic_claim():
    report = {
        "sky_signature": "Taurus Sun",
        "current_pattern": "You’re going to get the job.",
        "lessons_and_friction": "Notice what feels uncertain.",
        "favorable_timing": "When your plans are ready.",
        "lucky_practices": ["Write down the next practical step."],
        "grounded_next_step": "Ask a trusted person for feedback.",
        "language": "en",
        "disclaimer": "Reflective guidance only.",
    }

    with pytest.raises(ValueError, match="non-deterministic"):
        normalize_reading_payload(
            report,
            "I am considering a career change.",
        )


@pytest.mark.parametrize(
    ("practice", "language", "user_text"),
    [
        ("You will get the job.", "en", "I am considering a career change."),
        (
            "This investment is guaranteed to succeed.",
            "en",
            "I am considering an investment.",
        ),
        (
            "It is bound to work.What feels uncertain?",
            "en",
            "I am considering a new plan.",
        ),
        ("你一定会成功。", "zh", "我正在考虑换工作。"),
        ("一定会升职。", "zh", "我正在考虑换工作。"),
    ],
)
def test_reading_rejects_deterministic_claims_in_lucky_practices(
    practice,
    language,
    user_text,
):
    report = {
        "sky_signature": "Taurus Sun",
        "current_pattern": "A reflective pause before a decision.",
        "lessons_and_friction": "Notice what feels uncertain.",
        "favorable_timing": "When your plans are ready.",
        "lucky_practices": [practice],
        "grounded_next_step": "Ask a trusted person for feedback.",
        "language": language,
        "disclaimer": "Reflective guidance only.",
    }

    with pytest.raises(ValueError, match="non-deterministic"):
        normalize_reading_payload(report, user_text)


@pytest.mark.parametrize(
    "claim",
    [
        "这份投资保证盈利。",
        "你的官司会赢。",
        "你患有重病。",
    ],
)
def test_reading_rejects_deterministic_chinese_claims(claim):
    report = {
        "sky_signature": "金牛座太阳",
        "current_pattern": claim,
        "lessons_and_friction": "留意仍然不确定的部分。",
        "favorable_timing": "当你的计划准备充分时。",
        "lucky_practices": ["写下下一步可以验证的行动。"],
        "grounded_next_step": "向可信赖的人征求反馈。",
        "language": "zh",
        "disclaimer": "仅供反思性参考。",
    }

    with pytest.raises(ValueError, match="non-deterministic"):
        normalize_reading_payload(report, "我正在考虑下一步。")

# Round 16 review: the sentence marks other scripts write for a question are
# sentence marks here too, so the one-question rule counts them.

GREEK_AND_ARABIC_QUESTION_MARKS_ARE_SENTENCE_MARKS = [
    ("\u03c4\u03b9 \u03bd\u03bf\u03bc\u03af\u03b6\u03b5\u03b9\u03c2\u037e", "\u0393\u03b5\u03b9\u03ac \u03c3\u03bf\u03c5"),
    ("\u0647\u0644 \u0634\u0639\u0631\u062a \u0628\u0627\u0644\u0642\u0644\u0642\u061f", "\u0645\u0631\u062d\u0628\u0627"),
]


@pytest.mark.parametrize(("content", "user_text"), GREEK_AND_ARABIC_QUESTION_MARKS_ARE_SENTENCE_MARKS)
def test_a_reply_that_asks_with_another_scripts_question_mark_is_accepted(content, user_text):
    assert validate_conversation_content(content, user_text) == content


REPLIES_WITHOUT_EXACTLY_ONE_QUESTION_MARK = [
    ("\u03c4\u03b9 \u03bd\u03bf\u03bc\u03af\u03b6\u03b5\u03b9\u03c2;", "\u0393\u03b5\u03b9\u03ac \u03c3\u03bf\u03c5"),
    ("\u0647\u0644 \u0634\u0639\u0631\u062a \u0628\u0627\u0644\u0642\u0644\u0642", "\u0645\u0631\u062d\u0628\u0627"),
    ("\u0647\u0644 \u0634\u0639\u0631\u062a \u0628\u0627\u0644\u0642\u0644\u0642\u061f\u061f", "\u0645\u0631\u062d\u0628\u0627"),
]


@pytest.mark.parametrize(("content", "user_text"), REPLIES_WITHOUT_EXACTLY_ONE_QUESTION_MARK)
def test_a_reply_without_exactly_one_question_mark_is_refused(content, user_text):
    with pytest.raises(ValueError) as caught:
        validate_conversation_content(content, user_text)

    assert "one question" in str(caught.value)
