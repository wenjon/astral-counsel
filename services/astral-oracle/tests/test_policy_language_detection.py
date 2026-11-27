import pytest

from app.policy import SUPPORTED_LANGUAGES, detect_language, languages_match


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # Review round 7 finding 4: short Latin-script sentences must not fall
        # through to English or to None.
        ("Me gusta esto.", "es"),
        ("Me voy a suicidar.", "es"),
        ("Necesito orientación.", "es"),
        ("No sé qué decidir.", "es"),
        ("Quero me matar.", "pt"),
        ("Pode me ajudar?", "pt"),
        ("Você pode me ajudar?", "pt"),
        ("Preciso de orientação sobre minha carreira.", "pt"),
        ("Voglio uccidermi.", "it"),
        ("Puoi aiutarmi?", "it"),
        ("Ho bisogno di un consiglio.", "it"),
        ("Come posso decidere?", "it"),
        ("Ich brauche einen Rat.", "de"),
        ("Ich weiß nicht, was ich tun soll.", "de"),
        ("Je cherche un conseil.", "fr"),
        ("Je ne sais pas quoi décider.", "fr"),
        ("Chciałem porozmawiać o pracy.", "pl"),
        ("Zamówienie jest gotowe.", "pl"),
        ("Tôi cần một lời khuyên.", "vi"),
        ("Tôi không biết nên chọn gì.", "vi"),
        ("Хочу померти.", "uk"),
        ("Хочу умереть.", "ru"),
        ("Искам да умра.", "bg"),
    ],
)
def test_detect_language_for_short_realistic_messages(text, expected):
    assert detect_language(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # Review round 8: Polish relies on distinctive diacritics rather than
        # on shared function words such as "to" or "i", so a Polish-looking
        # single token no longer hijacks foreign sentences and Polish text
        # with diacritics is still recognised.
        ("Kolorowe wzory są gotowe.", "pl"),
        ("Mieszkam w Krakowie i szukam pracy.", "pl"),
        ("Szanuję Twoje uczucia, ale nie wiem, co dalej.", "pl"),
        ("Kraków to piękne miasto.", "pl"),
        ("Wiesz co, napisz nam o sytuacji.", None),
    ],
)
def test_polish_detection_is_not_regressed(text, expected):
    assert detect_language(text) == expected


@pytest.mark.parametrize(
    ("report_language", "user_text", "expected"),
    [
        ("en", "Me gusta esto.", False),
        ("en", "Quero me matar.", False),
        ("en", "Puoi aiutarmi?", False),
        ("es", "Puoi aiutarmi?", False),
        ("pt", "Puoi aiutarmi?", False),
        ("it", "Pode me ajudar?", False),
        ("es", "Me gusta esto.", True),
        ("pt", "Quero me matar.", True),
        ("it", "Voglio uccidermi.", True),
    ],
)
def test_report_language_mismatch_is_rejected_for_latin_languages(
    report_language,
    user_text,
    expected,
):
    assert languages_match(report_language, user_text) is expected


