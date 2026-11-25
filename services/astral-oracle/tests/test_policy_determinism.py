"""Round-8 determinism contract for the twenty advertised non-EN/ZH languages.

A review established that the guard was English-and-Chinese only: every
second-person future claim in the other languages passed validation. These
tables are evidence the guard now covers all twenty-two tags, and that the
clause connector fix no longer lets "and"/"so"/":" join a hedge to a claim.
"""

import pytest

from app.policy import _contains_deterministic_claim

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
