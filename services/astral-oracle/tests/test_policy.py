import pytest

from app.policy import (
    detect_language,
    languages_match,
    normalize_reading_payload,
    validate_conversation_content,
)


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