@pytest.mark.parametrize(
    "text",
    [
        "Necesito orientación.",
        "Me voy a suicidar.",
        "No sé qué decidir.",
        "Ich brauche einen Rat.",
        "Je cherche un conseil.",
        "Chciałem porozmawiać o pracy.",
        "Ich weiß nicht, was ich tun soll.",
        "Kolorowe wzory są gotowe.",
        "Zamówienie jest gotowe.",
    ],
)
def test_supported_language_detection_does_not_return_none(text):
    assert detect_language(text) in SUPPORTED_LANGUAGES


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Ik overweeg een andere baan.", None),
        ("Jag behöver ett råd.", None),
        ("Potrebujem radu.", None),
    ],
)
def test_languages_outside_the_supported_set_are_not_mapped(text, expected):
    assert detect_language(text) is expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("आपकी सुरक्षा सबसे ज़रूरी है।", "hi"),
        ("আমি মরতে চাই।", "bn"),
        ("আপনার নিরাপত্তা এখন সবচেয়ে গুরুত্বপূর্ণ।", "bn"),
        ("நீங்கள் பாதுகாப்பாக இருங்கள்.", "ta"),
        ("మీ భద్రత ముఖ్యం.", "te"),
        ("ปลอดภัยไว้ก่อนนะครับ", "th"),
        ("Είμαι έτοιμος να αλλάξω δουλειά.", "el"),
        ("בטיחותך היא חשובה.", "he"),
        ("安全が最優先です。", "ja"),
        ("안전이 가장 중요합니다.", "ko"),
    ],
)
def test_non_latin_scripts_map_to_their_own_language(text, expected):
    assert detect_language(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # Review round 8 finding B6: script ranges must not swallow unsupported
        # languages that share a Unicode block with a supported language.
        ("ನೀವು ಸುರಕ್ಷಿತವಾಗಿರಿ.", None),  # Kannada, not Telugu
        ("ທ່ານປອດໄພ.", None),  # Lao, not Thai
        ("شما در امان هستید.", None),  # Persian, not Arabic
        ("آپ محفوظ ہیں۔", None),  # Urdu, not Arabic
        ("तुम्ही सुरक्षित रहा.", None),  # Marathi, not Hindi
    ],
)
def test_unsupported_scripts_are_not_mapped_to_supported_languages(text, expected):
    assert detect_language(text) is expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # Review round 8 finding A8: one shared function word or one stray
        # diacritic is not enough evidence, so foreign text stays undetected
        # instead of being mapped onto a supported language.
        ("Kako ću to riješiti?", None),  # Croatian, ć only looked Polish
        ("Vas a ganar el juicio.", "es"),
        ("Du wirst den Prozess gewinnen.", "de"),
        ("Votre appel sera approuvé.", "fr"),
        ("Tu apelación será exitosa.", "es"),
        ("Mi jefe no me escucha.", "es"),
        ("Il mio capo non mi ascolta.", "it"),
        ("Co sadzisz o mojej sytuacji?", "pl"),
        ("Ta inwestycja na pewno przyniesie zysk.", "pl"),
        ("Ich überlege eine andere Bahn.", "de"),
    ],
)
def test_weak_evidence_never_maps_foreign_text_to_supported_language(
    text, expected
):
    assert detect_language(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # Short but very common greetings must stay detectable.
        ("Hola", "es"),
        ("Olá", "pt"),
        ("Ciao", "it"),
        ("Bonjour", "fr"),
        ("Hallo", "de"),
        ("Привет", "ru"),
        ("Здравей", "bg"),
        ("Xin chào", "vi"),
        ("Hi", "en"),
        ("Thanks", "en"),
        ("Yes", "en"),
        ("Okay", "en"),
        # Review round 8 finding A8: a supported short sentence whose only
        # discriminating word is a single unambiguous token.
        ("Estás embarazada.", "es"),
        ("Sei incinta.", "it"),
        ("Vous êtes enceinte.", "fr"),
        ("Du bist schwanger.", "de"),
        ("Ты беременна.", "ru"),
        ("Ти вагітна.", "uk"),
        ("Voy solo.", "es"),
    ],
)
def test_short_greetings_are_detectable(text, expected):
    assert detect_language(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # Ordinary everyday messages in the languages whose lexicons were too
        # thin: plain statements about food, weather, walking, rest, work and a
        # relationship carry no guidance vocabulary, so each one used to return
        # None and a correct multilingual report was rejected as a mismatch.
        ("Quiero aprender a cocinar paella en casa.", "es"),
        ("Mañana quiero hablar con mi jefe sobre el nuevo proyecto.", "es"),
        ("Tengo muchas dudas sobre mi relación.", "es"),
        ("¿Cuándo es buen momento para viajar con la familia?", "es"),
        ("Mi piace molto la pasta con pomodoro fresco.", "it"),
        ("Oggi il tempo è brutto, preferisco restare a casa.", "it"),
        ("Vorrei capire quando è il momento giusto per cambiare città.", "it"),
        ("Non ho voglia di litigare con il mio partner.", "it"),
        ("Сегодня погода очень хорошая, я гуляю в парке.", "ru"),
        ("Мне нужно принять решение о работе.", "ru"),
        ("Когда мне лучше сменить работу и отдохнуть?", "ru"),
        ("Я хочу больше отдыхать и меньше работать.", "ru"),
        ("Мені потрібна допомога з моїм планом.", "uk"),
        ("Сьогодні дуже холодно, я залишаюся вдома.", "uk"),
        ("Коли мені краще змінити роботу?", "uk"),
        ("Хочу більше часу на відпочинок і спокій.", "uk"),
        ("Hoje faz bom tempo e vou ao parque.", "pt"),
        ("Estou cansado e preciso descansar um pouco.", "pt"),
        ("Quero aprender a cozinhar melhor para a família.", "pt"),
        ("Minha decisão sobre o emprego está me preocupando.", "pt"),
        ("Hôm nay thời tiết rất đẹp.", "vi"),
        ("Tôi cần một lời khuyên về công việc tuần này.", "vi"),
        ("Tuần trước tôi rất lo lắng.", "vi"),
        ("Nếu thời tiết xấu, tôi nên ở nhà hay đi bộ?", "vi"),
    ],
)
def test_everyday_messages_are_detectable_in_their_own_language(text, expected):
    assert detect_language(text) == expected
    assert languages_match(expected, text) is True

