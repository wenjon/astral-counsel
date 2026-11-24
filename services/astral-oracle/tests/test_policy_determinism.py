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
