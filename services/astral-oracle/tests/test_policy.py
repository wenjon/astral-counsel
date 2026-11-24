import pytest

from app.policy import detect_language, languages_match


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("I am considering a career change. What do you think?", "en"),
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