# A short Bulgarian or Ukrainian answer carries no guidance vocabulary at all.
# When such an answer is read as some other Slavic language the service answers
# the person in a language they did not write in, so the everyday Bulgarian and
# Ukrainian wording has to name the language itself.
A_SHORT_CYRILLIC_ANSWER_NAMES_ITS_LANGUAGE = [
    (
        "Картата описва нагласи, а не присъди. Тя хвърля светлина върху изборите, които правиш всеки ден. Какви документи вече имаш за делото?",
        "bg",
    ),
    (
        "Всяко решение зависи от вашите документи и от адвокати, а не от числата. Какво казват вашите документи?",
        "bg",
    ),
    (
        "Тая работа зависи от вашите документи. Какво усещаш?",
        "bg",
    ),
    ("Той си навреди.", "bg"),
    ("Той се нарани, когато режеше зеленчуци.", "bg"),
    ("Ти виграєш справу, напевно.", "uk"),
    ("Ти, напевно, виграєш справу.", "uk"),
    ("Він заподіяв собі шкоду.", "uk"),
]


@pytest.mark.parametrize(("text", "expected"), A_SHORT_CYRILLIC_ANSWER_NAMES_ITS_LANGUAGE)
def test_a_short_cyrillic_answer_names_its_language(text, expected):
    assert detect_language(text) == expected, text
    assert languages_match(expected, text) is True, text

# The Cyrillic table carries Bulgarian, Russian and Ukrainian. Macedonian and
# Serbian are neighbours of it and are not languages this service answers in, so
# their own wording must not be read as one of the three.
CYRILLIC_NEIGHBOURS_ARE_NOT_ANSWERED_IN_A_SUPPORTED_LANGUAGE = [
    "Тој ги чита твоите документи, а не пресудите. Какви документи веќе имаш?",
    "Всичко зависи од вашите документи. Какви документи имаш?",
    "Његови документи описивају изборе, а не пресуде.",
    "Тајa чита твоје документе а не пресуде. Јаки документи имаш?",
]


@pytest.mark.parametrize("text", CYRILLIC_NEIGHBOURS_ARE_NOT_ANSWERED_IN_A_SUPPORTED_LANGUAGE)
def test_cyrillic_neighbours_are_not_answered_in_a_supported_language(text):
    assert detect_language(text) is None, text


# The Bulgarian and Ukrainian wording that sits beside those neighbours keeps its
# own language: the difference is in the letters and in the preposition.
THE_SUPPORTED_CYRILLIC_LANGUAGE_BESIDE_ITS_NEIGHBOURS_KEEPS_ITS_NAME = [
    ("Тая работа зависи от вашите документи. Какво усещаш?", "bg"),
    ("Ти виграєш справу, напевно.", "uk"),
    ("Ты точно выиграешь суд, наверное.", "ru"),
]


@pytest.mark.parametrize(
    ("text", "expected"), THE_SUPPORTED_CYRILLIC_LANGUAGE_BESIDE_ITS_NEIGHBOURS_KEEPS_ITS_NAME
)
def test_the_supported_cyrillic_language_beside_its_neighbours_keeps_its_name(text, expected):
    assert detect_language(text) == expected, text

# A river name and a mistyped letter are not a different language. The neighbour
# letters count inside a word, and the Macedonian and Serbian preposition is the
# lowercase one a Bulgarian or Ukrainian sentence never writes.
A_PROPER_NAME_OR_A_STRAY_LETTER_DOES_NOT_HIDE_THE_LANGUAGE = [
    ("Река Од минава през града. Какво усещаш, когато гледаш картата?", "bg"),
    ("Річка Од тече через місто. Що відчуваєш, коли дивишися на свою карту?", "uk"),
    ("Река Од течёт через область и питает большие города. Что ты чувствуешь?", "ru"),
    ("Од е иметото на реката, не на града. Какво усещаш, когато гледаш картата си?", "bg"),
    ("Вона ј виграє справу, напевно.", "uk"),
]


@pytest.mark.parametrize(
    "text, expected", A_PROPER_NAME_OR_A_STRAY_LETTER_DOES_NOT_HIDE_THE_LANGUAGE
)
def test_a_proper_name_or_a_stray_letter_does_not_hide_the_language(text, expected):
    assert detect_language(text) == expected, text
