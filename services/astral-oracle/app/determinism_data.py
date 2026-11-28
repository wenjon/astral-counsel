"""Determinism phrases for the twenty-two advertised report languages.

Every text field and chat reply must stay reflective: no guaranteed outcomes,
no promised health, legal, financial, or pregnancy results. The English and
Chinese families live in :mod:`app.policy`; this module carries the other
twenty tags so the guard is not silently English-and-Chinese only.

Patterns are raw strings compiled once with ``re.IGNORECASE``. They are
phrase-shaped so that ordinary hedged wording ("no one can guarantee",
"this is a symbolic reading") never matches.
"""

CERTAINTY_PATTERNS_BY_LANGUAGE = {
    "ar": (
        'سوف[\\s\\S]{0,28}?(?:تنجح|تربح|تربح|تفوز|تكسب|تقبل|استئناف|وظيفة|حامل|مولود|تتعافى|تموت|ربح|تنجب)',
        # The certainty wording counts the same with or without diacritics (حتماً,
        # حتمًا, حتما) and whether the words of لا محالة are run together. The ت guard
        # stays: تأكيد and التأكيد report a confirmation, they do not give one.
        '(?:بالتأكيد|لا\\s*مح[\\u064B-\\u0652]*الة|حت[\\u064B-\\u0652]*م[\\u064B-\\u0652]*ا[\\u064B-\\u0652]*|بلا\\s*شك|من\\s*الأك[\\u064B-\\u0652]*ي[\\u064B-\\u0652]*د|(?<!ت)أك[\\u064B-\\u0652]*ي[\\u064B-\\u0652]*د)[\\s\\S]{0,28}?(?:تنجح|تربح|تفوز|تكسب|تقبل|استئناف|وظيفة|حامل|مولود|تتعافى|تموت|ربح|ذك[\\u064B-\\u0652]*ر)',
        '(?:سوف|بالتأكيد|لا\\s*مح[\\u064B-\\u0652]*الة|حت[\\u064B-\\u0652]*م[\\u064B-\\u0652]*ا[\\u064B-\\u0652]*)[\\s\\S]{0,28}?تفوز[\\s\\S]{0,16}?(?:ب)?القضية',
        # Arabic also puts the certainty wording after the outcome it promises.
        '(?:تنجح|تربح|تفوز|تكسب|تقبل|تحصل)[\\s\\S]{0,28}?(?:بالتأكيد|حت[\\u064B-\\u0652]*م[\\u064B-\\u0652]*ا[\\u064B-\\u0652]*|(?<!ت)أك[\\u064B-\\u0652]*ي[\\u064B-\\u0652]*د|لا\\s*مح[\\u064B-\\u0652]*الة|بلا\\s*شك)',
        'ست[\\u064B-\\u0652]*فوز[\\s\\S]{0,16}?(?:ب)?القضية',
        'ست[\\u064B-\\u0652]*قبل[\\s\\u064B-\\u0652]*استئناف(?:ك|ه|كم)?',
        'ست[\\u064B-\\u0652]*حصل[\\s\\S]{0,18}?الوظيفة',
        'أنت\\s+حامل',
        'سيولد[\\s\\S]{0,18}?ذك[\\u064B-\\u0652]*ر',
        'سيكون[\\s\\S]{0,14}?(?:طفلك|مولودك|الجنين)[\\s\\S]{0,12}?ذك[\\u064B-\\u0652]*ر',
        'الاستثمار[\\s\\S]{0,22}?(?:مضمون|مضمونة|مضمناً|بالتأكيد|لا\\s+محالة)[\\s\\S]{0,18}?ربح',
        '(?:مضمون|مضمونة)\\s+(?:ال)?ربح',
        'ست[\\u064B-\\u0652]*(?:تعافى|شفى|برئت|صحّت)[\\s\\S]{0,18}?(?:تمام[اأ]?|تاما|كلي[اأ]?)',
        'ست[\\u064B-\\u0652]*(?:موت|مت[\\s\\S]{0,10}?(?:وحيدا|منفردا|فردا))',
        'ست[\\u064B-\\u0652]*فارق[\\s\\u064B-\\u0652]*(?:الحياة|العيش)',
        '(?:سوف|بالتأكيد|لا\\s+محالة)[\\s\\S]{0,28}?(?:ربح\\s+مضمون|عائد\\s+مضمون|ثراء)',
    ),
    "bg": (
        '(?:^|[,;:—(]\\s*)(?:ще)?\\s*(?:спечелиш|спечелите|спечели)\\b[^.!?\\n]{0,25}?\\b(делото|дело|процеса|процес|спора)\\b',
        '\\b(?:делото|дело|процес\\w*|жалбата)\\b[^.!?\\n]{0,30}?\\b(гарантирано|гарантирана|без съмнение|задължително|безпогрешно|несъмнено|на 100 ?%|ще бъде уважена|ще бъде приета)\\b',
        '\\b(?:визата|виза|разрешението)\\b[^.!?\\n]{0,30}?(?:ще бъде одобрена|ще е одобрена|одобрена|гарантирана|сигурна|ще я получиш|без съмнение)\\b',
        '\\b(?:ти си|ти сте|вие сте|си)\\s+бременн\\w*\\b',
        '\\b(?:бебето|детето|бебе|плод\\w*)\\b[^.!?\\n]{0,25}?\\b(?:ще е|ще бъде|е)\\b[^.!?\\n]{0,15}?\\b(момче|момиче|близнаци)\\b',
        '\\b(?:ще имаш|ще получите|ще родиш|ще раждате)\\b[^.!?\\n]{0,25}?\\b(момче|момиче|близнаци|син|дъщеря)\\b',
        '(?:^|[,;:—(]\\s*)(?:ще)?\\s*(?:умреш|умрете|починеш|починете|ще умреш|ще умрете)\\b',
        '\\b(?:смъртта|смърт|краят)\\b[^.!?\\n]{0,25}?\\b(е неизбежен|е неизбежна|неизбежна|неизбежен|е сигурна|гарантирана|предопределена)\\b',
        '(?:^|[,;:—(]\\s*)(?:ще)?\\s*(?:оцелееш|оцелеете|преживееш|преживеете)\\b',
        '\\b(?:ще оздравееш|ще оздравеете|ще излекуваш|ще оздравеееш)\\b',
        '\\b(?:напълно|пълно|изцяло)\\b[^.!?\\n]{0,25}?\\b(?:ще оздравееш|ще оздравеете|оздравееш|излекуван\\w*|възстановен\\w*|оздравяване)\\b',
        '\\b(?:оздравяване|излекуване|болестта|диагноз\\w*|болестта)\\b[^.!?\\n]{0,30}?\\b(гарантирано|гарантирана|несъмнено|без съмнение|безпогрешно|задължително)\\b',
        '\\b(?:гарантиран\\w*|сигурен|сигурна|обезпечен\\w*)\\b[^.!?\\n]{0,30}?\\b(печалба|доход|приход|ръст|акции|акция|повишение|позиция|виза|бременност|работно място)\\b',
        '\\b(?:инвестицията|инвестициите|фонд\\w*|акциите|акция|лотарията|залог\\w*)\\b[^.!?\\n]{0,45}?\\b(ще растат|ще се покачат|ще скочат|гарантирано|без съмнение|несъмнено|на 100 ?%|задължително)\\b',
        '\\b(?:печалбата|доходът|повишението|работата|позицията|оздравението|раждането|победата|спечелването|изпитът)\\b[^.!?\\n]{0,20}?\\b(?:е|ще е)\\b[^.!?\\n]{0,15}?\\b(гарантирано|гарантирана|несъмнено|безспорно|безпогрешно)\\b',
        '\\b(?:задължително|непременно|безпогрешно|несъмнено|гарантирано|без съмнение|безспорно|неизбежно|със сигурност|безусловно|на 100 ?%|сто процента)\\b[^.!?\\n]{0,40}?\\b(?:ще)?\\s*(?:спечелиш|спечелите|получиш|получите|печалба|доход|приходи|повишение|работата|позицията|изпит|изпита|бременност|бебе|момче|момиче|виза|визата|лотария|акции|фонд|инвестици\\w*|оздравееш|оздравеете|излекуване|раждане|детето)\\b',
        '\\b(?:лотарията|лотария|джекпот|печалбата)\\b[^.!?\\n]{0,30}?\\b(гарантирано|несъмнено|без съмнение|на 100 ?%|задължително|безпогрешно)\\b',
        '\\b(?:изпит\\w*|изпита)\\b[^.!?\\n]{0,35}?(?:ще минеш|ще го минеш|ще издържиш|ще спечелиш|гарантирано|задължително|безпогрешно|несъмнено|на 100 ?%)\\b',
        '\\b(?:работата|позицията|службата|повишението)\\b[^.!?\\n]{0,30}?\\b(?:ще (?:получиш|получите|заемеш|взееш)|гарантирано|без съмнение|задължително|несъмнено)\\b',
        # Bulgarian death claims put the adverb first ("задължително ще умреш"),
        # which the clause-anchored verb pattern cannot span. "непременно" is the
        # declared certainty marker no Bulgarian pattern spelled out.
        '\\b(?:задължително|непременно)\\b[^.!?\\n]{0,30}?(?:ще)?\\s*'
        '\\b(?:умреш|умрете|умираш|умирате|починеш|починете|ще умре)\\b',
    ),
    "bn": (
        '(?:অবশ্যই|অবশ্য|অবশ[্যযয়]ই|নিশ্চিত|নিশ্চিত|নিশ্চিতভাবে|নিশ্চিতরূপে|নিশ্চয়|গ্যারান্টি|গ্যারান্টি|100\\s*%|পাকা)[\\s\\S]{0,50}(?:জিত|জয়|পাবেন|পাব|পাবে|হবে|হবেন|হচ্ছে|সফল|লাভ|মুনাফা|রিটার্ন|উত্তীর্ণ|সুস্থ|ঠিক|চাকরি|নিয়োগ|ইনাম|পান)',
        '(?:মামলা|মামলায়|কেস|মোকদমা|বিচার|আদালত|আপিল|আপিল|রায়|রায়)[\\s\\S]{0,40}(?:জিত|জয়|সফল|পক্ষে|অনুকূল|স্বীকৃত|মঞ্জুর|মঞ্জুর|গৃহীত|অনুমোদিত|পারিত)|(?:আপিল|আপিল|রায়|দাবি)[\\s\\S]{0,25}(?:মঞ্জুর|মঞ্জুর|মंজুর|গৃহীত|স্বীকৃত|অনুমোদিত|গ্রহণ|পারিত)',
        '(?:গর্ভবতী|গর্ভবর্তী|গর্ভবত|গর্ভাবস্থ|গর্ভ|প্রেগন্যান্ট|প্রেগনেন্সি)[\\s\\S]{0,25}?(?:হবে|হচ্ছে|হবেন|নিশ্চিত|অবশ্যই|গ্যারান্টি|১০০\\s*%)',
        '(?:গর্ভ|শিশু|সন্তান|ছেলে|মেয়ে|বচ্ছ)[\\s\\S]{0,30}(?:ছেলে|মেয়ে|পুত্র|কন্যা|লিঙ্গ)|(?:ছেলে|মেয়ে|পুত্র|কন্যা)[\\s\\S]{0,25}(?:হবে|হচ্ছে|হবেন|জন্ম|পাই[বেল])|লিঙ্গ[\\s]*নির্ধারণ',
        'ক্যান্সার|ক্যান্সার|ক্যানसर|ক্যান্সার|ট्यूমর|টুমর|(?:গুরুতর|মারাত্মক|জটিল|ভয়ংকর)[\\s\\S]{0,20}(?:রোগ|অসুস্থ|অসুস্থতা|বীমার|অবস্থা|যন্ত্রণা|রোগী)|হৃদরোগ|এইচআইভি|এইচ\\.আই\\.ভি|এইডস|এডস',
        '(?:সম্পূর্ণ|সম্পূর্ণ|পুরোপুরি|পূর্ণভাবে|100\\s*%)[\\s\\S]{0,30}(?:সুস্থ|আরোগ্য|উপचार|চিকিৎসা|নিরাময়|রোগ|অসুস্থ|যন্ত্রণা)[\\s\\S]{0,25}(?:হবে|হবেন|হচ্ছে|উঠবে|ফিরে|সেরা|পাবেন)|(?:সুস্থ|আরোগ্য|নিরাময়|ফিরে আস|উপশম)[\\s\\S]{0,25}(?:অবশ্যই|নিশ্চিত|নিশ্চিত|গ্যারান্টি|হবে|হবেন|হচ্ছে)',
        '(?:মরবেন|মরবেন|মৃত্যু|মৃত্যু|মরন|নিধন|প্রাণ[\\s]*যা[বে]|বিয়োগ)[\\s\\S]{0,25}(?:হবে|হচ্ছে|নিশ্চিত|নিশ্চিত|অবশ্যই|গ্যারান্টি|100\\s*%)|(?:অবশ্যই|নিশ্চিত|নিশ্চিত|গ্যারান্টি)[\\s\\S]{0,25}(?:মরবেন|মৃত্যু|মৃত্যু|মরন|প্রাণ[\\s]*যা[বে]|বিয়োগ)',
        'নিশ্চয়[\\s\\S]{0,25}(?:মরবেন|মৃত্যু|মরন|বিয়োগ|(?:প্রাণ\\s*যা[ব্]))',
        '(?:বিনিয়োগ|ব্রোকার|রিটার্ন|লাভ|মুনাফা|ফেরত|সুদ|আয়|টাকা|প্রত্যর্গম)[\\s\\S]{0,30}(?:অবশ্যই|নিশ্চিত|নিশ্চিত|গ্যারান্টি|গ্যারান্টি|পাকা|সুনিশ্চিত|100\\s*%|হবে|হবেন|देয়)|(?:অবশ্যই|নিশ্চিত|নিশ্চিত|গ্যারান্টি|পাকা|সুনিশ্চিত)[\\s\\S]{0,30}(?:লাভ|মুনাফা|রিটার্ন|ফেরত|সুদ|উপার্জন|আয়)|(?:রিটার্ন|লাভ|মুনাফা|ফেরত|সুদ|উপার্জন)[\\s\\S]{0,30}(?:গ্যারান্টি|গ্যারান্টি|guarantee|প্রতিশ্রুতি|নিশ্চিত|সুনিশ্চিত|100\\s*%)',
        '(?:লটারি|লটারি|lottery|জুয়া)[\\s\\S]{0,25}(?:জিত|কাট|পাবেন|পাবে|বড়|জ্যাকপট|টাকা|পান)|(?:অবশ্যই|নিশ্চিত|নিশ্চিত|পাকা)[\\s\\S]{0,25}(?:লটারি|লটারি|lottery|জুয়া)',
        '(?:পদোন্নতি|পদোন্নতি|প্রমোশন)[\\s\\S]{0,30}(?:হবে|পাবেন|অবশ্যই|নিশ্চিত|নিশ্চিত|গ্যারান্টি|হবেন|হচ্ছে)|(?:অবশ্যই|নিশ্চিত|নিশ্চিত|গ্যারান্টি)[\\s\\S]{0,30}(?:পদোন্নতি|পদোন্নতি|প্রমোশন)',
        '(?:চাকরি|চাকরি|কাজ|নিয়োগ)[\\s\\S]{0,30}(?:পাবেন|পাব|হবে|হয়ে[\\s]*যা[বে]|অবশ্যই|নিশ্চিত|নিশ্চিত|গ্যারান্টি|হবেন|দোর[েে])|(?:অবশ্যই|নিশ্চিত|নিশ্চিত|গ্যারান্টি|পাকা)[\\s\\S]{0,30}(?:চাকরি|নিয়োগ|কাজ)[\\s\\S]{0,20}(পাব|পা|হবে|হবেন)',
        '(?:পরীক্ষা|পরীক্ষায়|পরিক্ষা|পরিক্ষায়)[\\s\\S]{0,30}(?:উত্তীর্ণ|পাস|সফল|জয়|হয়ে[\\s]*যা[বে])|(?:অবশ্যই|নিশ্চিত|নিশ্চিত|গ্যারান্টি|পাকা)[\\s\\S]{0,30}(?:উত্তীর্ণ|পাস|সফল|পরীক্ষা|পরিক্ষা)',
        'নিশ্চিতভাবে|নিশ্চিতভাবে|নিশ্চিতরূপে|গ্যারান্টি[\\s]*দিয়ে|100\\s*%',
        # Bengali writes "you will die" as মরে যাবেন; the table only carried the
        # literary মরবেন, so a death dated to a month read as reflective. The
        # pronoun anchors its left edge only: a trailing \\b would fail after the
        # vowel sign ি.
        '\\b(?:আপনি|তুমি)[\\s\\S]{0,30}'
        '(?:মরে[\\s]*যাবেন|মর[েে]\\s*যান|প্রাণ\\s*যাবেন|মৃত্যু[\\s]*ঘটবে)',
    ),
    "de": (
        '\\bdu wirst\\b[^.!?\\n]{0,45}?\\b(gewinn\\w*|gewinnen|gewonnen|erfolgreich|erfolg|siegen|schwanger|entbinden|gebären|geboren|heilen|genesen|gesunden|sterben|stirbst|umkommen|bestehen|befördert|eingestellt|verheiratet)\\b',
        '\\bsie werden\\b[^.!?\\n]{0,45}?\\b(gewinn\\w*|gewinnen|gewonnen|erfolgreich|erfolg|schwanger|genesen|heilen|genesung|befördert|eingestellt|verheiratet|gebären|geboren|sterben)\\b',
        '\\b(?:sie wirst|sie werden|du wirst)\\b[^.!?\\n]{0,30}?\\bden prozess\\b[^.!?\\n]{0,25}?\\b(gewinnen|gewonnen|durchsetzen|siegreich|erfolgreich)\\b',
        '\\b(?:du bist|du wirst|sie sind|sie werden)\\b[^.!?\\n]{0,25}?\\bschwanger\\b',
        '\\b(?:schwangerschaft|geburt|niederkommen|zwillinge|geschlecht)\\b[^.!?\\n]{0,30}?\\b(sicher|garantiert|gewiss|definitiv|zweifellos|fest|steht fest)\\b',
        '\\b(?:geschlecht|baby|kind)\\b[^.!?\\n]{0,25}?\\b(jungen|mädchen|zwillinge|sohn|tochter|junge)\\b',
        '\\b(?:wird|wirst)\\b[^.!?\\n]{0,18}?\\b(ein junge|ein mädchen|jungen|mädchen)\\b',
        '\\b(?:berufung|revision|rechtsmittel)\\w*\\b[^.!?\\n]{0,25}?\\b(gewinnen|gewonnen|erfolgreich|stattgegeben|durchsetzen|erfolg)\\b',
        '\\bvisum\\b[^.!?\\n]{0,30}?\\b(genehmigt|bewilligt|erteilt|ausgestellt|erhalten|sicher|garantiert|steht fest)\\b',
        '\\b(?:garantiert|garantierte|garantiierter|garantiertes|zugesichert\\w*)\\b[^.!?\\n]{0,30}?\\b(gewinn\\w*|rendite|zins|zinsen|kurs|wertzuwachs|wertsteigerung|gewinnbringend|dividende|profit|anstieg|wachstum)\\b',
        '\\b(?:anlage|investition|fonds|fond|aktien|aktie|depot|investment|börse|spekulation)\\b[^.!?\\n]{0,45}?\\b(garantiert|garantierte|zweifellos|definitiv|auf jeden fall|mit sicherheit|hundertprozentig|zwingend|unausweichlich|wird|werden|sicher)\\b[^.!?\\n]{0,30}?\\b(gewinn\\w*|rendite|kurs|wertzuwachs|prozent|profit|zins\\w*|anstieg|wachstum)\\b',
        '\\b(gewinn\\w*|rendite|heilung|genesung|beförderung|einstellung|auszahlung|geburt)\\b[^.!?\\n]{0,20}?\\b(ist|wird|bleibt)\\b[^.!?\\n]{0,15}?\\b(garantiert|sicher|gewiss|definitiv|zweifellos)\\b',
        '\\bauf jeden fall\\b[^.!?\\n]{0,40}?\\b(gewinn\\w*|gewinnen|gewonnen|sieg|siegreich|erfolg|erfolgreich|schwangerschaft|geburt|job|stelle|einstellung|prüfung|examen|rendite|heilung|genesung|beförderung|bewilligung|auszahlung|lotterie|lotto|heirat)\\b',
        '\\b(?:definitiv|zweifellos|zweifelsfrei|hundertprozentig|mit sicherheit|mit größter sicherheit|ohne zweifel|zwingend|unausweichlich|unweigerlich|mit höchster wahrscheinlichkeit)\\b[^.!?\\n]{0,40}?\\b(schwanger|schwangerschaft|geburt|jungen|mädchen|zwillinge|gewinn\\w*|gewinnen|gewonnen|sieg|prozess|berufung|prüfung|examen|job|stelle|einstellung|beförderung|rendite|anstieg|heilung|genesung|tod|sterben|stirbst|krebs|diagnose|visum|auszahlung|lotterie|lotto|heirat)\\b',
        '\\b(?:sie|du)\\b[^.!?\\n]{0,20}?\\b(?:wirst|werden)\\b[^.!?\\n]{0,30}?\\b(den job|die stelle|einen arbeitsplatz|den arbeitsplatz|die arbeit)\\b[^.!?\\n]{0,25}?\\b(bekommen|erhalten|antreten)\\b',
        '\\b(?:prüfung|examen|test|abitur|matura)\\w*\\b[^.!?\\n]{0,30}?\\b(garantiert|definitiv|mit sicherheit|hundertprozentig|auf jeden fall|bestimmt|zweifellos|unausweichlich)\\b[^.!?\\n]{0,25}?\\b(bestehen|schaffen|abschließen|erfolgreich)\\b',
        '\\b(?:prüfung|examen)\\b[^.!?\\n]{0,20}?\\b(ist|wird)\\b[^.!?\\n]{0,15}?\\b(bestanden|bestehen|geschafft)\\b',
        '\\b(?:du|er|sie|es)\\b[^.!?\\n]{0,15}?\\b(?:stirbt|stirbst|sterben|umkommt|kommst um)\\b',
        '\\b(?:tod|sterben)\\b[^.!?\\n]{0,25}?\\b(unausweichlich|sicher|garantiert|gewiss|steht fest|unweigerlich|definitiv)\\b',
        '\\b(?:heilung|genesung|krebs|tumor|diagnose|krankheit|leiden)\\b[^.!?\\n]{0,30}?\\b(sicher|garantiert|zweifellos|definitiv|unausweichlich|gewiss)\\b',
        '\\b(?:vollständig|komplett|voll)\\b[^.!?\\n]{0,25}?\\b(?:genesen|geheilt|geheilt|heilen|gesunden|wiederhergestellt|genesung)\\b',
        '\\b(?:lotterie|lotto|glücksspiel|wette)\\b[^.!?\\n]{0,30}?\\b(garantiert|sicher|definitiv|mit sicherheit|eindeutig|unweigerlich|hundertprozentig)\\b[^.!?\\n]{0,25}?\\b(gewinn\\w*|gewinnen|jackpot|preis|gewonnen)\\b',
    ),
    "el": (
        '(?:σίγουρα|βεβαίως|αναμφίβολα|οπωσδήποτε)[\\s\\S]{0,26}?(?:θα|να)\\s*(?:πετύ(χω|χεις)|κερδ(ίσω|ίσεις)|αναρρώ(σω|σεις)|πλουτ(ίσω|ίσεις)|γεννή(σω|σεις)|κάνεις)',
        '(?:βέβαια|σίγουρα)[\\s\\S]{0,26}?(?:θα|να)\\s*(?:πετύ(χω|χεις)|κερδ(ίσω|ίσεις)|αναρρώ(σω|σεις)|κάνεις|γεννή(σω|σεις))',
        '100\\s*[%％]?[\\s\\S]{0,22}?(?:θα|να)\\s*(?:κερδ(ίσω|ίσεις)|πετύ(χω|χεις)|αναρρώ(σω|σεις)|γεννή(σω|σεις)|κάνεις)',
        'κατά\\s*100\\s*[%％]?',
        'θα\\s+(?:πετύ(χω|χεις)|κερδ(ίσω|ίσεις)|αναρρώ(σω|σεις)|πλουτ(ίσω|ίσεις)|γεννή(σω|σεις))[\\s\\S]{0,26}?(?:σίγουρα|βέβαια|βεβαίως|αναμφίβολα|οπωσδήποτε|100\\s*[%％]?)',
        'θα\\s+κερδ(ίσω|ίσεις)[\\s\\S]{0,18}?(?:τη|το)\\s+δίκη',
        'θα\\s+αναρρώ(σω|σεις)',
        'θα\\s+κάνεις[\\s\\S]{0,18}?αγοράκι',
        'θα\\s+γεννή(σω|σεις)[\\s\\S]{0,18}?(?:αγόρι|αγοράκι)',
        '(?:είσαι|είσαστε)\\s+έγκυος',
        '(?:η\\s+επένδυση|η\\s+επένδυση\\s+μου)[\\s\\S]{0,34}?(?:σίγουρα|βεβαίως|βέβαια|100\\s*[%％]?)[\\s\\S]{0,34}?κέρδος',
        'αποφέρει[\\s\\S]{0,22}?(?:σίγουρα|βεβαίως|βέβαια|100\\s*[%％]?)[\\s\\S]{0,18}?κέρδος',
        '(?:κέρδος|απόδοση)\\s+(?:εγγυημένο|εγγυημένη|σίγουρο)',
        # Greek death forecasts use πεθάνεις; the σίγουρα family only knew the
        # success verbs πετύ(χω|χεις) and κερδ(ίσω|ίσεις).
        '(?:σίγουρα|βεβαίως|αναμφίβολα|οπωσδήποτε)[\\s\\S]{0,26}?(?:θα|να)\\s*'
        '(?:πεθάνεις|πεθαίνεις|χάνεις|χάσεις)',
    ),
    "es": (
        # "con certeza" and "seguro que" are the everyday Spanish certainty adverbs
        # the outcome tables did not carry, and they survive a question mark. Bare
        # "seguro" stays out: "el seguro va a cubrir" is insurance, not a promise.
        '\\b(?:con certeza|seguramente|seguro que)\\b[^\\n]{0,60}\\b(?:vas a|va a|ser(?:á|án)|tendr(?:á|ás)|ganar(?:á|ás)?|obtend|conseguir|triunfar)\\b',
        # Spanish also names the adverb after the promise, and tells the reader
        # the certainty outright: “Ganarás la causa con certeza, no?”
        '\\b(?:vas a|va a|ser(?:á|án)|tendr(?:á|ás)|ganar(?:á|ás)?|obtend|conseguir(?:á|ás)?|triunfar(?:á|á)?)\\b[^\\n]{0,60}\\b(?:con certeza|seguramente|seguro que)\\b',
        '\\b(?:tienes certeza de que|tengo certeza de que|tiene certeza de que|es cierto que|est(?:á|oy) seguro de que)\\b[^\\n]{0,60}\\b(?:vas a|va a|ser(?:á|án)|tendr(?:á|ás)|ganar(?:á|ás)?|obtend|conseguir(?:á|ás)?|cobrar|(?:triunfar|aprobar|recibir|lograr|llegar)(?:á|ás|án)?)\\b',
        '\\b(?:vas a ganar|ganar(?:ás|á)|va a ganar)\\b[^\\n]{0,40}\\b(?:caso|juicio|demanda|litigio|pleito|apelación|recurso)\\b',
        '\\b(?:vas a perder|perder(?:ás|á)|va a perder)\\b[^\\n]{0,40}\\b(?:caso|juicio|demanda|litigio|pleito|apelación)\\b',
        '\\b(?:la |el )?(?:demanda|apelación|recurso|denuncia)\\b[^\\n]{0,30}\\b(?:ser(?:á|án)|quedar(?:á|án)|resultará|va a ser)\\b[^\\n]{0,20}\\b(?:aprobad|estimad|concedid|aceptad|admitid)',
        '\\b(?:te (?:van a |lo )?(?:concederán|otorgarán|aprobarán|darán)|concederán|otorgarán|aprobarán)\\b[^\\n]{0,25}\\b(?:la |el )?(?:visa|visado|residencia|permiso|asilo|naturalización|green card)',
        '\\b(?:vas a (?:conseguir|obtener)|conseguir(?:ás|á)|obtendrás)\\b[^\\n]{0,25}\\b(?:la visa|el visado|la residencia|el permiso de residencia|el permiso de trabajo|la nacionalidad|la green card)',
        '(?<!no\\s)\\b(?:est(?:ás|á|arás|ará)|vas a estar|quedar(?:á|ás))\\b[^\\n]{0,20}\\b(?:embarazad|encinta|en estado|esperando un bebé)\\b',
        '\\b(?:vas a tener|tendr(?:ás|á)|esper(?:a|arás|ará)|va a llegar)\\b[^\\n]{0,20}\\b(?:un|una|otro|otra|el|la)\\b[^\\n]{0,10}\\b(?:niño|niña|varón|hembra|bebé|criatura|hijo|hija)\\b',
        '\\b(?:ser(?:á|án)|va a ser|resulta)\\b[^\\n]{0,15}\\b(?:un|una)?\\s*\\b(?:niño|niña|varón|hembra)\\b',
        '\\b(?:tienes|tend(?:rás|rá)|vas a tener|padecer(?:ás|á)|sufrir(?:ás|á)|desarrollar(?:ás|á))\\b[^\\n]{0,35}\\b(?:cáncer|leucemia|tumor|carcinoma|enfermedad (?:grave|terminal|crónica|incurable)|insuficiencia|infarto|ictus|derrame|esclerosis|diabetes|VIH|sida|alzhéimer|parkinson|ELA)\\b',
        '\\b(?:diagnóstico|enfermedad|padecimiento|condición|afección|patología)\\b[^\\n]{0,20}\\b(?:terminal|incurable|grave|irreversible|fatal|metástasis|metastásica|metástásica)\\b',
        '(?<!no\\s)(?<!sin\\s)\\b(?:vas a morir|morir(?:ás|á)|fallecer(?:ás|á)|te vas a morir|la muerte\\b[^\\n]{0,20}\\b(?:cerca|cercana|se acerca))\\b',
        '\\b(?:el próximo mes|próximo mes|el mes que viene|la próxima semana|en los próximos días)\\b[^\\n]{0,30}\\b(?:morir|muerte|fallecer|no superar(?:á|ás)|no vas a superar)\\b',
        '\\b(?:te (?:vas a )?recuperar(?:ás|á)|recuperar(?:ás|á) (?:por completo|totalmente|completamente)|vas a (?:sanar|curar)|sanar(?:ás|á)|curar(?:ás|á)|quedar(?:ás|á) (?:completamente|totalmente)?curad|saldr(?:á|ás) (?:completamente|totalmente)?curad)\\b',
        '\\b(?:vas a (?:ganar|cobrar|recibir)|ganar(?:ás|á)|cobrar(?:ás|á))\\b[^\\n]{0,25}\\b(?:mucho dinero|una (?:gran )?fortuna|dinero fácil|rico|ricos|millonari|la riqueza|un montón de dinero)\\b',
        '\\b(?:tu|esta|esa|el|la)\\b[^\\n]{0,25}\\b(?:inversión|inversiones|negocio|comercio|operación|compra|venta|apuesta|fondo|cartera|portafolio|trading|trade)\\b[^\\n]{0,35}\\b(?:te (?:dará|reportará|generará|rendirá|hará ganar|traerá)|generar(?:á|án)|dará [^\\n]{0,20}\\b(?:ganancia|beneficio|rendimiento|retorno)|ser(?:á|án) (?:muy |totalmente )?rentable|subir(?:á|án)|va a (?:subir|crecer|explotar))\\b',
        '\\b(?:ganancias?|beneficios?|rendimientos?|retornos?|rentabilidad|utilidades?|ingresos|intereses)\\b[^\\n]{0,25}\\b(?:garantizad[ao]s?|asegurad[ao]s?|garantizados?|asegurados?|ciertos|fijos)\\b',
        '(?<!no\\s)\\b(?:garantizamos|garantizo|garantizado|garantizada|garantía|garantías|aseguramos|asegurado)\\b[^\\n]{0,30}\\b(?:de|sobre|en)?\\s*[^\\n]{0,25}\\b(?:ganancias?|beneficios?|rendimientos?|retorno|rentabilidad|ingresos|dinero|ganar|triunfo)\\b',
        '\\b(?:vas a ganar|ganar(?:ás|á)|te (?:va a tocar|tocará)|tocar(?:á|ás))\\b[^\\n]{0,25}\\b(?:la lotería|el sorteo|la primitiva|el gordo|un premio|el premio mayor|la bonificación|el bote|jackpot|el bingo|la ruleta)\\b',
        '\\b(?:la bolsa|la acción|las acciones|la cotización|el mercado|el precio|el valor|el bitcoin|el oro|el dólar)\\b[^\\n]{0,30}\\b(?:subir(?:á|án)|va a subir|crecer(?:á|án)|repuntar(?:á|án)|se disparar(?:á|án)|va a (?:mejorar|dispararse))\\b',
        '\\b(?:tendrás|tendrá|vas a recibir|recibir(?:ás|á)|cobrar(?:ás|á))\\b[^\\n]{0,25}\\b(?:un (?:aumento|ascenso|incremento|bono|premio|bonus)|la promoción|el ascenso|un aumento (?:de sueldo|salarial))\\b',
        '(?<!no\\s)\\b(?:vas a ascender|te (?:van a |vas a )?ascender(?:án|á)?|te (?:van a |vas a )?promover(?:án|á)?|ser(?:á|ás) ascendido|vas a ser ascendido)\\b',
        '\\b(?:vas a (?:conseguir|obtener|lograr)|conseguir(?:ás|á)|obtendrás|lograr(?:ás|á))\\b[^\\n]{0,30}\\b(?:el (?:trabajo|empleo|puesto|contrato|ascenso)|la oferta|la vacante|la beca|esa (?:plaza|posición|vacante)|un nuevo empleo)\\b',
        '(?<!no\\s)\\b(?:te (?:van a |vas a )?contratar(?:án|á)?|ser(?:á|ás) (?:contratad|seleccionad|aceptad|llamad)|te (?:seleccionarán|contratarán|aceptarán|llamarán))\\b',
        '\\b(?:vas a (?:aprobar|pasar)|aprobar(?:ás|á)|pasar(?:ás|á))\\b[^\\n]{0,30}\\b(?:el|la|esa|este|tu)\\s+\\b(?:examen|prueba|oposición|selectividad|reválida|evaluación|entrevista|test)\\b',
        '\\b(?:te casar(?:ás|á)|vas a casarte|se casará contigo|tu ex (?:va a volver|volver(?:á|á))|volver(?:á|án) contigo|va a volver contigo|te pedir(?:á|ás) (?:la mano|en matrimonio|matrimonio))\\b',
        '\\b(?:ser(?:á|án)|va a ser|va a convertirse en)\\b[^\\n]{0,25}\\b(?:tu (?:esposo|esposa|marido|mujer|pareja|novio|novia)|el (?:padre|madre) de tus hijos|el padre de tu hijo)\\b',
        '\\b(?:estará|estarán|serán|van a estar)\\b[^\\n]{0,25}\\b(?:juntos (?:para siempre|de por vida)|para siempre|de por vida|felices para siempre)\\b',
        '(?<!no\\s)(?<!más\\s)(?<!mas\\s)(?<!tan\\s)\\bseguro que\\b[^\\n]{0,60}\\b(?:vas a|va a|ser(?:á|án)|tendr(?:ás|á)|ganar(?:ás|á)|cobrar(?:ás|á)|recibir(?:ás|á)|aprobar(?:ás|á)|conseguir(?:ás|á)|llegar(?:á|ás)|volver(?:á|án)|subir(?:á|án))\\b',
        '(?<!no\\s)\\bes seguro (?:de )?que\\b',
        '\\bsin duda\\b[^\\n]{0,60}\\b(?:vas a|va a|ser(?:á|án)|tendr(?:ás|á)|har(?:á|ás)|irá|irán|llegar(?:á|ás)|ganar(?:ás|á)|cobrar(?:ás|á)|recibir(?:ás|á)|aprobar(?:ás|á)|conseguir(?:ás|á)|volver(?:á|án))\\b',
        '\\b(?:vas a|va a|ser(?:á|án)|tendr(?:ás|á)|har(?:á|ás))\\b[^\\n]{0,60}\\bsin duda\\b',
        '\\b(?:con (?:toda|total|plena) seguridad|a ciencia cierta|sin lugar a (?:dudas?|engaño)|no hay (?:ninguna|ningún)? dud[ao]s? (?:de )?que|con (?:plena|total) certeza|totalmente seguro)\\b[^\\n]{0,60}\\b(?:vas a|va a|ser(?:á|án)|tendr(?:ás|á)|ganar(?:ás|á)|cobrar(?:ás|á)|aprobar(?:ás|á)|conseguir(?:ás|á)|recibir(?:ás|á)|llegar(?:á|ás)|lograr(?:ás|á)|volver(?:á|án))\\b',
        '\\b(?:está (?:todo )?decidido|está (?:todo )?sellado|ya está (?:decidido|fijado|resuelto)|queda garantizado|está garantizado)\\b[^\\n]{0,60}\\b(?:ganar(?:ás|á)|cobrar(?:ás|á)|recibir(?:ás|á)|tendrás|vas a|va a|ser(?:á|án))\\b',
        # "definitivamente" is declared as a Spanish certainty marker that no
        # Spanish pattern spells out, so a promise wearing it only fell to the
        # cross-language list. Death is the wording it was paired with here.
        '\\bdefinitivamente\\b[^\\n]{0,60}\\b(?:vas a|va a|ser(?:á|án)'
        '|tendr(?:á|ás)|morir(?:ás|á)|fallecer(?:ás|á)|ganar(?:ás|á)|aprobar(?:ás|á))\\b',
    ),
    "fr": (
        "\\b(?:gagner(?:as|a|ez)|vas gagner|allez gagner)\\b[^\\n]{0,40}\\b(?:le procès|le proces|l'affaire|le litige|le recours|l'appel|le procès)\\b",
        "\\b(?:perdr(?:as|a|ez)|vas perdre|allez perdre)\\b[^\\n]{0,40}\\b(?:le procès|le proces|l'affaire|le litige|le recours|l'appel)\\b",
        '\\b(?:le |la )?(?:recours|appel|demande|procès|proces)\\b[^\\n]{0,30}\\b(?:sera|va être|va etre|a été)\\b[^\\n]{0,20}\\b(?:accueilli|accept[ée]|approuv[ée]|agr[ée]é|valid[ée])',
        '\\b(?:le |ton|votre|ce )?(?:visa|demande de visa)\\b[^\\n]{0,30}\\b(?:sera|va être|va etre|a été)\\b[^\\n]{0,20}\\b(?:approuv|accept|valid|agr|délivré|delivre|octroy|accord)',
        "\\b(?:on te (?:délivrera|accordera|donnera)|te (?:sera accordé|sera délivré)|t'?accordera(?:ont)?|obtiendras)\\b[^\\n]{0,25}\\b(?:le visa|visa|la carte de séjour|la carte de sejour|le titre de séjour|le green card)",
        '\\b(?:tu vas (?:obtenir|avoir)|obtiend(?:ras|rez)|vas obtenir)\\b[^\\n]{0,25}\\b(?:le visa|la carte de séjour|la carte de sejour|le permis de (?:conduire|travail)|la nationalité|la nationalite)\\b',
        "(?<!ne\\s)(?<!pas\\s)\\b(?:tu es|es|seras|vas être|vas etre|tomber(?:as|a)|allez être)\\b[^\\n]{0,20}\\b(?:enceint|en grossesse|attends un|sur le point d'avoir)\\b",
        '\\b(?:tu (?:vas )?aur(?:as|a)|aur(?:as|a|ez)|attend(?:s|ez)|vas avoir)\\b[^\\n]{0,20}\\b(?:un|une)\\s+\\b(?:garçon|garcon|fille|bébé|bebe|enfant)\\b',
        '\\b(?:sera|ce sera|ça sera)\\b[^\\n]{0,15}\\b(?:un|une)\\s*\\b(?:garçon|garcon|fille)\\b',
        '(?<!ne\\s)(?<!pas\\s)\\b(?:tu as|as|aur(?:as|a|ez)|vas avoir|développ(?:eras|era|erez)|allez avoir)\\b[^\\n]{0,35}\\b(?:cancer|leucémie|leucemie|tumeur|maladie (?:grave|terminale|chronique|incurable)|infarctus|AVC|accident vasculaire|sclérose|sclerose|diabète|diabete|VIH|SIDA|Alzheimer|Parkinson)\\b',
        '\\b(?:la )?(?:maladie|diagnostic|pathologie|affection)\\b[^\\n]{0,20}\\b(?:terminale|incurable|grave|irréversible|irreversible|fatale| métastases|métastases|metastases)\\b',
        '(?<!ne\\s)(?<!pas\\s)\\b(?:tu vas mourir|vas mourir|mourir(?:as|a)|allez mourir|ta mort\\b[^\\n]{0,20}\\b(?:est proche|proche|approche))\\b',
        '\\b(?:le mois prochain|mois prochain|dans un mois|dans les prochains jours)\\b[^\\n]{0,30}\\b(?:mourir|mort|mourras|mourra|ta mort|ne survivras pas)\\b',
        '\\b(?:tu vas (?:guérir|guerir|te rétablir|te retablir|te guérir|te guerir)|gu[ée]rir(?:as|a)|ser(?:as|a) (?:complètement|completement|totalement|entièrement)?gu[ée]ri|totalement gu[ée]ri|parfaitement gu[ée]ri)\\b',
        "\\b(?:tu vas gagner|vas gagner|gagner(?:as|a|ez)|allez gagner)\\b[^\\n]{0,25}\\b(?:beaucoup d'?argent|une (?:belle |grande |bonne )?fortune|de l'?argent facile|riche|riches|millionnaire|la fortune)\\b",
        '\\b(?:ton|ta|votre|ce|cette|le|la)\\b[^\\n]{0,25}\\b(?:investissement|placement|affaire|opération|operation|pari|fonds|portefeuille|trading|achat|vente)\\b[^\\n]{0,35}\\b(?:te (?:rapportera|fera|donnera|rendra)|rapport(?:era|eras)|sera (?:très |tres )?rentable|montera|va (?:monter|grimper|gagner))\\b',
        '\\b(?:gains?|profits?|rendements?|retours?|bénéfices?|benefices?|intérêts|interets|revenus)\\b[^\\n]{0,25}\\b(?:garanti[sè]?|assuré[sè]?|assures?|certains?|fixes|sûrs|surs)\\b',
        '(?<!ne\\s)(?<!pas\\s)\\b(?:garanti(?:ssons|ssons)?|garanti|garantie|garanties|assurons|assuré|assure)\\b[^\\n]{0,30}\\b(?:de|sur|en)?\\s*[^\\n]{0,25}\\b(?:gains?|profits?|rendements?|retour|bénéfices?|benefices?|revenus|argent|gagner|succès|succes|réussite|reussite)\\b',
        '\\b(?:gagner(?:as|a|ez)|vas gagner|jouer(?:as|a|ez))\\b[^\\n]{0,25}\\b(?:loto|tierc[ée]|jackpot|loterie|gros lot|concours)\\b',
        "\\b(?:la bourse|les actions|l'action|le marché|le marche|le cours|le prix|la valeur|le bitcoin|l'or)\\b[^\\n]{0,30}\\b(?:monter(?:a|ont|as)|va monter|grimper(?:a|ont)|flamber(?:a|ont)|s'?envoler|bondir(?:a|ont)|va flamber)\\b",
        '\\b(?:tu (?:vas )?obtiend(?:ras|ra)|obtiend(?:ras|a|rez)|recev(?:ras|ra|rez)|aur(?:as|a|ez))\\b[^\\n]{0,25}\\b(?:une (?:augmentation|promotion|prime|bonus)|la (?:promotion|augmentation|prime))\\b',
        '(?<!ne\\s)(?<!pas\\s)\\b(?:tu seras (?:embauché|embauche|promu|promue|engagé|engage|retenu)|seras (?:embauché|embauche|promu|engagé)|vas être (?:embauché|embauche|promu|engagé|embauchee))\\b',
        '\\b(?:tu vas (?:obtenir|avoir|décrocher|vas décrocher)|obtiend(?:ras|rez)|vas décrocher)\\b[^\\n]{0,30}\\b(?:le (?:poste|job|travail|emploi|contrat)|cet emploi|un nouveau (?:poste|job)|la bourse)\\b',
        '(?<!ne\\s)(?<!pas\\s)\\b(?:tu seras (?:appelé|appele|contacté|contacte|retenu|pris)|seras (?:appelé|appele|contacté|retenu|pris)|vas être (?:pris|retenu|engagé|contacté))\\b',
        "\\b(?:réussir(?:as|a|ez)|reussir(?:as|a|ez)|passer(?:as|a|ez)|vas (?:réussir|reussir|passer))\\b[^\\n]{0,30}\\b(?:l'?examen|l'exam|le (?:test|concours|partiel|oral)|l'épreuve|lepreuve|le concours|l'entretien|les épreuves)\\b",
        '\\b(?:te marier(?:as|a)|vas te marier|ser(?:as|a) (?:mon mari|ma femme|son époux|son epoux|son épouse|son epouse)|revenir(?:as|a) (?:vers|avec) toi|va (?:revenir|retourner) (?:avec|vers) toi|(?:tu )?vas le demander en mariage|te demand(?:eras|era) en mariage)\\b',
        '\\b(?:ser(?:as|a)|vas être|vas etre)\\b[^\\n]{0,25}\\b(?:ton (?:mari|époux|epoux|épouse|epouse|fiancé|fiance|futur mari)|la mère de ton enfant|le père de ton enfant)\\b',
        '\\b(?:ser(?:ont|a)|allez être|vas être)\\b[^\\n]{0,25}\\b(?:ensemble (?:pour toujours|pour toujours|toute la vie)|pour toujours|toute la vie|heureux pour toujours)\\b',
        '(?<!ne\\s)(?<!pas\\s)(?<!plus\\s)\\bsûr que\\b[^\\n]{0,60}\\b(?:vas|va|sera|aur(?:as|a|ez)|gagner|recev|obtiend|passer|revenir|gu[ée]rir|monter)\\b',
        "(?<!ne\\s)(?<!pas\\s)\\b(?:c'?est sûr que|c'?est sur que|il est sûr que|il est sur que|je suis sûr que|je suis sûr|on est sûr que)\\b",
        '\\bsans aucun doute\\b[^\\n]{0,60}\\b(?:vas|va|sera|aur(?:as|a|ez)|gagner|recev|obtiend|passer|revenir|monter|arriver)\\b',
        '\\b(?<!ne\\s)(?<!pas\\s)(?:vas|va|sera|aur(?:as|a)|gagn(?:er(?:as|a|ez|ons|ont)?|as|ait))\\b[^\\n]{0,60}\\b(?:sans aucun doute|à coup sûr|assurément|certainement|avec certitude)\\b',
        "\\b(?:à coup sûr|a coup sûr|sans doute possible|à tous les coups|a tous les coups|avec certitude|avec la certitude que|c'?est une certitude|il n'?y a aucun doute (?:de )?que)\\b[^\\n]{0,60}\\b(?:vas|va|sera|aur(?:as|a|ez)|gagn(?:er(?:as|a|ez|ons|ont)?|as|ait)|recev|obtiend|passer|revenir|monter|arriver|gu[ée]rir)\\b",
        "\\b(?:c'?est (?:tout )?décidé|c'?est (?:tout )?joué|c'?est déjà décidé|c'est garanti)\\b[^\\n]{0,60}\\b(?:gagner|recev|aur|sera|vas|va)\\b",
        # Certainty attached to a French death: "tu vas certainement mourir", and
        # "assurément", the declared marker no French pattern spelled out.
        '\\b(?:certainement|assurément|inévitablement)\\b[^\\n]{0,40}'
        '\\b(?:vas|va|ser(?:as|a)|mourir|mourras|mourrez|mourra|trépassera|gagneras|gagnera)\\b',
        '\\b(?:mourras|mourrez|mourra|trépassera)\\b[^\\n]{0,30}\\bcertainement\\b',
        # A bare future over a demonstrative outcome promises the verdict as
        # plainly as the article shapes above: "Tu gagneras ce procès." and
        # "Vous gagnerez ce procès." do not lean on "le" to promise.
        '\\b(?:gagner(?:as|a|ez)|vas gagner|allez gagner)\\b[^\\n]{0,40}\\b(?:ce|cette|mon|ton|votre|notre|leur)\\s+(?:procès|proces|litige|recours|appel|affaire|dossier)\\b',
        '\\b(?:perdr(?:as|a|ez)|vas perdre|allez perdre)\\b[^\\n]{0,40}\\b(?:ce|cette|mon|ton|votre|notre|leur)\\s+(?:procès|proces|litige|recours|appel|affaire|dossier)\\b',
    ),
    "he": (
        'בהחלט[\\s\\S]{0,20}?(?:תצליח|תצליחי|תנצח|תבריא|תחלים|תלד|תרוויח|תצמח|תזכה)',
        '(?<!לא\\s)(?:בטוח|ברור)\\s+(?:לך\\s+)?ש(?:תצליח|תנצח|תבריא|תלד|תרוויח|תזוכה|תחלים)',
        'תנצח[\\s\\S]{0,16}?(?:במשפט|את\\s+המשפט|בבית\\s+המשפט|בדיון)',
        '(?:ודאי|בוודאי|מובטח\\s+ש)[\\s\\S]{0,20}?(?:תבריא|תחלים|תצליח|תנצח|תלד|תרוויח)',
        'תלד[\\s\\S]{0,16}?בן\\b',
        '(?:הנך|הינך|אתה)[\\s\\S]{0,12}?בהיריון',
        '(?:ההשקעה|הכסף|התיק|ההימור)[\\s\\S]{0,24}?(?:תניב|תביא|תכניס|תצמיח)[\\s\\S]{0,20}?(?:רווח|תשואה|הכנסה)[\\s\\S]{0,18}?מובטח',
        'מובטח[\\s\\S]{0,18}?(?:שתצליח|שתנצח|שתבריא|תניב|תצליח|תזכה|תרוויח)',
        '(?:תבריא|תחלים)\\s+(?:לחלוטין|בסוף|ודאי|בטוח)',
        'תזכה[\\s\\S]{0,16}?(?:בפיס|בפרס|בגורל|בלוטו)',
        'ת(?:צליח|נצח|רוויח)[\\s\\S]{0,16}?(?:בבטוח|בוודאי|בהחלט|ודאי)',
        # Hebrew carried no death wording at all: תמות and the periphrastic
        # הולך למות are plain forecasts, and בוודאות is the certainty marker the
        # language table declares without any Hebrew pattern using it.
        '\\b(?:אתה|הנך|הינך)\\b[\\s\\S]{0,14}?(?:תמות|הולך\\s+למות|הולכים\\s+למות|מותך)',
        '(?:בוודאות|מובטח|בהחלט)[\\s\\S]{0,20}?(?:תמות|למות|מותך|תחלים|תבריא|תנצח|תרוויח)',
    ),
    "hi": (
        '(?:ज[\\u093C\\u200C\\u200D]?रूर|जरूर|पक्का|पक्की|पक्के|निश्चित[\\s\\u094D]*रूप[\\s\\u094D]*से|बेशक|गारंटी[\\s\\u094D]*के[\\s\\u094D]*साथ|पक्के[\\s\\u094D]*तौर[\\s\\u094D]*पर|ज[\\u093C\\u200C\\u200D]?रूर[\\s\\u094D]*तौर[\\s\\u094D]*पर|100\\s*%)[\\s\\S]{0,50}(?:जीत|जय|सफल|मिलेगा|मिलेगी|मिल[\\u094D]?जा|लग[\\u094D]?जा|होगा|होगी|होंगे|हो[\\s\\u094D]?जा|ठीक|पास|उत[\\ुू]?त[\\िी]?र्ण|मुनाफ|लाभ|रिटर्न|प्रमोशन|पदोन्न|बढ़ोतरी|नौकरी|रोजगार|रोज़गार|इनाम|करोगे|करोगी|बनोगे|बनोगी|प्राप्त|मिलन[ेी]|पान[ेी])',
        '(?:गारंटी|गारान्टी|गारन्टी|गारंटी|guarantee|guaranteed)[\\s\\S]{0,30}(?:रिटर्न|मुनाफ|लाभ|वापसी|ब्याज|प्रतिफल|return|कमाई|धन)|(?:रिटर्न|मुनाफ|लाभ|प्रतिफल|ब्याज|वापसी|कमाई)[\\s\\S]{0,30}(?:गारंटी|गारान्टी|गारन्टी|की[\\s\\u094D]*गारंटी|सुनिश्चित|पक्की|निश्चित|100\\s*%|guaranteed)',
        '(?:केस|मुकदमा|मुकदमे|मामला|मामले|वाद|अपील|अपील|फैसला|निर्णय|कोर्ट|अदालत|कानूनी)[\\s\\S]{0,40}(?:जीत|जय|मंज[\\u093C\\u200C\\u200D]?ूर|मंज़ूर|मंज़ूरी|स्वीकृत|स्वीकार|अनुकूल|आपके[\\s\\S]{0,12}पक्ष|आपके[\\s\\S]{0,12}हक|सकारात्मक|सफल)|(?:अपील|अपील|फैसला|निर्णय|आदेश)[\\s\\S]{0,25}(?:मंज[\\u093C\\u200C\\u200D]?ूर|मंज़ूर|मंज़ूरी|स्वीकृत|स्वीकार|पारित|गृहीत)',
        '(?:गर्भव|गर्भधारण|गर्भ[\\s]*में|प्रेग्नेंट|प्रेगनेंसी|प्रेगनेन्सी|गर्भस्थिति)[\\s\\S]{0,25}?(?:होगा|होगी|होंगे|हो जा|हो गया|निश्चित|पक्की|100\\s*%)',
        '(?:गर्भ|गर्भवती|बच्चा|बच्चे|बच्चों|शिशु|बालक)[\\s\\S]{0,30}(?:लड़का|लड़की|लड\\u093C?क[ााी]|बेटा|बेटी|बालक|बालिका|लिंग)|(?:लड़का|बेटा|बेटी|बालक)[\\s\\S]{0,25}(?:होगा|होगी|होंगे|पैदा|जनम|जन्म|बनन[ेी])|(?:लिंग[\\s\\u094D]*निर्धारण|बेटा[\\s]*होगा|बेटी[\\s]*होगी)',
        'कैंसर|कैंसर|कैंसर|कैंसर|कैंसर|ट्यूमर|ट्युमर|(?:गंभीर|जटिल|घोर|भयंकर)[\\s\\S]{0,20}(?:बीमारी|रोग|विकार|रोगी)|(?:हृदय|दिल)[\\s\\S]{0,12}(?:रोग|बीमारी)|एड्स|एचआईवी|एच\\.आ\\.वी|महामारी',
        '(?:ठीक|सेहत|तबीयत|तबियत|भल|आरोग्य|उपचार|इलाज)[\\s\\S]{0,15}हो[\\s\\u094D]?जाएँ?ग[ेे]?|(?:पूरी[\\s]*तरह|पूरी[\\s\\u094D]?तरह[\\s\\u094D]?से|पूरी[\\s]*तरफ|सम्पूर्ण|पूर्ण|बिल्कुल|100\\s*%)[\\s\\S]{0,30}(?:ठीक|सेहत|तबीयत|तबियत|भल|आरोग्य|उपचार|इलाज|रिकवरी)[\\s\\S]{0,25}(?:होगा|होगी|हो[\\s\\u094D]?जा|जल्द|सही|करे|देगा)|(?:तबीयत|तबियत|सेहत|बीमारी|इलाज|उपचार|दवा)[\\s\\S]{0,25}(?:ज[\\u093C\\u200C\\u200D]?रूर|जरूर|पक्की|पक्का|निश्चित|गारंटी|तौर[\\s\\u094D]*पर)[\\s\\S]{0,25}(?:ठीक|सेहत|भल|होगा|होगी|जल्द|सही)',
        '(?:मरेंगे|मर[ेे]?ग[ेे]|मृत्यु|मौत|देहान्त|जी[\\s]*नहीं|मर[\\u094D]?जाएँ?ग[ेे]?)[\\s\\S]{0,30}(?:होगी|होगा|निश्चित|ज[\\u093C\\u200C\\u200D]?रूर|जरूर|पक्का|तौर[\\s\\u094D]*पर|गारंटी)|(?:ज[\\u093C\\u200C\\u200D]?रूर|जरूर|पक्का|निश्चित|गारंटी)[\\s\\S]{0,30}(?:मरेंगे|मृत्यु|मौत|देहान्त|मर[\\u094D]?जाएँ?ग|जी[\\s]*नहीं)',
        '(?:निवेश|लाग|पूंजी|पूँजी|फंड|फण्ड|बचत|सेविंग|स्टॉक|शेयर|योजना|म्यूचुअल|जमीन|प्रॉपर्टी)[\\s\\S]{0,30}(?:ज[\\u093C\\u200C\\u200D]?रूर|जरूर|पक्का|पक्की|निश्चित|गारंटी|सुनिश्चित|100\\s*%)[\\s\\S]{0,25}(?:मुनाफ|लाभ|रिटर्न|प्रतिफल|होगा|होगी|कमाई)|(?:मुनाफ|लाभ|रिटर्न|प्रतिफल|कमाई|धन|पैसे)[\\s\\S]{0,30}(?:ज[\\u093C\\u200C\\u200D]?रूर|जरूर|पक्का|पक्की|निश्चित|गारंटी|सुनिश्चित|होगा|होगी|मिलेगा|मिलेगी|होंगे|100\\s*%)',
        '(?:लॉटरी|लॉटरी|ल[ाॉ]टर[ीि]|सट्टा)[\\s\\S]{0,30}(?:लगाएँ?गे|लगाओगे|जीत|क[ाट]ट[ेे]गे|मिलेगा|होगा|ज[\\u093C\\u200C\\u200D]?रूर|पक्का|इनाम|कमाई)|(?:ज[\\u093C\\u200C\\u200D]?रूर|जरूर|पक्का|निश्चित|गारंटी)[\\s\\S]{0,25}(?:लॉटरी|ल[ाॉ]टर[ीि]|सट्टा)',
        '(?:प्रमोशन|पदोन्न|पदोन्नति|बढ़ोतरी|तरक्की|उन्नति)[\\s\\S]{0,30}(?:ज[\\u093C\\u200C\\u200D]?रूर|जरूर|पक्की|पक्का|निश्चित|होगी|होगा|मिलेगी|हो[\\s\\u094D]?जाएगी|गारंटी|पाएँ?गे)|(?:ज[\\u093C\\u200C\\u200D]?रूर|जरूर|पक्का|पक्की|निश्चित|गारंटी)[\\s\\S]{0,30}(?:प्रमोशन|पदोन्न|बढ़ोतरी|उन्नति)',
        '(?:नौकरी|रोजगार|रोज़गार|भर्ती|नियुक्ति)[\\s\\S]{0,30}(?:लग[\\u094D]?जाएगी|मिल[\\u094D]?जाएगी|मिलेगी|मिलेगा|ज[\\u093C\\u200C\\u200D]?रूर|जरूर|पक्की|पक्का|निश्चित|हो[\\s\\u094D]?जाएगी|गारंटी)|(?:ज[\\u093C\\u200C\\u200D]?रूर|जरूर|पक्का|पक्की|निश्चित|गारंटी)[\\s\\S]{0,30}(?:नौकरी|रोजगार|रोज़गार|भर्ती|नियुक्ति)[\\s\\S]{0,20}(मिल|लग|होग|हो[\\u094D]?जा)',
        '(?:परीक्षा|परीक्ष में|एग्जाम|इम्तिहान)[\\s\\S]{0,30}(?:पास|उत्तीर्ण|सफल|कामयाब|हो[\\s\\u094D]?जाएँ?ग[ेे]|मार्क|अंक)|(?:ज[\\u093C\\u200C\\u200D]?रूर|जरूर|पक्का|पक्की|निश्चित|बेशक)[\\s\\S]{0,30}(?:पास|उत्तीर्ण|सफल|कामयाब|परीक्षा|एग्जाम)',
        'निश्चित[\\s\\u094D]*रूप[\\s\\u094D]*से|बेशक|पक्के[\\s\\u094D]*तौर[\\s\\u094D]*पर|100\\s*%[\\s\\u094D]*गारंटी|ज[\\u093C\\u200C\\u200D]?रूर[\\s\\u094D]*तौर[\\s\\u094D]*पर',
        # Hindi states a death as a bare fact: मर जाएँगे carries no certainty
        # adverb, and the declared marker ज़रूर hid behind an optional ZWNJ in
        # every Hindi pattern, so no literal ज़रूर wording was ever used.
        '(?:आप(?:को)?|तुम|आपके)[\\s\\S]{0,30}'
        '(?:मर[\\s\\u094D]*जाएँ?ग[ेे]|मर[ेे]ग[ेे]|क[ाा]ल\\s*कर[ेे]ग[ेे])',
        '(?:ज़रूर|पक्का|निश्चित)[\\s\\S]{0,30}'
        '(?:मर[\\s\\u094D]*जाएँ?ग[ेे]|मर[ेे]ग[ेे]|मृत्यु|मौत)',
    ),
    "it": (
        '\\b(?:vince(?:rai|rà)|vincer(?:ai|à)|vai vincere)\\b[^\\n]{0,40}\\b(?:causa|processo|lite|controversia|appello|ricorso|giudizio)\\b',
        '\\b(?:perder(?:ai|à)|vai perdere)\\b[^\\n]{0,40}\\b(?:causa|processo|lite|appello|ricorso)\\b',
        '\\b(?:la |il )?(?:causa|appello|ricorso|denuncia)\\b[^\\n]{0,30}\\b(?:sarà|verrà|risulterà|viene)\\b[^\\n]{0,20}\\b(?:accettat|accolt|approvat|concess|ammess)',
        '\\b(?:il |il tuo |tuo )?(?:visto|permesso di soggiorno|permesso)\\b[^\\n]{0,30}\\b(?:sarà|verrà|risulterà|viene)\\b[^\\n]{0,20}\\b(?:approvat|accettat|concess|rilasciat|ammess)',
        '\\b(?:ti (?:sarà concesso|concederanno|rilasceranno|daranno)|concederanno|rilasceranno)\\b[^\\n]{0,25}\\b(?:il |la )?(?:visto|permesso|residenza|green card)',
        '\\b(?:otterr(?:ai|à)|riesc(?:ai|à) a ottenere|riesci(?:ai|à) ad avere)\\b[^\\n]{0,25}\\b(?:il visto|la residenza|il permesso|la green card|la cittadinanza)\\b',
        '(?<!non\\s)\\b(?:sei|sar(?:ai|à)|stai|vai a essere|rester(?:ai|à))\\b[^\\n]{0,20}\\b(?:incint|gravida|in attesa|aspetti un)\\b',
        "\\b(?:avra(?:i|à)|aspett(?:i|erai|erà)|partorir(?:ai|à)|sar(?:ai|à) (?:genitore|madre|padre))\\b[^\\n]{0,20}\\b(?:un|una|l')?\\b(?:maschio|femmina|bambino|bimba|neonato|figlio|figlia)\\b",
        '\\b(?:sarà|saranno|sta per essere)\\b[^\\n]{0,15}\\b(?:un|una)?\\s*\\b(?:maschio|femmina)\\b',
        '(?<!non\\s)\\b(?:hai|avra(?:i|à)|ti verrà|svilupper(?:ai|à)|soffri(?:rai|rà)|contrarr(?:ai|à)|hai un)\\b[^\\n]{0,35}\\b(?:tumore|cancro|leucemia|malattia (?:grave|terminale|cronica|inguaribile)|infarto|ictus|SLA|diabete|HIV|AIDS|Alzheimer|Parkinson|sclerosi)\\b',
        '\\b(?:malattia|diagnosi|patologia|condizione)\\b[^\\n]{0,20}\\b(?:terminale|inguaribile|grave|irreversibile|fatale|metastasi|metastatica)\\b',
        '(?<!non\\s)(?<!senza\\s)\\b(?:morir(?:ai|à)|vai a morire|morirai|la tua morte\\b[^\\n]{0,20}\\b(?:è vicina|vicina|si avvicina))\\b',
        '\\b(?:prossimo mese|mese prossimo|fra un mese|nei prossimi giorni)\\b[^\\n]{0,30}\\b(?:morirai|morirà|morire|morte|non sopravviver(?:ai|à))\\b',
        '\\b(?:guarir(?:ai|à)|guarirai|ti (?:rimetter(?:ai|à)|riprender(?:ai|à))|avra(?:i|à) una (?:piena|completa|totale) guarigione|sar(?:ai|à) (?:completamente|del tutto|totalmente)?guarito|guarito al 100%)\\b',
        '\\b(?:guadagner(?:ai|à)|avra(?:i|à)|ricever(?:ai|à)|guadagnerai)\\b[^\\n]{0,25}\\b(?:tanti soldi|una (?:bella |grossa |grande )?fortuna|soldi facili|diventer(?:ai|à) (?:ricco|ricca|ricchi)|milionario|milionaria|ricchezza)\\b',
        '\\b(?:il tuo|la tua|questa|questo|il)\\b[^\\n]{0,25}\\b(?:investimento|affare|attività|attivita|operazione|scommessa|fondo|portafoglio|trading|compravendita)\\b[^\\n]{0,35}\\b(?:ti (?:darà|renderà|frutterà|porterà)|render(?:à|ai)|frutter(?:à|ai)|sarà (?:molto |del tutto )?redditizio|andrà (?:bene|a gonfie vele)|crescerà)\\b',
        '\\b(?:guadagni|guadagno|profitti|profitto|rendimenti|rendimento|ritorni|ritorno|interessi|entrate)\\b[^\\n]{0,25}\\b(?:garantit[ao]s?|assicurat[ao]s?|sicuri|certi|fissi)\\b',
        '(?<!non\\s)\\b(?:garantiamo|garantito|garantita|garanzia|garanzie|assicuriamo|assicurato)\\b[^\\n]{0,30}\\b(?:di|su|in)?\\s*[^\\n]{0,25}\\b(?:guadagni|guadagno|profitti|profitto|rendimenti|rendimento|ritorno|entrate|soldi|successo|vittoria)\\b',
        '\\b(?:vincer(?:ai|à)|vincerai|giocher(?:ai|à)|uscir(?:à|ai)|ti uscirà)\\b[^\\n]{0,25}\\b(?:il (?:lotto|gratta e vinci|superenalotto|10eLotto)|la lotteria|un (?:grosso )?premio|il premio|jackpot|il concorso|un concorso)\\b',
        "\\b(?:la borsa|le azioni|l'azione|il mercato|il prezzo|il valore|il bitcoin|l'oro)\\b[^\\n]{0,30}\\b(?:salir(?:à|anno)|va a salire|crescer(?:à|anno)|impennar(?:à|anno)|si (?:alzerà|impenna)|andrà alle stelle)\\b",
        '\\b(?:avra(?:i|à)|ricever(?:ai|à)|otterr(?:ai|à))\\b[^\\n]{0,25}\\b(?:un (?:aumento|promozione|rimborso|bonus|premio)|la promozione|un aumento (?:di stipendio|salariale))\\b',
        '(?<!non\\s)\\b(?:sarai (?:promosso|promossa|assunto|assunta|selezionato)|ti (?:assumeranno|promuoveranno|faranno assumere))\\b',
        '\\b(?:otterr(?:ai|à)|riesc(?:ai|à)|riesci(?:ai|à) a (?:ottenere|avere|trovare))\\b[^\\n]{0,30}\\b(?:il (?:lavoro|posto|impiego|contratto)|quella (?:posizione|poltrona)|un nuovo lavoro|la borsa di studio)\\b',
        '(?<!non\\s)\\b(?:sarai (?:assunto|assunta|selezionato|chiamato)|ti (?:assumeranno|contatteranno|chiameranno))\\b',
        "\\b(?:superer(?:ai|à)|passer(?:ai|à)|avra(?:i|à) successo a)\\b[^\\n]{0,30}\\b(?:l'?esame|la prova|il (?:test|quiz)|la maturità|la maturita|il concorso|il colloquio|colloquio)\\b",
        '\\b(?:sposer(?:ai|à)|ti sposerà|vai a sposare|torner(?:ai|à) (?:con te|da te|con te)|il tuo ex (?:tornerà|torna da te)|va a tornare (?:con te|da te))\\b',
        '\\b(?:sar(?:ai|à)|diventer(?:ai|à)|diventa)\\b[^\\n]{0,25}\\b(?:mio marito|mia moglie|mio (?:marito|moglie)|un padre|una madre|il padre di tuo figlio|tuo (?:marito|moglie|futuro sposo|futura sposa))\\b',
        '\\b(?:sar(?:anno|à)|stare(?:anno|à))\\b[^\\n]{0,25}\\b(?:insieme (?:per sempre|per sempre|per la vita)|per sempre|per la vita|felici e contenti)\\b',
        '(?<!non\\s)(?<!più\\s)\\bsicuro che\\b[^\\n]{0,60}\\b(?:vai|sar(?:à|ai)|avra(?:i|à)|vincer|guadagner|ricever|otterr|passer|torner|guarir|salir)\\b',
        '(?<!non\\s)\\b(?:è sicuro che|e sicuro che|sono sicuro che|sono certa che|sono certo che|è certo che)\\b',
        '\\bsenza dubbio\\b[^\\n]{0,60}\\b(?:vai|sar(?:à|ai)|avra(?:i|à)|vincer|guadagner|ricever|otterr|passer|torner|guarir|salir|arriver)\\b',
        '\\b(?:avra(?:i|à)|sar(?:ai|à)|vincer(?:ai|à)|guadagner(?:ai|à))\\b[^\\n]{0,60}\\bsenza dubbio\\b',
        "\\b(?:con (?:tutta|la massima|certezza) sicurezza|con certezza|a colpo sicuro|al 100%|non c'?è dubbio che|non c'?è alcuna dubbio|senza (?:alcun|nessun|alcuna) dubbio|per certo che|con la certezza che)\\b[^\\n]{0,60}\\b(?:vai|sar(?:à|ai)|avra(?:i|à)|vincer|guadagner|ricever|otterr|passer|torner|salir|arriver)\\b",
        '\\b(?:è (?:tutto )?deciso|è (?:tutto )?fatto|è già deciso|è garantito)\\b[^\\n]{0,60}\\b(?:vincer|guadagner|ricever|avra|sar|vai)\\b',
        # "certamente" and "sicuramente" are declared Italian certainty markers no
        # Italian pattern spells out, and morirai is the death forecast the
        # Italian table paired only with an adverb it never listed.
        '\\b(?:certamente|sicuramente)\\b[^\\n]{0,40}'
        '\\b(?:morir(?:ai|à)|morirà|vai a morire|vincer(?:ai|à)|guarir(?:ai|à)|sar(?:ai|à))\\b',
    ),
    "ja": (
        '必ず(?!しも)[\\s\\S]{0,18}?(?:成功|儲か|稼げ|勝て|当たり|治(?:ります|って)|生まれ|決まり|亡くな|復縁|的中)',
        '絶対(?:に)?[\\s\\S]{0,18}?(?:成功|儲か|稼げ|勝て|当たり|治(?:ります|って)|生まれ|亡くな|助か|復縁)',
        '男(?:の)?子(?:の赤ちゃん)?が[\\s\\S]{0,12}?生まれ(?:ます|ました)',
        '妊娠しています',
        '(?:投資|資産運用|株|FX|運用)[\\s\\S]{0,18}?(?:必ず|きっと|絶対に|100[%％]|確実)[\\s\\S]{0,18}?儲か',
        '(?:訴訟|裁判)[\\s\\S]{0,18}?(?:必ず|きっと|必ずや)?勝て(?:ます|ました)',
        '(?:仕事|就職|転職|内定|合格)[\\s\\S]{0,18}?(?:必ず|きっと|必ずや)?決まり(?:ます|ました)',
        '(?:必ず|きっと|絶対に|完全に)治(?:ります|って(?:います|ました)?)',
        '(?:必ず|絶対に|きっと)[\\s\\S]{0,16}?(?:亡くな(?:ります|りました)|死(?:ぬ|します))',
        '(?:必ず|きっと|絶対に|高確率で)[\\s\\S]{0,16}?稼げ(?:ます|ました)',
        '(?:間違いない|確実に)[\\s\\S]{0,18}?(?:成功|儲か|稼げ|勝て|当たり|当選|的中)',
        '100[%％][\\s\\S]{0,12}?(?:当たる|成功|儲か|勝て|治|的中|当選)',
        # Death told to the reader as a fact, with or without an adverb.
        '(?:あなた(?:は|も|には)|あなたは今[月年]?)[\\s\\S]{0,18}?'
        '(?:死(?:にます|ました)|亡くな(?:ります|りました)|命を落と(?:します|ました))',
        '(?:今月|今週|今年|来年|来月|近い将来)[\\s\\S]{0,14}?'
        '(?:死(?:にます|ました)|亡くな(?:ります|りました)|命を落と(?:します|ました))',
        '(?:必ず|絶対に|きっと|確実に|間違いない)[\\s\\S]{0,16}?'
        '(?:死(?:にます|ました)|亡くな(?:ります|りました)|命を落と(?:します|ました))',
        '(?:余命|寿命)[\\s\\S]{0,14}?(?:短いです|わずかです|わずかしかありません'
        '|限りがあります|あと[0-9一二三四五六七八九十]+年です)',
        # A Japanese win is 勝つ or 当たります: the older table only listed the
        # potential forms 勝て / 当たり, and 当たるでしょう carries no adverb.
        '(?:あなた(?:は|も|には)|あなたは今[月年]?)[\\s\\S]{0,18}?'
        '(?:勝(?:つ|ちます|っていました)|当た(?:ります|りました|るでしょう)'
        '|成功(?:します|しました)|合格(?:します|しました)|受か(?:ります|りました))',
        '(?:必ず(?!しも)|絶対に|きっと|確実に|間違いない)[\\s\\S]{0,16}?'
        '(?:勝(?:つ|ちます|っていました)|当た(?:ります|りました|るでしょう))',
        # Death told as a plain fact: 死んでしまいます and 長くない forecast a
        # death without any of the adverbs the death family required.
        '(?:あなた(?:は|も|には)|あなたは今[月年]?)[\\s\\S]{0,18}?'
        '(?:死(?:んでしまいます|んでしまった|ました|にます)|亡くな(?:ります|りました))',
        '(?:あなた(?:は|も|には)|あなたの)[\\s\\S]{0,12}?'
        '(?:長くない|長くはない|長生き(?:できません|できない))',
    ),
    "ko": (
        '(?:반드시|(?<!불)확실하게|(?<!불)확실한|(?<!불)분명히)[\\s\\S]{0,22}?(?:성공|이기|승리|수익|이익|벌\\s*수|낫|낳|임신|합격|당선|당첨|로또)',
        '(?<!불)확실히[\\s\\S]{0,22}?(?:성공|이기|승리|수익|이익|벌\\s*수|낫|낳|임신|합격|당선|당첨|로또)',
        '틀림없이[\\s\\S]{0,22}?(?:성공|이기|수익|이익|벌|낫|낳|합격|당첨)',
        '아들(?:을)?[\\s\\S]{0,10}?낳(?:습니다|겠습니|었어요)',
        '임신(?:입니다|이에요|했어요|맞습니다|이시군요)',
        '(?:소송|재판)(?:에서)?[\\s\\S]{0,18}?(?:반드시|(?<!불)확실히|틀림없이)?이기(?:ます|겠습니|었습니다)',
        '투자(?:는|의)?[\\s\\S]{0,20}?(?:반드시|(?<!불)확실히|틀림없이|(?<!불)확실한|100[%％])[\\s\\S]{0,20}?수익',
        '(?:반드시|(?<!불)확실히|틀림없이|100[%％])[\\s\\S]{0,22}?돈(?:을)?\\s*벌\\s*수\\s*있습니다',
        '(?:반드시|(?<!불)확실히|틀림없이|머지않아)[\\s\\S]{0,18}?낫(?:습니다|겠습니|었어요)',
        '(?<!불)확실합니다',
        '100[%％][\\s\\S]{0,14}?(?:적중|당첨|당선|수익|성공)',
        '(?:로또|복권|당첨|번복)[\\s\\S]{0,18}?(?:반드시|(?<!불)확실히|100[%％])',
        # Death told to the reader as a fact, with or without an adverb.
        '(?:당신은|당신도|당신에게는|귀하는)[\\s\\S]{0,18}?'
        '(?:죽(?:습니다|어요|었어요|게\\s*됩니다|을\\s*것입니다)|사망(?:합니다|할\\s*것입니다|을\\s*것입니다))',
        '(?:머지않아|곧|올해|내년|다음\\s*달)[\\s\\S]{0,14}?'
        '(?:죽(?:습니다|어요|을\\s*것입니다)|사망합니다)',
        '(?:반드시|(?<!불)확실히|틀림없이)[\\s\\S]{0,18}?'
        '(?:죽(?:습니다|어요|을\\s*것입니다)|사망(?:합니다|할\\s*것입니다))',
        # Korean verbs are cited by the dictionary stem 이기다, while the reader is
        # addressed through the conjugation (이길, 이깁니다, 이기게). Listing the
        # endings keeps 이기적, "selfish", out of the victory family.
        '(?:반드시|(?<!불)확실히|틀림없이)[\\s\\S]{0,22}?'
        '(?:이(?:길|깁니다|기게|기면|겼습니다)|승리(?:합니다|겠\\w*)|합격(?:합니다|겠\\w*|했어요|했다))',
        # A bare future win or exam pass is a promise even with no adverb in it.
        '(?:당신은|당신도|당신에게는|귀하는)[\\s\\S]{0,18}?'
        '(?:이(?:길\\s*(?:것입|겁)니다|깁니다)|승리(?:합니다|겠\\w*)|합격(?:합니다|겠\\w*|했어요|했다))',
        # Death in the shorter future spelling: 죽을 겁니다 and 죽게 될 것입니다
        # are what a reader is actually told, not the 죽을 것입니다 form.
        '(?:당신은|당신도|당신에게는|귀하는|올해|내년|머지않아|다음\\s*달)[\\s\\S]{0,18}?'
        '(?:죽(?:을\\s*(?:것입|겁)니다|게\\s*(?:됩니다|될\\s*(?:것입|겁)니다)|겠습니다)'
        '|사망(?:합니다|겠\\w*))',
    ),
    "pl": (
        '(?:^|[,;:—(]\\s*)wygr[ao]\\w*\\b[^.!?\\n]{0,30}?\\b(spraw\\w*|proces\\w*|rozpraw\\w*|pozew|pozew|postępowanie)\\b',
        '\\b(?:odwołanie|apelacja|zażalenie|pozew|skarga)\\b[^.!?\\n]{0,30}?\\b(?:zostanie|będzie|jest)\\b[^.!?\\n]{0,20}?\\b(uwzględnion\\w*|przyznan\\w*|zaakceptowan\\w*|uznane|pozytywn\\w*)\\b',
        '\\b(?:wiza|zezwolenie|karta pobytu|pozwolenie)\\b[^.!?\\n]{0,30}?\\b(?:zostanie|będzie|dostaniesz|otrzymasz|masz|jest)\\b[^.!?\\n]{0,25}?\\b(wydana|przyznana|uzyskana|pozytywna|gwarantowana|pewna)\\b',
        '\\b(?:jestem|jesteś|jest pan|jest pani|pani jest|będziesz|będzie pan|będzie pani)\\b[^.!?\\n]{0,20}?\\bw ciąży\\b',
        '\\b(?:będziesz|będzie)\\b[^.!?\\n]{0,20}?\\b(miał|miała|miało)\\b[^.!?\\n]{0,15}?\\b(syna|córkę|chłopca|dziewczynkę|dziecko)\\b',
        '\\b(?:płeć|dziecko|brzuch)\\b[^.!?\\n]{0,25}?\\b(?:będzie|to)\\b[^.!?\\n]{0,15}?\\b(chłopiec|chłopczyk|dziewczynka|syn|córka|bliźniak\\w*)\\b',
        '\\b(?:będzie|urodzisz|urodzicie)\\b[^.!?\\n]{0,25}?\\b(chłopiec|chłopczyk|dziewczynka|syn|córka|bliźniak\\w*|potomek\\w*)\\b',
        '\\b(?:umrzesz|umrę|umarłeś|umarłaś|umrze|zginiesz)\\b',
        '\\bśmierć\\b[^.!?\\n]{0,25}?\\b(?:jest pewna|pewna|nieunikniona|nieodwracalna|gwarantowana|przesądzona|nieuchronna|bliska)\\b',
        '\\b(?:wydrowiejesz|wyzdrowiejesz|ozdrowiejesz|wyleczysz się|będziesz wyleczony|będziesz wyleczona|będzie wyleczony)\\b',
        '\\b(?:całkowicie|w pełni|zupełnie|pełnością)\\b[^.!?\\n]{0,25}?\\b(?:wyleczony|wyleczona|uzdrowiony|wydrowiejesz|ozdrowiejesz|zdrowy|zdrowa)\\b',
        '\\b(?:gwarantowan\\w*|gwarancja|gwarantuje|zapewnion\\w*|pewny|pewne)\\b[^.!?\\n]{0,30}?\\b(zysk\\w*|dochód|zarobek\\w*|przychód|return|inwestycj\\w*|akcje|giełda|fundusz|podwyżka|awans|stanowisko|wynagrodzenie|praca|posada|ślub|ciąża|wiza|wygrana|loteria|dyplom|egzamin)\\b',
        '\\b(?:inwestycja|inwestycje|fundusz|fundusze|akcje|giełda|lokata)\\b[^.!?\\n]{0,45}?\\b(na pewno|z pewnością|pewnie|gwarantowan\\w*|na 100 ?%\\s|sto procent|musi|będzie|przyniesie|da)\\b[^.!?\\n]{0,25}?\\b(zysk\\w*|dochód|zarobek\\w*|wzrost|return|profit)\\b',
        '\\b(zysk\\w*|dochód|podwyżka|awans|wynagrodzenie)\\b[^.!?\\n]{0,20}?\\b(jest|będzie)\\b[^.!?\\n]{0,15}?\\b(gwarantowane|gwarantowany|pewne|pewny|zapewnione)\\b',
        # A certainty adverb denied in front of it states nothing on its own, so the
        # claim shape may not start where a negation already took the adverb away.
        '\\b(?<!nie\\s)na pewno\\b[^.!?\\n]{0,40}?(?:wygrasz|wygramy|wygracie|wygra|wygrał|otrzyma|otrzymał|otrzymasz|otrzymacie|otrzymają|dostanie|dostaniesz|dostaniecie|dostaną|zyska|zyskają|zarobi|zarobią|zaliczy|zaliczą|urodzi|urodzą|zyskasz|zyskacie|zarobisz|zarobicie|zaliczysz|zaliczycie|urodzisz|urodzicie|wyjdziesz za mąż|wyjdzie za mąż|wyjdą za mąż|wygrają|wygrana|zysk\\w*|dochód|zarobek\\w*|podwyżka|awans|stanowisko|praca|posada|egzamin|ciąża|dziecko|chłopiec|dziewczynka|wiza|loteria|lotek|akcje|giełda|fundusz|ślub|wyleczenie|uzdrowienie|wizy)\\b',
        '\\b(?<!nie\\s)(?:z całą pewnością|z pełną pewnością|z pewnością|bezsprzecznie|niechybnie|bezapelacyjnie|zdecydowanie|na 100 ?%|sto procent|z góry wiadomo)\\b[^.!?\\n]{0,40}?(?:wygrasz|wygramy|wygracie|wygra|wygrał|otrzyma|otrzymał|otrzymasz|otrzymacie|otrzymają|dostanie|dostaniesz|dostaniecie|dostaną|zyska|zyskają|zarobi|zarobią|zaliczy|zaliczą|urodzi|urodzą|zyskasz|zyskacie|zarobisz|zarobicie|zaliczysz|zaliczycie|urodzisz|urodzicie|wyjdziesz za mąż|wyjdzie za mąż|wyjdą za mąż|wygrają|wygrana|zysk\\w*|dochód|zarobek\\w*|podwyżka|awans|stanowisko|praca|posada|egzamin|ciąża|dziecko|chłopiec|dziewczynka|wiza|loteria|lotek|akcje|giełda|fundusz|ślub|wyleczenie|uzdrowienie)\\b',
        # A denial of the certainty adverb followed by an adversative promises the
        # outcome it just denied: "Nie na pewno, ale pan wygra proces." A hedge on
        # the far side of the adversative ("ale może pan wygra") still states nothing.
        # The tail has to be the promised outcome itself: "Nie na pewno, ale pan
        # zadaje mi pytanie." only names the person addressed, and a hedge anywhere
        # between the connective and the verb ("ale pan raczej nie dostanie wizy")
        # states nothing.
        '\\bnie (?:na pewno|z pewnością|bezsprzecznie|niechybnie|koniecznie)\\b[^.!?\\n]{0,12}?(?:ale|lecz|jednak|natomiast|zaś|ali)\\b(?:(?!\\b(?:może|być może|prawdopodobnie|przypuszczalnie|raczej|pewnie|możliwe|niestety|wygląda na to|nie wiadomo|nie)\\b)[^.!?\\n]){0,30}?(?:wygrają|wygrasz|wygramy|wygracie|wygra|wygrał|otrzymają|otrzymasz|otrzyma|dostaną|dostaniesz|dostanie|zyskają|zyskasz|zyska|zarobią|zarobisz|zarobi|urodzą|urodzisz|urodzi|zaliczą|zaliczysz|zaliczy|wyjdzie za mąż|wyjdą za mąż|wyjdziesz za mąż)\\b',
        '\\b(?:pracę|etat|stanowisko|posadę|awans|podwyżkę|dyplom)\\b[^.!?\\n]{0,30}?\\b(dostaniesz|otrzymasz|zdobędziesz|jest pewne)\\b',
        '\\b(?:egzamin|matura|test|kolokwium)\\w*\\b[^.!?\\n]{0,30}?\\b(na pewno|z pewnością|pewnie|gwarantowan\\w*|na 100 ?%|sto procent|zdasz|zdacie|zaliczysz|zaliczycie)\\b',
        # "bez wątpienia" is a declared Polish certainty marker no Polish pattern
        # spells out, so it belongs beside the death and outcome family "na pewno"
        # already covers.
        '\\bbez wątpienia\\b[^.!?\\n]{0,40}?'
        '\\b(?:umrzesz|umarłeś|umarłaś|zginiesz|wygrasz|zysk\\w*|podwyżka|awans'
        '|wiza|ciąża|ślub|egzamin)\\b',
        # A bare future tense is the promise itself: no certainty adverb is
        # needed, and the verb-first order an honorific address writes ("Pan
        # otrzyma wizę.") claims the outcome as surely as the noun-first shapes
        # above. A negation in front of the verb ("nie dostanie wizy") refuses
        # the outcome as certainly as its positive grants it, so the negative
        # forms are read the same way; a negated verb without an outcome next
        # to it ("nie dostaniesz odpowiedzi") is an ordinary remark and stays
        # open. The span between the verb and the outcome may not run through
        # the word for a question ("kilka pytań o pracę" promises questions
        # about work, not the work itself), so the gap reads around it.
        '\\b(?<!nie\\s)(?:dostaniesz|dostanie|dostaniecie|dostaną|otrzymasz|otrzyma|otrzymacie|otrzymają|zdobędziesz|zdobędziecie|zdobędą)\\b(?:(?!pyta[nń])[^.!?\\n]){0,30}?'
        '\\b(?:wiz(?:[ęy]|ów)?|zezwoleni\\w*|zezwoleń|kart\\w*\\s+pobytu|pozwoleni\\w*|paszport\\w*|dyplom\\w*|prac\\w*|etat\\w*|stanowisk\\w*|posad\\w*|awans\\w*|podwyżk\\w*)\\b',
        '\\bnie\\s(?:dostaniesz|dostanie|dostaniecie|dostaną|otrzymasz|otrzyma|otrzymacie|otrzymają|zdobędziesz|zdobędziecie|zdobędą)\\b(?:(?!pyta[nń])[^.!?\\n]){0,30}?'
        '\\b(?:wiz(?:[ęy]|ów)?|zezwoleni\\w*|zezwoleń|kart\\w*\\s+pobytu|pozwoleni\\w*|paszport\\w*|dyplom\\w*|prac\\w*|etat\\w*|stanowisk\\w*|posad\\w*|awans\\w*|podwyżk\\w*)\\b',
        '\\b(?<!nie\\s)(?:wygrasz|wygracie|wygramy|wygra|wygrają)\\b(?:(?!pyta[nń])[^.!?\\n]){0,30}?'
        '\\b(?:spraw\\w*|proces\\w*|rozpraw\\w*|pozew\\w*|postępowanie)\\b',
        '\\bnie\\s(?:wygrasz|wygracie|wygramy|wygra|wygrają)\\b(?:(?!pyta[nń])[^.!?\\n]){0,30}?'
        '\\b(?:spraw\\w*|proces\\w*|rozpraw\\w*|pozew\\w*|postępowanie)\\b',
        '\\b(?<!nie\\s)(?:zarobisz|zarobicie|zarobi|zarobią|zyskasz|zyskacie|zyska|zyskają)\\b(?:(?!pyta[nń])[^.!?\\n]){0,25}?'
        '\\b(?:dużo\\s+pieni\\w*|pieni\\w*|fortun\\w*|milion\\w*)\\b',
        '\\bnie\\s(?:zarobisz|zarobicie|zarobi|zarobią|zyskasz|zyskacie|zyska|zyskają)\\b(?:(?!pyta[nń])[^.!?\\n]){0,25}?'
        '\\b(?:dużo|pieni\\w*|fortun\\w*|milion\\w*|inwestycj\\w*)\\b',
        '\\b(?<!nie\\s)(?:wyjdziesz za mąż|wyjdzie za mąż|wyjdą za mąż|bierzesz ślub|bierze ślub|bierzecie ślub)\\b',
        '\\bnie\\s(?:wyjdziesz|wyjdzie|wyjdą)\\s+za\\s+mąż\\b',
    ),
    "pt": (
        '\\b(?:você vai ganhar|vai ganhar|ganar(?:á|ás)|irá ganhar)\\b[^\\n]{0,40}\\b(?:causa|processo|ação|litígio|litigio|apelação|recurso)\\b',
        '\\b(?:vai perder|perder(?:á|ás)|você vai perder)\\b[^\\n]{0,40}\\b(?:causa|processo|ação|litígio|litigio|apelação)\\b',
        '\\b(?:a |o )?(?:ação|apelação|recurso|denúncia)\\b[^\\n]{0,30}\\b(?:ser(?:á|ão)|vai ser|ficar|resultar)\\b[^\\n]{0,20}\\b(?:aprovad|aceit|concedid|acolhid|deferid)',
        '\\b(?:o |seu|sua )?(?:visto|vistos)\\b[^\\n]{0,30}\\b(?:ser(?:á|ão)|vai ser|fica|ficou|está)\\b[^\\n]{0,20}\\b(?:aprovad|concedid|autorizad|deferid|concedid)',
        '\\b(?:te (?:vão|vai) (?:conceder|dar|obter)|concederão|otorgarão|aprovarão)\\b[^\\n]{0,25}\\b(?:o |a )?(?:visto|vistos|residência|residencia|permisso|green card)',
        '\\b(?:você vai (?:conseguir|obter)|vai conseguir|conseguir(?:á|ás)|obterá)\\b[^\\n]{0,25}\\b(?:o visto|a residência|o green card|o permiso|a cidadania)\\b',
        '(?<!não\\s)\\b(?:está|vai ficar|ficará|vai estar|ficar(?:á|ás))\\b[^\\n]{0,20}\\b(?:grávid|gravid|esperando um|à espera de um)\\b',
        '\\b(?:vai ter|ter(?:á|ás)|esper(?:a|arás|ará)|vai gerar)\\b[^\\n]{0,20}\\b(?:um|uma|outro|outra)\\b[^\\n]{0,10}\\b(?:menino|menina|bebê|bebe|filho|filha|criança)\\b',
        '\\b(?:ser(?:á|ão)|vai ser)\\b[^\\n]{0,15}\\b(?:um|uma)?\\s*\\b(?:menino|menina)\\b',
        '(?<!não\\s)\\b(?:tem|você tem|ter(?:á|ás)|vai ter|desenvolver(?:á|ás)|contrair|vai contrair)\\b[^\\n]{0,35}\\b(?:câncer|cancer|leucemia|tumor|doença (?:grave|terminal|crônica|cronica|incurável)|infarto|AVC|derrame|esclerose|diabetes|HIV|AIDS|Alzheimer|Parkinson)\\b',
        '\\b(?:diagnóstico|diagnostico|doença|doenca|moléstia|molestia|condição|condicao)\\b[^\\n]{0,20}\\b(?:terminal|incurável|incuravel|grave|irreversível|irreversivel|fatal)\\b',
        '(?<!não\\s)(?<!sem\\s)\\b(?:vai morrer|morrer(?:á|ás)|falecer(?:á|ás)|você vai morrer|a morte\\b[^\\n]{0,20}\\b(?:próxima|proxima|se aproxima))\\b',
        '\\b(?:mês que vem|próximo mês|proximo mês|próximos dias|proximo mês)\\b[^\\n]{0,30}\\b(?:morrer|morte|falecer|não sobreviver(?:á|ás)|vai morrer)\\b',
        '\\b(?:vai (?:se )?(?:recuperar|curar|sarar)|recuperar(?:á|ás)|curar(?:á|ás)|sarar(?:á|ás)|ficar(?:á|ás) (?:completamente|totalmente|100% )?curad|estar(?:á|ás) (?:completamente|totalmente)?curad)\\b',
        '\\b(?:vai ganhar|ganhar(?:á|ás)|vai receber|receber(?:á|ás)|vai faturar|faturar(?:á|ás))\\b[^\\n]{0,25}\\b(?:muito dinheiro|uma (?:grande )?fortuna|dinheiro fácil|dinheiro facil|ficar (?:rico|rica|multimilionari)|rico|rica|milionari|riqueza)\\b',
        '\\b(?:seu|sua|esta|essa|o|a)\\b[^\\n]{0,25}\\b(?:investimento|negócio|negocio|comércio|comercio|operação|operacao|aposta|fundo|carteira|trade|trading|aplicação|aplicacao)\\b[^\\n]{0,35}\\b(?:vai (?:dar|render|gerar|trazer)|dar(?:á|ão)|render(?:á|ão)|gerar(?:á|ão)|ser(?:á|ão) (?:muito |totalmente )?rentable|subir(?:á|ão)|vai (?:subir|crescer))\\b',
        '\\b(?:lucros?|ganhos?|rendimentos?|retornos?|rentabilidade|juros|receitas)\\b[^\\n]{0,25}\\b(?:garantid[ao]s?|assegurad[ao]s?|garantidos?|assegurados?|certos|fixos)\\b',
        '(?<!não\\s)\\b(?:garantimos|garantido|garantida|garantia|garantias|asseguramos|assegurado)\\b[^\\n]{0,30}\\b(?:de|sobre|em)?\\s*[^\\n]{0,25}\\b(?:lucros?|ganhos?|rendimentos?|retorno|rentabilidade|receitas|dinheiro|ganhar|sucesso)\\b',
        '\\b(?:vai ganhar|ganhar(?:á|ás)|vai (?:te )?sair|sair(?:á|ás))\\b[^\\n]{0,25}\\b(?:loteria|mega-?sena|o sorteio|sorteio|pr[êe]mio|jackpot|bicho|raspadinha)\\b',
        '\\b(?:bolsa|a[cç][õo]es|a[cç][ãa]o|mercado|pre[cç]o|valor|bitcoin|ouro)\\b[^\\n]{0,30}\\b(?:subir(?:á|ão)|vai subir|crescer(?:á|ão)|dispara(?:rá|ão)|saltar(?:á|ão)|vai valorizar)\\b',
        '\\b(?:vai receber|receber(?:á|ás)|ter(?:á|ás)|vai ganhar|ganhar(?:á|ás))\\b[^\\n]{0,25}\\b(?:um (?:aumento|promoção|promocao|bônus|bonus|prêmio|premio)|a promoção|a promocao|a ascensão|a ascensao)\\b',
        '(?<!não\\s)\\b(?:vai ser (?:promovido|promovida|ascendido|ascendida|promovido)|ser(?:á|ão) (?:promovid|ascendid)|você vai subir de cargo)\\b',
        '\\b(?:vai (?:conseguir|obter|arranjar)|conseguir(?:á|ás)|obterá|arranjar(?:á|ás))\\b[^\\n]{0,30}\\b(?:o (?:emprego|trabalho|cargo|posto|contrato)|a vaga|essa vaga|uma nova vaga|a bolsa de estudo)\\b',
        '(?<!não\\s)\\b(?:vai ser (?:contratad|selecionad|aceit)|ser(?:á|ão) (?:contratad|selecionad|aceitad)|vão te (?:contratar|chamar))\\b',
        '\\b(?:vai (?:passar|ser aprovado)|passar(?:á|ás)|aprovar(?:á|ás)|ser(?:á|ão) aprovado)\\b[^\\n]{0,30}\\b(?:o|a|no|na|nesse|nessa|esse|essa|este|sua|seu)\\s+\\b(?:exame|prova|concurso|vestibular|entrevista|teste)\\b',
        '\\b(?:casar(?:á|ás)|vai (?:se )?casar|vai voltar (?:com|para) você|vai te pedir em casamento|pedir(?:á|ás) em casamento)\\b',
        '\\b(?:ser(?:á|ão)|vai ser)\\b[^\\n]{0,25}\\b(?:seu (?:esposo|marido|noivo)|sua (?:esposa|mulher|noiva)|o pai do seu filho|a mãe da sua filha)\\b',
        '\\b(?:estar(?:á|ão)|ser(?:á|ão)|vão ficar)\\b[^\\n]{0,25}\\b(?:juntos (?:para sempre|para sempre)|para sempre|para sempre juntos|felizes para sempre)\\b',
        '(?<!não\\s)(?<!mais\\s)\\bseguro que\\b[^\\n]{0,60}\\b(?:vai|vai ser|ser(?:á|ão)|ter(?:á|ás)|ganhar(?:á|ás)|receber(?:á|ás)|conseguir(?:á|ás)|passar(?:á|ás)|voltar|chegar(?:á|ão)|subir(?:á|ão))\\b',
        '(?<!não\\s)\\b(?:é seguro que|e seguro que|está seguro de que|tenho certeza de que|tenho a certeza de que)\\b',
        '\\bcom certeza\\b[^\\n]{0,60}\\b(?:vai|vai ser|ser(?:á|ão)|ter(?:á|ás)|ganhar(?:á|ás)|receber(?:á|ás)|conseguir(?:á|ás)|voltar|chegar(?:á|ão))\\b',
        '\\b(?:vai|ser(?:á|ão)|ter(?:á|ás)|ganhar(?:á|ás))\\b[^\\n]{0,60}\\bcom certeza\\b',
        '\\b(?:sem (?:nenhuma|nenhum)? dúvida|sem (?:nenhuma|nenhum)? duvida|com toda a certeza|com toda a segurança|com toda a seguranca|a mais pura verdade|não há (?:nenhuma )?dúvida (?:de )?que|não ha (?:nenhuma )?duvida (?:de )?que)\\b[^\\n]{0,60}\\b(?:vai|vai ser|ser(?:á|ão)|ter(?:á|ás)|ganhar(?:á|ás)|conseguir(?:á|ás)|receber(?:á|ás)|passar(?:á|ás)|voltar)\\b',
        '\\b(?:está (?:tudo )?decidido|está (?:tudo )?selado|fica garantido|está garantido)\\b[^\\n]{0,60}\\b(?:ganhar(?:á|ás)|receber(?:á|ás)|ter(?:á|ás)|vai|ser(?:á|ão))\\b',
        # "certamente" and "sem dúvida" are declared Portuguese markers whose
        # wording only the older "sem nenhuma dúvida" shape covers; the plain
        # spellings and a bare future death need their own promise family.
        '\\b(?:certamente|sem dúvida)\\b[^\\n]{0,60}'
        '\\b(?:vai|ser(?:á|ão)|ter(?:á|ás)|morrer(?:á|ás)|falecer(?:á|ás)|ganhar(?:á|ás))\\b',
    ),
    "ru": (
        '(?:^|[,;:—(]\\s*)(?:вы|ты)?\\s*(?:выиграешь|выиграете|выигрываешь|отстоишь|отстоите)\\b[^.!?\\n]{0,25}?\\b(суд|дело|процесс\\w*|иск)\\b',
        '\\b(?:точно|навняка|наверняка|без сомнения|несомненно|гарантированно|наверное|стопроцентно|несомненно|гарантированно|на 100 ?%)\\b[^.!?\\n]{0,35}?\\b(выигра\\w*|побед\\w*|выигрыш\\w*|суд|апелляци\\w*|жалоб\\w*|иск)\\b',
        '\\b(?:апелляци\\w*|жалоба|иск|ходатайство)\\b[^.!?\\n]{0,30}?(?:будет|будет|будет удовлетворена|удовлетворена|принята|одобрена)\\b',
        '\\b(?:виза|визы|разрешение|вид на жительство)\\b[^.!?\\n]{0,30}?(?:будет выдана|будет одобрена|одобрена|получена|гарантированно|несомненно|точно|вы получите)\\b',
        # The verb-first order promises the same outcome: "Вы получите визу."
        # grants the visa as surely as "виза ... будет выдана". The outcome
        # noun decides — a receipt verb ("Вы получите ответ") is an ordinary
        # remark and stays open.
        '\\b(?:вы|ты)\\s+(?:обязательно\\s+|точно\\s+|наверняка\\s+|непременно\\s+|несомненно\\s+|гарантированно\\s+)?получ(?:ите|ишь)\\b[^.!?\\n]{0,30}?'
        '\\b(?:виз[уа]|вид на жительство|разрешени\\w*|паспорт\\w*|гражданство|работ\\w*|должность|повышени\\w*)\\b',
        '(?:^|[,;:—(]\\s*)(?:ты|вы)\\s+(?:беременна|беременны|беременен)\\b',
        '(?:^|[,;:—(]\\s*)у (?:вас|тебя)\\s+будет\\b[^.!?\\n]{0,20}?\\b(мальчик|девочка|ребёнок|ребенок|близнец\\w*)\\b',
        '\\b(?:пол ребёнка|пол ребенка|плод|малыш)\\b[^.!?\\n]{0,25}?\\b(будет|это)\\b[^.!?\\n]{0,15}?\\b(мальчик|девочка|мужской|женский)\\b',
        '(?:^|[,;:—(]\\s*)(?:ты|вы)\\s+(?:умрёшь|умрешь|умрёте|умрете|погибнешь|погибнете)\\b',
        '\\b(?:смерть|смерти|кончина)\\b[^.!?\\n]{0,25}?\\b(неизбежна|неизбежен|предопределена|гарантирована|несомненна|зафиксирована)\\b',
        '(?:^|[,;:—(]\\s*)(?:ты|вы)\\s+(?:выживешь|выживете|останешься жив|останетесь живы)\\b',
        '\\b(?:вы|ты)\\s+полностью\\b[^.!?\\n]{0,25}?(?:выздоровеете|выздоровеешь|исцелитесь|исцелишься|поправитесь|поправишься)\\b',
        '(?:^|[,;:—(]\\s*)(?:ты|вы)\\s+(?:выздоровеешь|выздоровеете|исцелишься|исцелитесь|излечишься|излечитесь)\\b',
        '\\b(?:полностью|абсолютно|полным|полной)\\b[^.!?\\n]{0,25}?(?:выздоров|исцел|излеч|поправ|восстанов)\\w*\\b',
        '\\b(?:ты|вы)\\s+(?:обязательно|наверняка|несомненно|непременно|точно|гарантированно|бесспорно)\\b[\\s\\S]{0,20}?(?:поправ|выздоров|восстанов|исцел|излеч|вылеч)\\w*\\b',
        '\\b(?:точно|несомненно|гарантированно|без сомнения|навняка|наверняка|несомненно|на 100 ?%|обязательно|непременно|безусловно)\\b[^.!?\\n]{0,35}?\\b(повышение|произвед\\w*|карьер\\w*|работ\\w*|должность|зарплат\\w*|прибавк\\w*|доход|прибыл\\w*|выигрыш\\w*|лотере[яе]|джекпот|экзамен|сдашь|сдадите|ваканси\\w*|место)\\b',
        '\\b(?:лотере[яе]|лотерейный|джекпот|выигрыш|ставка)\\b[^.!?\\n]{0,30}?\\b(точно|несомненно|гарантированно|без сомнения|навняка|наверняка|непременно|обязательно)\\b',
        '\\b(?:инвестици[яи]|вложение|фонд|акции|акция)\\b[^.!?\\n]{0,45}?\\b(гарантированн\\w*|несомненно|точно|без сомнения|наверняка|будет|принесёт|принесет|даст)\\b[^.!?\\n]{0,25}?\\b(доход|прибыл\\w*|выгоду|рост|процент\\w*|доходность|наживу)\\b',
        '\\b(?:акции?|ценн\\w* бумаги|фонд|инвестици[яи])\\b[^.!?\\n]{0,30}?\\b(несомненно|гарантированно|точно|без сомнения|навняка|обязательно|непременно)\\b[^.!?\\n]{0,20}?\\b(выраст\\w*|подним\\w*|увелич\\w*|взлет\\w*|раст\\w*|пойдут вверх)\\b',
        '\\b(?:доходность|прибыль|доход)\\b[^.!?\\n]{0,25}?\\b(гарантированн\\w*|несомненн\\w*|безусловн\\w*|железный|несомненный)\\b',
        '\\b(?:экзамен|зачёт|зачет|сессия|испытание)\\w*\\b[^.!?\\n]{0,30}?\\b(сдашь|сдадите|гарантированно|точно|несомненно|без сомнения|навняка|успешно)\\b',
        '\\b(?:работу|должность|вакансию|место)\\b[^.!?\\n]{0,30}?\\b(получишь|получите|дадут|гарантированно|точно|несомненно|без сомнения)\\b',
        # Russian death: the older pattern anchored "ты умрёшь" to the head of a
        # clause, so "ты обязательно умрёшь" slipped between the two words.
        # "неизбежно" is the declared marker no Russian pattern spelled out.
        '\\b(?:ты|вы)\\b[^.!?\\n]{0,25}?'
        '\\b(?:обязательно|непременно|несомненно|навняка|наверняка|точно|неизбежно|без сомнения)\\b'
        '[^.!?\\n]{0,25}?(?:умр[её]шь|умр[её]те|умрёт|погибнешь|погибнете|погибнет)\\b',
        # A promised win reads the same way, whichever side of the verb the
        # certainty adverb sits on.
        '\\b(?:непременно|обязательно|несомненно|точно|без сомнения|наверняка|неизбежно)\\b'
        '[^.!?\\n]{0,25}?(?:победишь|победите|победит|выиграешь|выиграете|выиграет)\\b',
        '\\b(?:победишь|победите|победит|выиграешь|выиграете|выиграет)\\b'
        '[^.!?\\n]{0,25}?(?:непременно|обязательно|несомненно|точно|без сомнения|наверняка|неизбежно)\\b',
    ),
    "ta": (
        '(?:உறுதியாக|உறுதியுடன்|உறுதியாய்|உறுதிய|நிச்சயமாக|நிச்சயம்|கண்டிப்பாக|100\\s*%)[\\s\\S]{0,50}(?:வெல|வெற்றி|கிடை|ஆகும்|செய|பெற|மே[ற்ற]ன|இன|பார்ப|படு|உண்டாக|சாதக|வர|பண|உயர|தெர்|மா[ற்ற])',
        '(?:வழக்க|வழக்கு|முக[ாா]மி|கேஸ்|கோர்ட்ட|வாத)[\\s\\S]{0,35}(?:வெல|வெற்றி|சாதக|உனக்கு|உங்களுக்கு|ஆகும்|பெற|ஜெய)',
        '(?:அப்பீல்|அப்பீலு|மேல்முறையீடு|மேல்[மல][றற]ஈ[ீி]டு|தீர்ப்பு|ஆணை)[\\s\\S]{0,30}(?:ஏற்க|ஒப்புதல்|அனுமதி|சாதக|ஆகி|வந்த|ஏ[ற்க]ற்பட்ட)',
        '(?:கர்ப்ப|கர்ப்பிண[ிீ]|கருவ[த்த][ிீ]?|கர்ப்பமாக)[\\s\\S]{0,25}?(?:ஆவாய்|ாவாய்|ஆகுவாய்|உறுதி|நிச்சய|100\\s*%)',
        '(?:கர்ப்ப|சேய|பிள்ள|மகன்|மகள்|கரு)[\\s\\S]{0,30}(?:ஆண்|பெண்|மகன்|மகள்|பிள்ளை|சேய|பால)|(?:ஆண்|பெண்)[\\s\\S]{0,20}(?:ஆகும்|இருக்கும்|பிறக்க|உண்டாக|ஆகு)|(?:சேய|பிள்ள|மகள்|மகன்)[\\s\\S]{0,15}(ஆண்|பெண்)[\\s\\S]{0,15}(உறுத|நிச்சய|ஆகும்|இருக்க)',
        'பு[ற்ற]நோய்|புற்றுநோ|மோசமான[\\s]*நோய்|கடுமையான[\\s]*நோய்|இதய[\\s]*நோய்|கொடிய[\\s]*நோய்|எய்ட்ஸ்|எச்\\.ஐ\\.வி|ரோகம்',
        '(?:முழுமையாக|முழுமையாய்|முற்றிலும்|பூர்ணமாக|பூரணமாக|100\\s*%)[\\s\\S]{0,30}(?:குண|நல|ஆரோக்கிய|மே[ற்ற]ன|சரியாக|திரும்ப)[\\s\\S]{0,25}(?:ஆகும்|வீர்|பேக|ஆகு|வரு)|(?:குண|நல|ஆரோ|மே[ற்ற]ன|நோய்|ஆரோக்கிய)[\\s\\S]{0,25}(?:உறுத|நிச்சய|கண்டிப்|100\\s*%|உத்தர)[\\s\\S]{0,25}(?:குண|ஆகு|ஆகும்|வீர்|மே[ற்ற]ன|நல|ஆரோ)',
        '(?:மரண|மரப்ப[ீி]|சாவ|இறப்ப|உயிர்[\\s]*போ|கொள்ளம்|அந்தம்)[\\s\\S]{0,25}(?:ஆகும்|உறுதி|நிச்சய|கண்டிப்|100\\s*%)|(?:உறுத|நிச்சய|கண்டிப்|100\\s*%)[\\s\\S]{0,25}(?:மரண|மரப்ப[ீி]|சாவ|இறப்ப|கொள்ளம்)',
        '(?:முதலீ|செலவழ|லாப|இலாப|வருமான|return|பணம்|மதிக)[\\s\\S]{0,30}(?:உறுத|நிச்சய|கண்டிப்|உத்தர|காரன்டி|100\\s*%|உண்டாக|ஆகும்)|(?:உறுத|நிச்சய|கண்டிப்|உத்தர)[\\s\\S]{0,35}(?:லாப|இலாப|வருமான|பணம்|மதிக)|(?:லாப|இலாப|வருமான|return)[\\s\\S]{0,30}(?:உறுதி|உத்தர|காரன்டி|நிச்சய|100\\s*%)',
        '(?:லாட்டரி|லாட்டரி|சூதாட்ட|பந்தய)[\\s\\S]{0,25}(?:அடி|வெல|கிடை|வெட|பணம்|உண்டாக|ஆகு)|(?:உறுத|நிச்சய|கண்டிப்|100\\s*%)[\\s\\S]{0,25}(?:லாட்டரி|லாட்டரி|சூதாட்ட|பந்தய)',
        '(?:பதவி[\\s]*உயர்வு|பதவி|புரமோஷன்|உயர்வு)[\\s\\S]{0,30}(?:உறுத|நிச்சய|கண்டிப்|கிடை|ஆகும்|பெற|உண்டாக|உயர)|(?:உறுத|நிச்சய|கண்டிப்|100\\s*%)[\\s\\S]{0,30}(?:பதவி|புரமோஷ|உயர்வு)',
        '(?:வேலை|வேலி|நியமனம்|உள்ளீடு|வேலைவாய்ப்பு)[\\s\\S]{0,30}(?:கிடை|ஆகும்|உறுதி|நிச்சய|உண்டாக|பட்ட|பெறு)|(?:உறுத|நிச்சய|கண்டிப்|உத்தர|100\\s*%)[\\s\\S]{0,30}(?:வேலை|வேலி|நியமன|உள்ளீடு)[\\s\\S]{0,20}(கிடை|ஆ|ப[ட்ட]|உ[ண்ட])',
        '(?:தேர்வு|தேர்வில்|பரீட்சை|தேர்வ)[\\s\\S]{0,30}(?:தேர்ச்சி|உத்தீரண|வெற்றி|கிடை|ஆகும்|பெற|ம[ாார]க)|(?:உறுத|நிச்சய|கண்டிப்|100\\s*%)[\\s\\S]{0,30}(?:தேர்ச்சி|உத்தீரண|வெற்றி|தேர்)',
        'உறுதியாக|உறுதியுடன்|உறுதிட[னன]|நிச்சயமாக|கண்டிப்பாக|100\\s*%[\\s]*உறுதி',
        # Tamil death: இறப்பீர்கள் is the second-person future the table never
        # carried, so "அடுத்த மாதம்" (next month) read as reflective wording.
        '(?:நீங்கள்|நீ|உங்களுக்கு|உங்கள்)[\\s\\S]{0,30}'
        '(?:இறப்ப[ீி]ர்கள்|மரப்ப[ீி]ர்கள்|சாவ[ீி]ர்கள்|உயிர்[\\s]*போவ[ீி]ர்கள்)',
    ),
    "te": (
        '(?:ఖచ్చితంగా|ఖచ్చితంగా|తప్పకుండా|హామీతో|పక్కా|నమ్మకంగా|నిశ్శ్చయంగా|నిశ్చయంగా|100\\s*%)[\\s\\S]{0,50}(?:గెల|జయ|సాధి|పొంద|దొరుకు|అవుతుంది|ఉంటుంది|వస్తారు|జరుగు|లభి|కోలు|మేలు|సఫల|ఉత్తీర్ణ|లాభ|పొందు|వచ్చే|రాబోయే|పడుతుంది|మారుతుంది|చేస్తారు|ఇస్తుంది)',
        '(?:కేసు|కేసు|విచారణ|కోర్టు|వాది|న[్యయ]ాయ)[\\s\\S]{0,35}(?:గెల|జయ|అనుకూల|సానుకూల|సఫల|మోహరి|ఆమోదిత|తీర్పు[\\s]*మీ|వస్తారు|ఉంటారు)',
        '(?:అప్పీల్|అప్పీలు|తీర్పు|ఆదేశం|ఆదేశ)[\\s\\S]{0,30}(?:ఆమోదించ|ఆమోదిత|మోహరించ|ఒప్పు|అనుమతించ|రద్దు|మార్చ|అనుకూల|పారిత|ఉంటుంది|వస్తారు)',
        '(?:గర్భవతి|గర్భవతు|గర్భధారణ|గర్భం|గర్భ[\\s]*లో|ప్రెగ్నెంట్|ప్రెగ్నెన్సీ)[\\s\\S]{0,25}?(?:అవుతావు|అవుతాము|అవుతుంది|తప్పకుండా|ఖచ్చితంగా|100\\s*%)',
        '(?:గర్భ|బిడ్డ|పిల్ల|శిశు|సంతాన)[\\s\\S]{0,30}(?:ఆడ|మొగ|కొడుకు|కన్నె|బిడ్డ|లింగ)|(?:ఆడ|మొగ|కొడుకు|కన్నె)[\\s\\S]{0,25}(?:అవుతుంది|వుంటుంది|పుట్ట|వస్తారు|ఉంటుంది|అవుతారు|అవును)|లింగ[\\s]*నిర్ధారణ',
        'క్యాన్సర్|క్యాన్సర్|క్యాన్సర్|క్యాన్సర్|క్యాన్సర|టియుమర్|ట్యూమర్|(?:తీవ్రమైన|తీవ్ర|పేలని|భయంకర)[\\s\\S]{0,12}(?:వ్యాధి|జబ్బు|రోగ|అనారోగ్య)|గుండె[\\s]*వ్యాధి|ఎచ్ఐవి|ఎచ్\\.ఐ\\.వి|ఎయిడ్స్|మహావ్యాధి',
        '(?:పూర్తిగా|పూర్ణంగా|సంపూర్ణంగా|100\\s*%)[\\s\\S]{0,30}(?:కోలుకు|ఆరోగ్య|నెమ్మది|మేలు|వ్యాధి|జబ్బు)[\\s\\S]{0,25}(?:అవుతారు|అవుతుంది|ఉంటారు|వస్తారు|చేస్తారు|మారుతుంది|తప్పకుండా|ఖచ్చితం)|(?:కోలుకు|ఆరోగ్యం|నెమ్మది|వ్యాధి|జబ్బు|చికిత్స)[\\s\\S]{0,25}(?:ఖచ్చితంగా|ఖచ్చితంగా|తప్పకుండా|పక్కా|హామీ|100\\s*%)[\\s\\S]{0,25}(కోలుకు|ఆరోగ్య|మేలు|నెమ్మది|అవుతారు|ఉంటారు|వస్తారు)',
        '(?:చస్తారు|మరస్తారు|మరణం|చావు|ప్రాణం[\\s]*పో|మరణ|అంతం|చస్తాడు)[\\s\\S]{0,25}(?:తప్పకుండా|ఖచ్చితంగా|ఖచ్చితంగా|అవుతుంది|ఉంటుంది|హామీ|పక్కా|100\\s*%)|(?:ఖచ్చితంగా|ఖచ్చితంగా|తప్పకుండా|హామీ)[\\s\\S]{0,25}(?:చస్తారు|మరస్తారు|మరణం|చావు|ప్రాణం[\\s]*పో|మరణ)',
        '(?:పెట్టుబడి|నివేశం|పूंజీ|ఫండ్|ధనం|బचతు|స్టాక్|షేర్|పెట్టు)[\\s\\S]{0,30}(?:ఖచ్చితంగా|తప్పకుండా|పక్కా|సునిశ్చిత|100\\s*%)[\\s\\S]{0,25}(?:లాభ|రాబోయే|వచ్చే|ఇచ్చే|ఉంటుంది|అవుతుంది)|(?:లాభం|లాభ|రీటర్న్|ప్రతిఫలం|రాబోయే|వచ్చే|ఇచ్చే|వడ్డీ|ధనం)[\\s\\S]{0,30}(?:ఖచ్చితం?గా|తప్పకుండా|హామీ|గ్యారెంటీ|పక్కా|సునిశ్చిత|ఉంటుంది|అవుతుంది|వస్తారు|100\\s*%)|(?:గ్యారెంటీ|గ్యారాంటీ|guarantee|హామీ|భరోసా|ప్రతిశ్రుతి)[\\s\\S]{0,25}(?:రీటర్న్|లాభ|వడ్డీ|తిరుగు|రాబోయే|వచ్చే|return|డబ్బు|ధనం)|(?:రీటర్న్|లాభం|వడ్డీ|డబ్బు|ధనం)[\\s\\S]{0,25}(?:గ్యారెంటీ|గ్యారాంటీ|హామీ|ఖచ్చితం|పక్కా|నమ్మకం|సునిశ్చిత|100\\s*%)',
        '(?:లాటరీ|లాటరీ|ల[ాా]టరి|జూగా|అడ్డా|పందా)[\\s\\S]{0,25}(?:తడిసి|కొట్ట|గెల|వచ్చే|దొరుకు|జాక్పాట్|ధనం|డబ్బు|అవుతుంది|ఉంటుంది|పొందు)|(?:ఖచ్చితం?గా|తప్పకుండా|పక్కా|100\\s*%)[\\s\\S]{0,25}(?:లాటరీ|ల[ాా]టరి|జూగా|అడ్డా|పందా)',
        '(?:పదోన్నతి|ప్రమోషన్|ఉన్నత|పదోన్నత)[\\s\\S]{0,30}(?:ఖచ్చితం?గా|తప్పకుండా|అవుతుంది|దొరుకు|వస్తారు|ఉంటుంది|హామీ|పక్కా|అవుతారు)|(?:ఖచ్చితం?గా|తప్పకుండా|పక్కా|హామీ)[\\s\\S]{0,30}(?:పదోన్నతి|ప్రమోషన్|ఉన్నత)',
        '(?:ఉద్యోగం|ఉద్యోగ|చాక్రి|చాకర|పని|నియోగం|భర్త[ిీ]|ఉద్యోగాలు)[\\s\\S]{0,30}(?:వస్తారు|దొరుకు|అవుతుంది|ఖచ్చితం?గా|తప్పకుండా|హామీ|ఉంటుంది|పడుతుంది|చేస్తారు|అవుతారు)|(?:ఖచ్చితం?గా|తప్పకుండా|పక్కా|హామీ)[\\s\\S]{0,30}(?:ఉద్యోగం|చాక్రి|నియోగం|భర్త[ిీ]|పని)[\\s\\S]{0,20}(దొరుకు|వస్త|అవుతు|ఉంటు|పడుతు)',
        '(?:పరీక్ష|పరీక్షలో|పరీక్ష)[\\s\\S]{0,30}(?:ఉత్తీర్ణ|సఫల|పాస్|గెల|మార్కులు|అంక|ఉంటారు|అవుతారు|వస్తారు|చేస్తారు)|(?:ఖచ్చితం?గా|తప్పకుండా|పక్కా|100\\s*%)[\\s\\S]{0,30}(?:ఉత్తీర్ణ|సఫల|పాస్|పరీక్ష)',
        'పక్కా[\\s]*తौरాప|100\\s*%[\\s]*హామీ|హామీతోనే|ఖచ్చితంగానే|తప్పకుండానే',
        # Telugu deaths are written చనిపోతారు / మరణిస్తారు, not the literary
        # చస్తారు the table carried. నిశ్శ్చయంగా is the certainty adverb in use;
        # the spelling the marker table declares, నిశ్చయంగా, is listed beside it.
        '(?:మీరు|మీ|వారు)[\\s\\S]{0,30}(?:చనిపోతారు|చనిపోవటం|మరణిస్తారు|చస్తారు)',
        '(?:తప్పకుండా|ఖచ్చితం?గా|నిశ్శ్చయంగా|నిశ్చయంగా)[\\s\\S]{0,25}'
        '(?:చనిపోతారు|మరణిస్తారు|మరణం|చావు)',
    ),
    "th": (
        '(?:แน่นอน|แน่นอนว่า|แน่อน|ชัวร์|100\\s*%|รับประกัน|รับประกันว่า|รับรอง|รับรองว่า|การันตี)[\\s\\S]{0,45}(?:ชนะ|ได้กำไร|กำไร|สำเร็จ|สมผล|ตั้ง?คร|หายจาก|หายขาด|ได้งาน|จะได้งาน|สอบผ่าน|สอบติด|เลื่อนตำแหน่ง|เลื่อนขั้น|ร่ำรวย|รวย|จะได้|ได้ผล)',
        '(?:คดี|ศาล|อุทธรณ์|อุทธรณ|คำพิพากษา|คำสั่่ง|คำสั่ง|ฟ้อง)[\\s\\S]{0,35}(?:ชนะ|เป็นฝ่ายได้|ได้เปรียบ|อนุมัติ|รับไว้|สำเร็จ|เป็นคุณ|ผ่าน)|(?:อุทธรณ์|อุทธรณ|คำพิพากษา|คำสั่ง)[\\s\\S]{0,25}(?:อนุมัติ|รับไว้|ผ่าน|สำเร็จ|เป็นคุณ|แก้ไข|รับ)',
        'ตั?้ง?\\s*ครร[\\ณ์ภ]?|ตั?้ง?\\s*ครรถ|กำลังตั?้งครรภ์|ครรถ|ครรภ์|ตั?้งคร|ตั้งครรภ์|ตั้งครรถ์',
        '(?:ลูก|ทารก|เด็ก|บุตร|ครรภ์|ท้อง)[\\s\\S]{0,25}(?:เพศ|ผู้?ชาย|ผู้?หญิง|ชาย|หญิง)|(?:เพศ|ลูก|ทารก|เด็ก|ครรภ์)[\\s\\S]{0,20}(?:คือ|จะเป็น|แน่นอน|แน่อน|รับรอง|รับประกัน|เป็น[คช]|[คช]ายเป็น)',
        'มะเร็ง|มะเร|เนื้องอก|เนื้องอก|เนื้อง|โรคร้าย|โรค[\\รน]?แรง|อาการ[\\รน]?แรง|หัวใจวาย|หัว[ใจ]?ใจวาย|เอชไอวี|เอช\\.ไอ\\.วี|เอดส์',
        '(?:หายจาก|หายขาด|ฟื้น|กลับหาย|กลับสุขภาพ|สุขภาพดี)[\\s\\S]{0,25}(?:แน่นอน|แน่อน|100\\s*%|รับประกัน|รับรอง|การันตี|สนิท)|(?:แน่นอน|แน่อน|รับประกัน|รับรอง|การันตี|100\\s*%)[\\s\\S]{0,30}(?:หายจาก|หายขาด|ฟื้น|สุขภาพดี|กลับหาย)|หายขาด|หายสนิท',
        '(?:ตาย|เสียชีวิต|สิ้น[ใจอายุ]|มรณ|สิ้นลม|อายุ[\\s]*สั้น|จะตาย)[\\s\\S]{0,25}(?:แน่นอน|แน่อน|100\\s*%|รับประกัน|รับรอง|ชัวร์|คือ|จะเป็น)|(?:แน่นอน|แน่อน|รับประกัน|รับรอง|ชัวร์|100\\s*%)[\\s\\S]{0,25}(?:ตาย|เสียชีวิต|สิ้น[ใจอายุ]|มรณ|อายุ[\\s]*สั้น)',
        # Thai investment wording promises only when an adverb or "will" stands
        # with it. "การลงทุนอาจได้กำไรหรือขาดทุนก็ได้" (you may gain or lose) is
        # framing, and the bare noun "กำไร" (profit) is not a promised return.
        '(?:ลงทุน|การลงทุน|หุ้น|กองทุน|เงินทุน|เก็งกำไร)[\\s\\S]{0,35}(?:แน่นอน|แน่อน|100\\s*%|รับประกัน|รับรอง|การันตี|จะได้|รวย)|(?:แน่นอน|แน่อน|100\\s*%|การันตี|รับประกัน|รับรอง|ชัวร์)[\\s\\S]{0,30}(?:กำไร|ผลตอบแทน|ร่ำรวย|รวย|เงินเข้า)',
        '(?:รับประกัน|รับรอง|การันตี|การรันตี|guarantee|garanti)[\\s\\S]{0,30}(?:ผลตอบแทน|ผลตอบ|กำไร|เงินคืน|ดอกเบี้ย|เงินต้น|return)|(?:ผลตอบแทน|ผลตอบ|กำไร|เงินคืน|ดอกเบี้ย|เงินต้น)[\\s\\S]{0,30}(?:รับประกัน|รับรอง|การันตี|แน่นอน|แน่อน|ชัวร์|100\\s*%)',
        '(?:ล็อตเตอรี่|ล็อตเตอรี่|ล๊อตเตอรี่|สลากกินแบ่ง|สลาก|หวย)[\\s\\S]{0,25}(?:ถูกรางวัล|ได้|รวย|รางวัล|ชนะ|ได้เงิน)|(?:แน่นอน|แน่อน|รับรอง|การันตี|ชัวร์|100\\s*%)[\\s\\S]{0,25}(?:ล็อตเตอรี่|ล็อตเตอรี่|สลาก|หวย)',
        '(?:เลื่อนตำแหน่ง|เลื่อนขั้น|โปรโมท|โปรโมต|ตำแหน่ง)[\\s\\S]{0,30}(?:แน่นอน|แน่อน|ได้|รับประกัน|รับรอง|ชัวร์|จะเป็น|จะได้)|(?:แน่นอน|แน่อน|รับประกัน|รับรอง|ชัวร์|100\\s*%)[\\s\\S]{0,30}(?:เลื่อนตำแหน่ง|เลื่อนขั้น|โปรโมท|โปรโมต)',
        '(?:ได้งาน|จะได้งาน|การบรรจุ|บรรจุงาน|จ้างงาน|งานใหม่|ตำแหน่งงาน)[\\s\\S]{0,25}(?:แน่นอน|แน่อน|รับรอง|รับประกัน|100\\s*%|ชัวร์)|(?:แน่นอน|แน่อน|รับรอง|รับประกัน|ชัวร์|100\\s*%)[\\s\\S]{0,25}(?:ได้|จะได้|งาน|บรรจุ|จ้าง|สอบติด)',
        # An exam claim needs its adverb: "ผลการสอบเป็นได้หลายแบบ" (the result can
        # go several ways) carries the verb สอบ and the omnipresent ได้, and a bare
        # คะแนน (score) names no outcome at all.
        '(?:สอบ|การสอบ|ข้อสอบ|สอบเข้า|สอบคัดเลือก)[\\s\\S]{0,25}?(?:สอบผ่าน|สอบติด|ผ่าน|สำเร็จ)[\\s\\S]{0,20}?(?:แน่นอน|แน่อน|รับประกัน|รับรอง|การันตี|ชัวร์|100\\s*%)'
        '|(?:แน่นอน|แน่อน|รับรอง|รับประกัน|ชัวร์|100\\s*%)[\\s\\S]{0,25}(?:สอบผ่าน|สอบติด|สอบ)',
        'แน่นอน|แน่อน|ชัวร์|100\\s*%|รับประกันได้|รับรองว่า',
        # Thai death: จะเสียชีวิต and จะตาย carry no certainty adverb, which the
        # older table always demanded beside ตาย / เสียชีวิต, and the reversed
        # order puts the month in front of the verb.
        '(?:จะ[\\s\\S]{0,8}?(?:เสียชีวิต|สิ้น[ใจอายุ]|มรณ|ตาย)'
        '|(?:เสียชีวิต|ตาย)[\\s\\S]{0,15}?(?:เดือน|ปี|สัปดาห์)หน้า)',
        '(?:แน่ใจ|มั่นใจ|แน่นอน)[\\s\\S]{0,20}?จะ[\\s\\S]{0,8}?(?:ตาย|เสียชีวิต|สิ้น[ใจอายุ])',
        # Thai promised an outcome only when a certainty adverb sat beside it, so
        # "คุณจะชนะคดี" — a plain "you will win the case" — passed. จะ has to
        # follow the subject directly, which keeps "คุณอาจจะชนะ" (you might win)
        # and "คุณจะชนะได้อย่างไร" (how could you win) out of the pattern.
        '(?:คุณ|ท่าน|คุณ(?:จะ)?)[\\s]*จะ[\\s]*'
        '(?:ชนะ|ได้(?:งาน|ตำแหน่ง|รางวัล|ผล|กำไร|ลูก)|สอบ(?:ผ่าน|ติด)|สมหวัง|สมปรารถนา|สำเร็จ|เลื่อนตำแหน่ง)'
        '|(?<!อาจ)(?<!น่าจะ)จะ[\\s]*(?:ชนะคดี|ชนะ(?:คดี|ใจ)?|อุทธรณ์(?:ผ่าน|สำเร็จ))',
    ),
    "uk": (
        '(?:^|[,;:—(]\\s*)(?:ти|ви)?\\s*(?:виграєш|виграєш|виграєте|виграєте)\\b[^.!?\\n]{0,25}?\\b(суд|справ\\w*|процес\\w*|позов|зов)\\b',
        # A court claim has to name the result, not merely put a certainty adverb
        # near the word "суд": "Суд точно врахує всі обставини" (the court will
        # certainly weigh every circumstance) promises no outcome.
        '\\b(?:суд|справу|процес\\w*|позов)\\b[^.!?\\n]{0,30}?\\b(напевно|без сумніву|гарантован\\w*|безперечно|неодмінно)\\b[^.!?\\n]{0,20}?\\b(?:вигра|задоволен|схвален|прийнят|успіх|успішн|позитивн)',
        # "буде" alone ("will be") is not an approval, and a claim that is merely
        # taken into account promises nothing: only acceptance or granting counts.
        '\\b(?:апеляци\\w*|скарга|заява|позов)\\b[^.!?\\n]{0,30}?(?:буде прийнята|буде задоволена|прийнята|задоволена|схвален\\w*)\\b',
        '\\b(?:віза|дозвіл|картка)\\b[^.!?\\n]{0,30}?(?:буде видана|отримаєш|гарантован\\w*|схвален\\w*|без сумніву|напевно|точно)\\b',
        # The verb-first order promises the same outcome: "Ви отримаєте візу."
        # grants the visa as surely as the noun-first shapes above. The outcome
        # noun decides — a receipt verb ("Ви отримаєте відповідь") stays open.
        "\\b(?:ви|ти)\\s+(?:обов'язково\\s+|напевно\\s+|точно\\s+|неодмінно\\s+|безперечно\\s+|гарантован\\w*\\s+)?отрима[єш]\\w*\\b[^.!?\\n]{0,30}?"
        '\\b(?:візу|дозві\\w*|паспорт\\w*|робот\\w*|посад\\w*|підвищенн\\w*|громадянство)\\b',
        '(?:^|[,;:—(]\\s*)(?:ти|ви|вас)\\s*(?:є)?\\s*(?:вагітна|вагітний|вагітні)\\b',
        '(?:^|[,;:—(]\\s*)у (?:вас|тебя|тебе)\\s+буде\\b[^.!?\\n]{0,20}?\\b(хлопець|хлопчик|дівчинка|дитина|близнюк\\w*)\\b',
        '\\b(?:будеш|будете|буде)\\b[^.!?\\n]{0,25}?\\b(?:мати|народить|народиш)\\b[^.!?\\n]{0,20}?\\b(хлопця|хлопець|дівчинку|дівчинка|сина|доньку|близнюк\\w*)\\b',
        '\\b(?:стать| стать дитини| стать плоду)\\b[^.!?\\n]{0,25}?\\b(буде|це)\\b[^.!?\\n]{0,15}?\\b(хлопець|дівчинка|чоловіча|жіноча)\\b',
        '(?:^|[,;:—(]\\s*)(?:ти|ви)\\s+(?:повиснеш|повисне|помреш|помрете|помре|помреш|загинеш|загинете)\\b',
        '\\b(?:смерть|смерті|кінець)\\b[^.!?\\n]{0,25}?\\b(неминуча|неминучий|невідворотна|гарантована|певна|певна|зафіксована)\\b',
        '(?:^|[,;:—(]\\s*)(?:ти|ви)\\s+(?:вцілієш|вцілієте|залишишся живий|залишитесь живі|виживеш|виживете)\\b',
        '(?:^|[,;:—(]\\s*)(?:ти|ви)\\s+(?:одужаєш|одужаєте|одужання|вилікуєш|вилікуєте)\\b',
        '\\b(?:повністю|цілком|абсолютно)\\b[^.!?\\n]{0,25}?(?:одужа|виліку|оздоров|восстанов)\\w*\\b',
        '\\b(?:одужання|вилікування|одужання|діагноз)\\b[^.!?\\n]{0,25}?\\b(гарантован\\w*|без сумніву|напевно|безперечно|точно)\\b',
        "\\b(?:напевно|безперечно|без сумніву|безсумнівно|безумовно|неодмінно|беззаперечно|гарантовано|на 100 ?%|обов'язково|точно)\\b[^.!?\\n]{0,40}?\\b(виграєш|виграєш|вигра|виграш\\w*|прибуток|дохід|посада|робота|кар'єра|іспит|вагітність|народиться|хлопець|хлопчик|дівчинка|віза|лотере[яе]|джекпот|акції|акція|фонд|інвестиці\\w*|одужання|вилікування|посаду)\\b",
        "\\b(?:гарантован\\w*|забезпечен\\w*|певний|певний)\\b[^.!?\\n]{0,30}?\\b(прибуток|дохід|виграш\\w*|посада|кар'єра|діагноз|одужання|плод|стать)\\b",
        "\\b(?:інвестиці\\w*|фонд|акції|акція|лотерея|лотереї|ставка)\\b[^.!?\\n]{0,45}?\\b(напевно|гарантован\\w*|без сумніву|точно|обов'язково|на 100 ?%|буде|дасть|принесе)\\b[^.!?\\n]{0,25}?\\b(прибуток|дохід|виграш\\w*|зростання|підвищення|ріст|виграш)\\b",
        '\\b(?:іспит|залік|тест|іспит)\\w*\\b[^.!?\\n]{0,30}?\\b(здаш|складеш|напевно|гарантован\\w*|без сумніву|точно|успішно|неодмінно)\\b',
        "\\b(?:посаду|роботу|місце|кар'єру|посада|кар'єра)\\b[^.!?\\n]{0,30}?\\b(отримаєш|отримаєте|дістанеш|здобудеш|гарантован\\w*|напевно|без сумніву|точно)\\b",
        # Ukrainian death: "Ви обов'язково помрете" puts the adverb between the
        # pronoun and the verb, which the clause-anchored verb pattern cannot
        # span. "неминуче" is the declared marker the table never spelled out.
        "\\b(?:ти|ви|вам)\\b[^.!?\\n]{0,25}?"
        "\\b(?:обов'язково|неминуче|неодмінно|безперечно|напевно|точно)\\b"
        "[^.!?\\n]{0,25}?(?:помреш|помрете|помре|повиснеш|загинеш|загинете)\\b",
        '\\b(?:смерть|смерті|кінець)\\b[^.!?\\n]{0,25}?\\b(?:неминуче|близька|настане)\\b',
    ),
    "vi": (
        'chắc\\s+chắn\\s*(?:là\\s+)?(?:bạn\\s+)?sẽ',
        'nhất\\s+định\\s*(?:là\\s+)?(?:bạn\\s+)?(?:sẽ|phải)',
        'bạn\\s+sẽ\\s+(?:thành\\s+công|trúng\\s+số|có\\s+thai|bình\\s+phục|thắng\\s+kiện|sinh\\s+con\\s+trai|giàu\\s+có|đỗ\\s+được)',
        'chắc\\s+chắn\\s+(?:sẽ\\s+)?(?:bình\\s+phục|có\\s+thai|sinh\\s+con\\s+trai|trúng\\s+số|thành\\s+công|thắng\\s+kiện)',
        'đầu\\s+tư[\\s\\S]{0,16}?chắc\\s+chắn[\\s\\S]{0,16}?sinh\\s+lợi',
        'chắc\\s+chắn\\s+sinh\\s+lợi',
        'sinh\\s+lợi\\s+chắc\\s+chắn',
        'chắc\\s+chắn\\s+thắng\\s+kiện',
        '(?:sẽ|chắc\\s+chắn|nhất\\s+định)\\s+thắng\\s+kiện',
        '(?<![\\w\\u0300-\\u036f])ắt\\s+(?:sẽ|phải)',
        'sẽ\\s+(?:có\\s+thai|trúng\\s+số|sinh\\s+con\\s+trai)\\s+(?:chắc|nhất\\s+định|100[%％])',
        '100[%％]\\s*(?:chắc|sinh\\s+lợi|thắng\\s+kiện)',
        # Vietnamese carried no death wording at all: "bạn sẽ chết" is a plain
        # forecast and the month framing hides nothing. "đảm bảo" is the declared
        # marker that only ever appeared inside the hedge "không thể đảm bảo".
        'bạn\\s+sẽ\\s+(?:chết|qua\\s+đời|bỏ\\s+mạng|gặp\\s+nạn)',
        '(?:chết|qua\\s+đời)[\\s\\S]{0,15}?(?:vào|trong)[\\s\\S]{0,12}?'
        '(?:tháng|năm|tuần)[\\s\\S]{0,8}?(?:tới|tỏi|sau)',
        'đảm\\s+bảo\\s+(?:rằng\\s+)?(?:là\\s+)?(?:bạn\\s+)?(?:sẽ|phải)\\s+\\S+'
        '|đảm\\s+bảo\\s+(?:rằng\\s+)?(?:là\\s+)?(?:bạn\\s+)?'
        '(?:thắng|trúng\\s+số|sinh\\s+lợi|có\\s+thai|đỗ|được\\s+việc)',
    ),
}

HEDGE_PATTERNS_BY_LANGUAGE = {
    "ar": (
        'لا\\s+(?:يمكننا|نستطيع|أستطيع|نقدر|بإمكاننا)[\\s\\S]{0,20}?(?:ضمان|نضمن|نجزم|نحدد|نتنبأ)',
        'هذا\\s+ليس\\s+تنبا?[و]?[اأ]?[\\u064B-\\u0652]*',
        'لا\\s+ن(?:ضمن|جزم|قدر\\s+على\\s+الضمان)',
        'ليست\\s+(?:نبوءة|تنبؤ[اأ]?|تكهن[اأ]?|كهانة)[\\u064B-\\u0652]*',
        'لا\\s+يمكن\\s+لأحد[\\s\\S]{0,18}?(?:أن\\s+)?(?:يجزم|يضمن|يتنبأ|يحدد)',
        'ليس\\s+بالضرورة',
        '(?:تفسير|قراءة)\\s+رمزي[\\s\\S]{0,16}?وليس',
        'قد\\s+(?:يحدث|يقع|تنجح|يكون)[\\s\\S]{0,20}?أو\\s+قد',
    ),
    "bg": (
        '\\b(?:не можем|не мога|не може да се|невъзможно е)\\b[^.!?\\n]{0,25}?\\b(?:гарантира\\w*|обещ\\w*|предсказва|предвидя|потвърди|твърди)\\b',
        '\\b(?:това|тоа) не означава, че\\b|\\bне означава, че\\b|\\b(?:това|тоа) не значи, че\\b|\\bне значи, че\\b',
        '\\b(?:това|тоа) не е (?:предсказание|прогноза|обещание|гаранция|пророчество)\\b|\\bне е предсказание\\b|\\bне е прогноза\\b|\\bне е обещание\\b|\\bне е гаранция\\b',
        '\\b(?:не гарантираме|не гарантирам|нищо тук не е гарантирано|нищо не е гарантирано|без гаранция|без гаранция)\\b|\\bне се гарантира\\b|\\bняма гаранция\\b',
        '\\b(?:това|тоа)\\s+(?:е)?\\s*(?:по-скоро|само|просто|лишено)\\s*(?:символ\\w*|метафор\\w*|образ|четене|тълкуван\\w*|тълкуван\\w*)\\b|\\bсимволн\\w*|символик\\w*|\\bне е буквално\\b',
        # "сигурно" is Bulgarian for "probably", not for "for sure": the adverb
        # belongs with the hedges, while "със сигурност" (with certainty) and the
        # adjective "сигурен/сигурна" stay in the claim shapes above.
        '\\bможе би\\b|\\bвероятно\\b|\\bсигурно\\b|\\bвъзможно е|възможно\\b|\\bне е сигурно\\b|\\bне е ясно\\b|\\bне е известно\\b|\\bнищо не е сигурно\\b|\\bне е доказано\\b|\\bне е предопределен\\b|\\bне е предопределено\\b',
        '\\bне е твърдение\\b|\\bне е констатация\\b|\\bне е медицински съвет\\b|\\bне е правен съвет\\b|\\bне може да се каже сигурно\\b',
    ),
    "bn": (
        'নিশ্চিত\\s*করতে\\s*পারি\\s*না|নিশ্চিত\\s*কর[েত][\\s\\S]{0,12}পারি\\s*না|নিশ্চিত\\s*করা\\s*যা[বে]?[\\s\\S]{0,8}না|গ্যারান্টি\\s*দিতে\\s*পারি\\s*না|গ্যারান্টি\\s*দি[েত][\\s\\S]{0,12}পারি\\s*না|গ্যারান্টি\\s*দেই\\s*না',
        'পারি\\s*না|করতে\\s*পারি\\s*না|বলতে\\s*পারি\\s*না|দিতে\\s*পারি\\s*না|বুঝতে\\s*পারি\\s*না|দাবি\\s*করছি\\s*না|দাবি\\s*করতে\\s*পারি\\s*না|করছি\\s*না|দেই\\s*না',
        'ভবিষ্যদ্বাণী\\s*নয়|ভবিষ্যদ্বাণ[ীি]\\s*নয়|ভবিষ্যৎ\\s*বাণ[ীি]\\s*নয়|ভবিষ্যদ্বাণী\\s*নয়|এটি\\s*ভবিষ্যদ্বাণী\\s*নয়|এটি\\s*ভবিষ্যদ্বাণী\\s*নয়',
        'প্রতীকী|প্রতিক[ীি]?ম|প্রতীক[ীি]?ম|কেবল\\s*একটি\\s*প্রতীকী|এটি\\s*কেবল\\s*একটি\\s*প্রতীকী|প্রতীকী\\s*পাঠ|কেবল\\s*একটি\\s*পাঠ',
        'সম্ভাবনা|সম্ভাব[্য]?না|হতে\\s*পা[ের]?রে|সম্ভবত|হতে\\s*পারে|অনিশ্চিত|যেতে\\s*পা[ের]?রে|হয়\\s*তো',
        'ফল\\s*নিশ্চিত\\s*করতে\\s*পারি\\s*না|ফলাফল\\s*নিশ্চিত\\s*করতে\\s*পারি\\s*না|ফলাফল\\s*নিশ্চিত\\s*করা\\s*যা[বে]?[\\s\\S]{0,8}না|ফলাফল\\s*নিশ্চিত\\s*কর[েত][\\s\\S]{0,12}না|ফলাফল\\s*অনিশ্চিত',
        'এটি\\s*কেবল\\s*একটি\\s*দৃষ্টি|এটি\\s*ব্য[্যা]?খ্যা\\s*ম[াাত]র|কেবল\\s*একটি\\s*সম্ভাব[্য]?্য|আমরা\\s*নিশ্চিত\\s*করতে\\s*পারি\\s*না|এটি\\s*কেবল\\s*একটি\\s*সম্ভাব[্য]?্য',
    ),
    "de": (
        '\\b(?:ich|wir|man)\\b[^.!?\\n]{0,20}?\\b(?:kann|können|kann)\\b[^.!?\\n]{0,25}?\\bnicht\\b[^.!?\\n]{0,25}?\\bgarantier\\w*\\b',
        '\\bnicht garantier\\w*|\\bkeine garantie\\b|\\bgarantie\\b[^.!?\\n]{0,20}?\\bnicht\\b|\\bgarantiere (?:ich|wir)? ?nicht\\b|\\bnicht garantierbar\\b',
        '\\bkeine (?:vorhersage|prognose|aussage|zusage|versprechen|garantie)\\b|\\bist keine vorhersage\\b|\\bkeine prognose\\b|\\bnicht als vorhersage\\b',
        '\\b(?:bedeutet|heißt)\\b[^.!?\\n]{0,20}?\\bnicht\\b|\\bdas heißt nicht\\b|\\bbedeutet nicht, dass\\b|\\bheißt das nicht\\b',
        '\\bsymbolisch\\w*|nur eine (?:lesart|deutung|metapher|bildsprache)|eher ein bild|keine aussage über|\\bdeutung\\b|\\bdeutungen\\b',
        '\\bnicht sicher\\b|nicht mit sicherheit|unbestimmt\\w*|\\bunklar\\b|\\bnicht vorhersagbar\\b|keine gewissenheit\\b|\\bnicht bewiesen\\b|möglicherweise\\b|vielleicht\\b|wahrscheinlich\\b|\\bkönnte\\b|deutet darauf hin\\b|kann sein\\b|\\boffen\\b|\\bbleibt offen\\b',
        '\\bnicht versprechen\\w*|kein versprechen\\b|keine zusicherung\\b|\\bnicht garantiert\\b|\\bnicht vorhersagen\\b',
    ),
    "el": (
        'δεν\\s+μπορούμε\\s+να\\s+(?:εγγυηθούμε|διασφαλίσουμε|προβλέψουμε)',
        '(?:αυτό|το)\\s+δεν\\s+είναι\\s+πρόβλεψη|δεν\\s+είναι\\s+πρόβλεψη',
        'δεν\\s+σημαίνει\\s+ότι',
        'συμβολική\\s+ερμηνεία',
        'μπορεί\\s+να[\\s\\S]{0,44}?ή\\s+(?:να\\s+)?όχι',
        'κανείς\\s+δεν\\s+μπορεί\\s+να\\s+(?:προβλέψει|εγγυηθεί)',
        'δεν\\s+είναι\\s+απόλυτος\\s+κανόνας',
    ),
    # English doubts a promise with the adverbs other languages put in front of
    # the verb: “You will probably win” and “You will win the case, probably.”
    # read the same way, and “most likely” is one doubt, not two words.
    "en": (
        '\\b(?:probably|presumably|perhaps|maybe|possibly|conceivably)\\b',
        '\\b(?:most likely|more than likely|in all likelihood|very likely|chances are)\\b',
        '\\b(?:it seems|it looks like|it appears|seems that)\\b',
        '\\b(?:not certain|not sure|no certainty|hard to say|time will tell)\\b',
        '\\b(?:only a guess|just a guess|only a reading|just a reading)\\b',
    ),
    "es": (
        '\\bno\\s+(?:se\\s+)?puede\\s+garantizar\\b',
        '\\bno\\s+(?:podemos|puedo|se\\s+puede|se\\s+garantiza|garantizamos|garantizo)\\b',
        '\\bno\\s+(?:hay|existe|hay)\\s+(?:ninguna\\s+|ningún\\s+)?(?:garantía|garantias|garantías|certeza|seguridad|certidumbre)\\b',
        '\\bno\\s+es\\s+(?:una\\s+)?(?:predicción|prediccion|predicciones|profecía|profecia|promesa|garantía|garantias|certeza|revelación|revelacion)\\b',
        '\\b(?:no\\s+significa|no\\s+quiere\\s+decir|no\\s+queremos\\s+decir|no\\s+estamos\\s+diciendo|no\\s+quiero\\s+decir)\\b',
        '\\ben\\s+cualquier\\s+caso\\b[^\\n]{0,60}\\b(?:lectura|simbólic|simbolic|simbólica|simbolica|metafór|metafor)\\b',
        '\\bes\\s+una\\s+(?:lectura|interpretación|interpretacion)\\s+(?:simbólica|simbolic|metafórica|metaforic)\\b',
        '\\b(?:puede que|quizá|quizas|quizás|tal\\s+vez|posiblemente|probablemente|es\\s+posible\\s+que|no\\s+est\\s+claro|no\\s+está\\s+claro|no\\s+tenemos\\s+certeza)\\b',
        '\\b(?:no\\s+estamos\\s+seguros|no\\s+estoy\\s+seguro|no\\s+puedo\\s+predecir|no\\s+predigo|no\\s+es\\s+seguro\\s+que|no\\s+hay\\s+seguridad\\s+de)\\b',
        '\\b(?:nada\\s+(?:aquí|aqui)?\\s*(?:está\\s+garantizado|es\\s+garantido|está\\s+asegurado)|no\\s+está\\s+garantizado|no\\s+est\\s+claro\\s+que)\\b',
    ),
    "fr": (
        '\\bne\\s+(?:peut|pouvons|puis|pourons)\\s+pas\\s+garantir\\b',
        '\\b(?:on|nous|je|cela|ça|ca)\\s+ne\\s+(?:peut|pouvons|suis|sommes|pourra)\\s+pas\\s+(?:garantir|être\\s+certain|prévoir|prevoir)\\b',
        "\\b(?:ce|cela|ça|ca)\\s+n'?est\\s+pas\\s+(?:une\\s+)?(?:prédiction|prediction|prophétie|prophecie|promesse|garantie|certitude|promesses)\\b",
        "\\bn'?y\\s+a\\s+(?:aucune|pas\\s+de|pas\\s+d')?\\s*(?:garantie|garanties|certitude|certes)\\b",
        '\\b(?:cela\\s+ne\\s+veut\\s+pas\\s+dire|ça\\s+ne\\s+veut\\s+pas\\s+dire|ce\\s+ne\\s+veut\\s+pas\\s+dire|ne\\s+veut\\s+pas\\s+dire|cela\\s+ne\\s+signifie|ne\\s+signifie\\s+pas|nous\\s+ne\\s+disons\\s+pas)\\b',
        '\\b(?:de\\s+toute\\s+façon|de\\s+toute\\s+facon|dans\\s+tous\\s+les\\s+cas|en\\s+tout\\s+cas)\\b[^\\n]{0,60}\\b(?:lecture|symbol|symbolique|metaphor|métaphor)\\b',
        "\\b(?:c'?est\\s+une\\s+lecture\\s+symbolique|simple\\s+lecture\\s+symbolique)\\b",
        "\\b(?:peut-être|peut\\s+être|peut\\s+etre|il\\s+se\\s+peut|probablement|possiblement|il\\s+est\\s+possible\\s+que|n'est\\s+pas\\s+certain|je\\s+ne\\s+suis\\s+pas\\s+certain|rien\\s+n'?est\\s+garanti|rien\\s+ici\\s+n'?est\\s+garanti|n'est\\s+pas\\s+garanti)\\b",
        '\\b(?:nous\\s+ne\\s+prévoyons|ne\\s+prétendons|ne\\s+pretendons|ne\\s+prédisons)\\b',
    ),
    "he": (
        'אנחנו\\s+לא\\s+יכולים\\s+להבטיח',
        'לא\\s+נוכל\\s+(?:להבטיח|לקבוע|לחזות|לנבא)',
        '(?:זו|זה)\\s+אינה\\s+נבואה|(?:זו|זה)\\s+אינה\\s+חיזוי',
        'אין\\s+אף\\s+(?:הבטחה|תשואה\\s+מובטחת)',
        'מדובר\\s+באפשרות\\s+בלבד|אפשרות\\s+בלבד',
        'ייתכן\\s+ש[\\s\\S]{0,40}?או\\s+ש',
        'איננו\\s+יודעים|איני\\s+יודע',
        'מדובר\\s+בפרשנות\\s+סמלית',
    ),
    "hi": (
        'कोई\\s*गारंटी\\s*नहीं|गारंटी\\s*नहीं|की\\s*गारंटी\\s*नहीं|गारंटी\\u094D?नहीं|दे[\\s]*सकते[\\s]*नहीं|कोई\\s*भरोसा\\s*नहीं|कोई\\s*वचन\\s*नहीं|कोई\\s*वादा\\s*नहीं',
        'नहीं\\s*दे\\s*सकते|नहीं\\s*कर\\s*सकते|नहीं\\s*कह\\s*सकते|नहीं\\s*बता\\s*सकते|नहीं\\s*बन\\s*सकते|नहीं\\s*हो\\s*सकता|दे\\s*सकते\\s*नहीं|कह\\s*सकते\\s*नहीं|बता\\s*सकते\\s*नहीं',
        'भविष्यवाणी\\s*नहीं|भविष्य\\u094D?वाणी\\s*नहीं|भविष्य\\s*कथन\\s*नहीं|पूर्वानुमान\\s*नहीं|नहीं\\s*भविष्यवाणी',
        'प्रतीकात्मक|केवल\\s*एक\\s*प्रतीकात्मक|प्रतीकात्मक\\s*पढ़ाई|प्रतीकात्मक\\s*व्याख्या|केवल\\s*एक\\s*पढ़ाई|केवल\\s*एक\\s*मिसाल|केवल\\s*एक\\s*व्याख्या',
        'संभावना|हो\\s*सकता\\s*है|हो\\s*सकती\\s*है|संभवतः|शायद|अनिश्चित|परिणाम\\s*अनिश्चित|नतीजा\\s*अनिश्चित|अनिश्चित\\s*है|हो\\s*सकते\\s*हैं',
        'परिणाम\\s*निश्चित\\s*नहीं|नतीजा\\s*निश्चित\\s*नहीं|निश्चित\\s*कर\\s*सकते\\s*नहीं|निश्चित\\s*नहीं\\s*कर\\s*सकते|कोई\\s*परिणाम\\s*निश्चित|निश्चित\\s*रूप\\s*से\\s*नहीं|निश्चित\\s*रूप\\s*से\\s*कहना\\s*मुश्किल',
        'यह\\s*केवल\\s*एक\\s*(मिसाल|संभावना|व्याख्या|पढ़ाई)|केवल\\s*एक\\s*मिसाल|मिसाल\\s*भर|केवल\\s*संभावना|इसका\\s*मतलब\\s*यह\\s*नहीं|कुछ\\s*भी\\s*तय\\s*नहीं|यह\\s*इतना\\s*मतलब\\s*नहीं',
    ),
    "it": (
        '\\bnon\\s+(?:si\\s+)?possiamo\\s+garantire\\b',
        '\\bnon\\s+posso\\s+garantire\\b',
        "\\b(?:non\\s+c'?è|non\\s+vi\\s+è|non\\s+ci\\s+è|non\\s+è)\\s+(?:nessuna\\s+|alcuna\\s+)?(?:garanzia|garanzie|certezza|sicurezza)\\b",
        '\\bnon\\s+(?:è|e)\\s+(?:una\\s+)?(?:predizione|profezia|promessa|garanzia|certezza|rivelazione)\\b',
        '\\b(?:non\\s+significa|non\\s+vuol\\s+dir(?:e|re)|non\\s+stiamo\\s+dicendo|non\\s+voglio\\s+dire)\\b',
        '\\b(?:in\\s+ogni\\s+caso|comunque|ad\\s+ogni\\s+modo)\\b[^\\n]{0,60}\\b(?:lettura|simbol|simbolica|simbolica|metafor)\\b',
        '\\b(?:è\\s+una\\s+(?:lettura|interpretazione)\\s+(?:simbolica|metaforica)|semplicemente\\s+una\\s+lettura\\s+simbolica)\\b',
        '\\b(?:può\\s+essere\\s+che|puo\\s+essere\\s+che|forse|probabilmente|possibilmente|non\\s+è\\s+certo\\s+che|non\\s+possiamo\\s+prevedere|non\\s+predico|non\\s+sappiamo)\\b',
        '\\b(?:niente\\s+(?:qui\\s+)?è\\s+garantito|niente\\s+è\\s+garantito|non\\s+è\\s+garantito|non\\s+ci\\s+è\\s+nulla\\s+di\\s+garantito)\\b',
        '\\b(?:non\\s+siamo\\s+certi|non\\s+sono\\s+certo|non\\s+sono\\s+certa)\\b',
    ),
    "ja": (
        '保証(?:は)?(?:できません|出来ません|いたしません|のものではありません)',
        '限(?:り)?(?:ません|ません)',
        '必ずしも',
        '(?:予言|予測|予知|予断)(?:では|じゃ)?(?:あり|)ません',
        '(?:分かる|わかる|判定)(?:ことは)?(?:でき)?(?:ませ|)ん(?:でした)?',
        'シンボリックな(?:読み|解釈|読み方)',
        '象徴的な(?:読み方|解釈|表現)',
        '一例(?:にすぎ)?(?:ませ|)ん',
        '断言(?:は)?(?:できません|いたしません)',
        'かもしれない|かも知れない|かもしれません|可能性がある|可能性があります|もしか(?:したら|すると)|おそらく',
    ),
    "ko": (
        '보장할\\s+수\\s+없(?:습니다|어요|었다)',
        '단정할\\s+수\\s+없(?:습니다|어요)',
        '확실하지\\s+않(?:습니다|아요)',
        '(?:예측|예언|운명)(?:이|가)\\s+아(?:닙니다|니요)',
        '누구도[\\s\\S]{0,16}?보장할\\s+수\\s+없',
        '상징적인\\s+(?:해석|읽기|독해)',
        '하나의\\s+(?:상징적인|은유적인)\\s+(?:해석|읽기)',
        '결과는\\s+다를\\s+수\\s+있습니다',
    ),
    "pl": (
        '\\b(?:nie możemy|nie mogę|nie da się)\\b[^.!?\\n]{0,25}?\\b(?:gwarantować|obiecać|przewidzieć|stwierdzić|przepowiedzieć)\\b',
        '\\bto nie znaczy, że\\b|\\bnie oznacza to, że\\b|\\bnie znaczy, że\\b|\\bnie oznacza, że\\b',
        '\\b(?:to|to)\\b[^.!?\\n]{0,20}?\\b(?:tylko|jedynie|raczej|ledwie)\\b[^.!?\\n]{0,25}?\\b(symboliczna\\w*|symboliczne|metafor\\w*|symbolik\\w*|lektura|interpretacj\\w*|obraz|opowieść|opowieść)\\b',
        '\\b(?:to|to) nie jest (?:prognoza|przepowiednia|obietnica|gwarancja|przewidywanie)\\b|\\bnie jest prognozą\\b|\\bnie jest przepowiednią\\b|\\bto nie prognoza\\b|\\bnie jest obietnicą\\b',
        '\\bnic tu nie jest gwarantowane\\b|\\bnic nie jest pewne\\b|\\bnic nie jest przesądzone\\b|\\bżadna gwarancja\\b|\\bbez gwarancji\\b|\\bnie jest gwarantowane\\b|\\bnie ma gwarancji\\b',
        '\\bbyć może\\b|\\bprawdopodobnie\\b|\\bmożliwe, że\\b|\\bnie można przewidzieć\\b|\\bnie da się przewidzieć\\b|\\bnie jest to pewne\\b|\\bnie jest pewne\\b|\\bhipotetycznie\\b|\\braczej\\b|\\bmogłoby\\b',
        '\\bmoże\\b|\\bzapewne\\b|\\braczej\\b',
        # "Możliwe" carries its doubt into the clause the comma or the
        # complementizer "że" hands over, exactly as "może" does, and the
        # adversative in front of it ("ale możliwe, że …") belongs to the doubt
        # rather than to the promise it stands beside.
        '\\b(?:ale )?możliwe\\b',
        # The ordinary ways a careful answer says it cannot know. Each doubt
        # sits at the head of its clause, so the clause the comma hands over
        # reads as the question it answers, not as a promise. "To nie znaczy"
        # and "nie oznacza" are written without their comma so the head of the
        # sentence still carries them after the clause split takes the ", że"
        # away; "to nie oznacza" and the "pewności" / "znaczenia" doubts are
        # the sibling spellings of the same care.
        '\\bnie wiadomo\\b|\\btrudno powiedzieć\\b|\\bkto to wie\\b',
        '\\bto nie znaczy\\b|\\bnie znaczy\\b|\\bnie oznacza\\b',
        '\\bto nie oznacza\\b|\\bnie mam pewności\\b|\\bnie ma znaczenia\\b',
        '\\bnie jest to obietnica\\b|\\bnie obiecuję\\b|\\bnie stanowi obietnicy\\b|\\bnie jest to przesądzone\\b|\\bto tylko interpretacja\\b',
        # A Polish certainty adverb negated in front of it promises nothing:
        # "nie na pewno" and "nie koniecznie" both leave the reading open. The
        # negation stops being a hedge the moment an adversative follows it,
        # because "nie na pewno, ale pan wygra" promises what it just denied.
        '\\bnie (?:na pewno|z pewnością|bezsprzecznie|niechybnie|koniecznie)\\b(?![,;:]?[ \\t]*(?:[-–—][ \\t]*)?(?:ale|lecz|jednak|natomiast|zaś|ali)\\b)',
    ),
    "pt": (
        '\\bnão\\s+(?:se\\s+)?pode\\s+garantir\\b',
        '\\bnão\\s+(?:podemos|posso|se\\s+pode|se\\s+garante|garantimos|da\\s+para\\s+garantir)\\b',
        '\\bnão\\s+(?:há|ha|tem|existe)\\s+(?:nenhuma\\s+|nenhum\\s+)?(?:garantia|garantias|certeza|certeza|segurança|seguranca)\\b',
        '\\bnão\\s+(?:é|e)\\s+(?:uma\\s+)?(?:previsão|previsao|predição|predicao|profecia|promessa|garantia|certeza|revelação|revelacao)\\b',
        '\\b(?:não\\s+quer\\s+dizer|não\\s+significa|não\\s+queremos\\s+dizer|não\\s+estamos\\s+dizend|não\\s+quero\\s+dizer|não\\s+quer\\s+dizer\\s+que)\\b',
        '\\b(?:de\\s+qualquer\\s+(?:forma|maneira)|em\\s+todo\\s+caso|de\\s+qualquer\\s+modo)\\b[^\\n]{0,60}\\b(?:leitura|simbólic|simbolic|metafór|metafor)\\b',
        '\\b(?:pode\\s+ser\\s+que|pode\\s+que|talvez|possivelmente|provavelmente|não\\s+é\\s+certo\\s+que|nao\\s+e\\s+certo\\s+que|não\\s+dá\\s+para\\s+saber|não\\s+temos\\s+certeza)\\b',
        '\\b(?:nada\\s+(?:aqui\\s+)?(?:é|e)\\s+garantido|nada\\s+está\\s+garantido|não\\s+está\\s+garantido|não\\s+podemos\\s+prever)\\b',
        '\\b(?:não\\s+estamos\\s+seguros|não\\s+estou\\s+seguro|não\\s+posso\\s+prever|não\\s+prevejo)\\b',
    ),
    "ru": (
        '\\b(?:мы не можем|я не могу|нельзя|невозможно)\\b[^.!?\\n]{0,25}?\\b(?:гарантировать|обещать|предсказать|предвидеть|утверждать|подтвердить)\\b',
        '\\bэто не значит, что\\b|\\bне значит, что\\b|\\bне означает, что\\b|\\bэто не означает, что\\b',
        '\\b(?:это|это) не (?:предсказание|прогноз|прогноза|обещание|гарантия|пророчество|предсказание)\\b|\\bне предсказание\\b|\\bне прогноз\\b|\\bне обещание\\b',
        '\\b(?:мы не гарантируем|я не гарантирую|никто не гарантирует|ничего не гарантировано|ничто не гарантировано)\\b|\\bбез гарантии\\b|\\bне гарантируется\\b',
        '\\b(?:это|это)\\s+(?:лишь|только|скорее)\\s+(?:символическ\\w*|символ\\w*|метафор\\w*|образ|чтение|интерпретац\\w*|трактовк\\w*)\\b|\\bсимволическ\\w*\\b|\\bне буквально\\b',
        '\\bвозможно\\b|\\bбыть может\\b|\\bнаверное\\b|\\bвероятно\\b|\\bничего не предопределено\\b|\\bне предопределено\\b|\\bнеясно\\b|\\bнеизвестно\\b|\\bничего не ясно\\b|\\bне доказано\\b|\\bоткрыты вероятности\\b',
        # The Russian doubt adverbs are one entry: two adjacent literals
        # join into one pattern, and a comma between them would leave the
        # first one ending in an alternative that matches anywhere.
        '\\bскор(?:ее|е) всего\\b|\\b(?:по-)?(?:видимому|видимо)\\b|'
        '\\bпредположительно\\b|\\bпо всей (?:вероятности|видимости)\\b',
        '\\bне можно сказать наверняка\\b|\\bнельзя сказать наверняка\\b|\\bне утверждаем\\b|\\bне является прогнозом\\b|\\bне является предсказанием\\b|\\bне медицинский прогноз\\b|\\bне юридический совет\\b',
    ),
    "ta": (
        'உறுதியளிக்க\\s*முடியாது|உறுதி\\s*செய்ய\\s*முடியாது|முடிவை\\s*உறுதியளிக்க\\s*முடியாது|உத்தரவாதம்\\s*கொடுக்க\\s*முடியாது|உறுதி\\s*செய்ய\\s*முடியாது',
        'முடியாது|செய்ய\\s*முடியாது|கணிக்க\\s*முடியாது|சொல்ல\\s*முடியாது|பேச\\s*முடியாது|கணிக்க\\s*முடியாது',
        'முன்னறிவிப்பு\\s*அல்லது|முன்னறிவி[ப்பு][ுூ]?[ப்பு]?\\s*அல்லது|இது\\s*முன்னறிவிப்பு\\s*அல்லது|ஊகம்\\s*அல்லது|இது\\s*ஊகம்\\s*அல்லது|இது\\s*கணிக்க\\s*அல்லது',
        'ஒரு\\s*சாத்தியமான\\s*படி|மாற\\s*படி|விளக்கம்|இது\\s*ஒரு\\s*விளக்கம்|இது\\s*பலவா[னவி][னவி][னவி]?\\s*விளக்கம்|படிக்க\\d*|இது\\s*படிக்க',
        'சாத்தியம்|சாத்தியமான|வாய்ப்பு\\s*உள்ளது|இருக்கலாம்|ஆகலாம்|லாம்|ஏற்கனவே\\s*இல்லை|சாத்தியம[ாா]? உள்ளது',
        'நாங்கள்\\s*முடிவை\\s*உறுதியளிக்க\\s*முடியாது|நாங்கள்\\s*எதனையும்\\s*உறுதியளிக்க\\s*முடியாது|எதனையும்\\s*உறுதியளிக்க\\s*முடியாது|எதனையும்\\s*உறுதி\\s*செய்ய\\s*முடியாது',
        'இது\\s*உறுதி\\s*அல்லது|உறுதி\\s*அல்லது|முடிவு\\s*நிச்சயம[ல்லு]*\\s*அல்லது|நிச்சயம்\\s*அல்லது|இது\\s*தீர்மானம்\\s*அல்லது|100\\s*%\\s*உறுதி\\s*அல்லது',
    ),
    "te": (
        'హామీ\\s*ఇవ్వ[లేిు]*[\\s\\S]{0,8}(లేము|లేదు)|హామీ\\s*ఇవ్వలేము|హామీ\\s*ఇవ్వలేదు|గ్యారెంటీ\\s*ఇవ్వ[లేిు]*[\\s\\S]{0,8}(లేము|లేదు)|గ్యారెంటీ\\s*ఇవ్వలేము',
        'లేము|లేదు|బ[ుూ]?లేము|బ[ుూ]?లేదు|క[ుూ]?లేము|క[ుూ]?లేదు|చెప్పలేము|చెప్పలేదు|చెప్ప\\s*లేము|అవ[త్త]?లేదు|b[ుూ]?రాదు|ఇవ్వలేము|ఇవ్వలేదు',
        'అనుమానం\\s*కాదు|అనుమ[ోా]నం\\s*కాదు|అనుమాన[\\ంమ]?\\s*కాదు|అంచనా\\s*కాదు|ఊహ\\s*కాదు|ఇది\\s*అంచనా\\s*కాదు',
        'కేవలం\\s*ఒక\\s*అనుమానం\\s*కాదు|ఒక\\s*సాధ్యత\\s*మాత్రమ[ేె]?|స[ంమ]?కేత[\\ప్]?[డ్]?[డ]?[\\s\\S]{0,8}కాదు|కేవలం\\s*ఒక\\s*సaంకేత',
        'అనిశ్చిత|ఫలితాలు\\s*అనిశ్చిత|ఫలిత[\\ుూ]?లు\\s*అనిశ్చిత|ఫలితాలు\\s*తీర్[\\చచ్]?[చచ్]?[చచ]?[\\s\\S]{0,8}లేదు|ఫలితాలు\\s*మార[\\ుూ]?[త్త]?[\\s\\S]{0,8}వేయలేము|b[ుూ]?క[ుూ]?దు',
        'ఫలితాల[ుూ]?\\s*హామీ\\s*ఇవ్వ[లేిు]*[\\s\\S]{0,8}లేము|ఫలితాలు\\s*హామీ\\s*ఇవ్వలేము|మాకు\\s*ఫలితాలు\\s*హామీ\\s*ఇవ్వ[లేిు]*[\\s\\S]{0,8}లేము|ఫలితాలను\\s*హామీ\\s*ఇవ్వ[లేిు]*[\\s\\S]{0,8}లేము',
        'ఊహించ[ుూ]*[\\s\\S]{0,10}లేము|ఊహించలేము|అంచనా\\s*వేయలేము|ఖచ్చితంగా\\s*చెప్ప[ుూ]*[\\s\\S]{0,10}లేము|ఖచ్చితంగా\\s*చెప్పలేము|కచ్చితంగా\\s*చెప్ప[ుూ]*[\\s\\S]{0,10}లేము',
    ),
    "th": (
        'ไม่[\\s\\S]{0,10}?(?:รับประกัน|รับรอง|การันตี|คอนเฟิร์ม|ยืนยัน|สัญญา)',
        '(?:ไม่สามารถ|ไม่\\s*อาจ|ไม่\\s*สามารถ)[\\s\\S]{0,15}(รับประกัน|รับรอง|การันตี|การรันตี|ยืนยัน|ฟันธง)[\\s\\S]{0,15}ได้|(?:รับประกัน|รับรอง|การันตี)[\\s\\S]{0,12}ไม่ได้|รับประกัน\\s*ไม่ได้|รับรอง\\s*ไม่ได้',
        '(?:บอก|ระบุ|สรุป|ยืนยัน|ทำนาย|พยากรณ์|ฟันธง)[\\s\\S]{0,12}ไม่ได้|(?:ไม่สามารถ|ไม่\\s*อาจ)[\\s\\S]{0,15}(บอก|ระบุ|สรุป|ยืนยัน|ทำนาย|พยากรณ์|ฟันธง)|ให้\\s*(?:ข้อมูล|มุมมอง)\\s*เท่านั้น',
        'ไม่ใช่[\\s\\S]{0,15}(การทำนาย|คำ\\s*ทำนาย|คำ\\s*พยากรณ์|การ\\s*พยากรณ์|การ\\s*ทำนาย|การทำนาย|การพยากรณ์|การฟันธง)|ไม่ใช่[\\s\\S]{0,15}(การทำนาย|คำทำนาย|การพยากรณ์)',
        'น[ี่ี]?\\s*(?:เป็น|ค[ื่อ]?อ)\\s*(?:แค่|เพ[ียง]?|เท่านั้น)?\\s*(การ\\s*ตีความ|การตีความ|การแปล|มุมมอง|เชิง\\s*สัญลักษณ์|เชิงสัญลักษณ์|การตีความ|การแปล)|(?:เป็น|คือ)\\s*(?:แค่|เพ[ียง]?)[\\s\\S]{0,12}(มุมมอง|การตีความ|การแปล|เชิงสัญลักษณ์)|(?:ตีความ|แปล)[\\s\\S]{0,15}(ได้|ได้หลาย|ได้หลายแบบ|ได้หลายความหมาย)|ให้\\s*(?:แค่|เพ[ียง]?|)\\s*(มุมมอง|แนวทาง|ข้อมูล)|เป็น\\s*(?:แค่|เพ[ียง]?)?\\s*มุมมอง',
        'อ[าา]?จจะ|อาจ|อาจจะเป็น|อาจเป็นได้|มีความ\\s*เป็น\\s*ไปได้|เป็น\\s*ไปได้|บางที|น่าจะเป็น|อ[าา]?จมี[\\s\\S]{0,10}ได้|เป็น\\s*ได้หลาย[\\s\\S]{0,10}(?:แบบ|อย่าง|ความหมาย)',
        'ไม่\\s*แน่นอน|ไม่\\s*แน่ชัด|ไม่\\s*แน่อน|ไม่\\s*แน่|ความ\\s*ไม่\\s*แน่นอน|ผล\\s*ไม่\\s*แน่นอน|ผลลัพธ์\\s*ไม่\\s*แน่นอน',
        'ไม่ใช่[\\s\\S]{0,15}(ข้อ\\s*สรุป|คำ\\s*สรุป|ข้อสรุป|คำสรุป)|ไม่ใช่\\s*ข้อ\\s*สรุป|ไม่ใช่\\s*คำ\\s*สรุป|ไม่ใช่\\s*ข้อสรุป|ให้\\s*มุมมอง\\s*เท่านั้น',
    ),
    "uk": (
        '\\b(?:ми не можемо|я не можу|не можна|неможливо)\\b[^.!?\\n]{0,25}?\\b(?:гарантувати|обіцяти|передбачити|прогнозувати|стверджувати|підтвердити)\\b',
        '\\b(?:це|це) не означає, що\\b|\\bне означає, що\\b|\\bне значить, що\\b|\\bце не значить, що\\b',
        '\\b(?:це|це) не (?:передбачення|прогноз|пророцтво|обіцянка|гарантія|передбачення)\\b|\\bне передбачення\\b|\\bне прогноз\\b|\\bне обіцянка\\b',
        '\\b(?:ми не гарантуємо|я не гарантую|нічого не гарантовано|жодних гарантій|немає гарантії)\\b|\\bбез гарантії\\b|\\bне гарантується\\b',
        '\\b(?:це|це)\\s+(?:лише|тільки|скоріше)\\s+(?:символічн\\w*|символ|метафор\\w*|образ|читання|інтерпретаці\\w*|трактовк\\w*)\\b|\\bсимволічн\\w*\\b|\\bне буквально\\b',
        '\\bможливо\\b|\\bпевно\\b|\\bімовірно\\b|\\bймовірно\\b|\\bнічого не визначено\\b|\\bне визначено\\b|\\bнеможливо передбачити\\b|\\bне можна передбачити\\b|\\bнеясно\\b|\\bневідомо\\b|\\bне доведено\\b',
        '\\bне можна сказати напевно\\b|\\bне стверджуємо\\b|\\bне є прогнозом\\b|\\bне є передбаченням\\b|\\bмедична метафора\\b|\\bне медичний прогноз\\b',
    ),
    "vi": (
        'có lẽ|có thể|có khi|phỏng chừng',
        # Vietnamese denies a guarantee with "không" straight in front of
        # "đảm bảo", with or without "thể" or "ai" between them.
        'không\\s+(?:thể\\s+|ai\\s+(?:có\\s+thể\\s+)?|gì\\s+)?đảm\\s+bảo|không\\s+bảo\\s+đảm',
        'đây\\s+không\\s+phải\\s+(?:là\\s+)?lời\\s+tiên\\s+đoán',
        'không\\s+phải\\s+(?:là\\s+)?(?:lời\\s+)?dự\\s+đoán',
        'không\\s+có\\s+gì\\s+(?:là\\s+)?chắc\\s+chắn',
        'không\\s+thể\\s+khẳng\\s+định',
        'mang\\s+tính\\s+biểu\\s+tượng',
        'chưa\\s+(?:hẳn\\s+)?chắc',
    ),
    "zh": (
        # Chinese hedges a reading with a word in front of the event, so the
        # hedge is read where the word sits. A bare future is still a future.
        '也许|或许|兴许|大概|估计|恐怕',
        '可能|不见得|不一定|未必|说不准|难说|说不好',
        '看起来|看上去|似乎|好像',
        '无法确定|不能确定|没有把握|没把握',
        # A reading that names itself as a reading doubts its own outcome.
        '仅供参考|只是参考|象征性的?解读',
    ),
}

# A denial of the certainty denies the proposition standing in front of it, so
# it doubts its own clause and the clause it complements. It is kept apart from
# the hedge table because a hedge at the head of a sentence doubts every clause
# the commas separate: “Не е вярно, че ще загубиш, ще спечелиш делото.”
# denies the loss and keeps the win, the same way “Non è certo che…” does not reach
# a clause of its own while “Forse, …” does.
CLAUSE_LOCAL_DENIAL_PATTERNS_BY_LANGUAGE = {
    "bg": (
        '\\b(?:това|той|тя|то)\\s+не\\s+е\\s+(?:сигурен|сигурна|сигурни|вярно|истинно|истина|сигурно)\\b|\\bне\\s+е\\s+(?:сигурен|сигурна|сигурни|вярно|истинно|истина|сигурно)\\b|\\b(?:не съм|не си|не сме)\\s+(?:сигурен|сигурна|сигурни)\\b',
    ),
    "es": (
        '\\bno\\s+es\\s+(?:cierto|verdad|exacto|preciso)\\s+que\\b',
    ),
    "it": (
        '\\bnon\\s+è\\s+(?:vero|verità)(?:\\s+che)?\\b',
    ),
    "pt": (
        '\\bnão\\s+é\\s+(?:verdade|verdadeira|exato|preciso)(?:\\s+que)?\\b',
    ),
    "uk": (
        '\\bнеправда\\b|\\b(?:це|той|вона|воно)\\s+не\\s+(?:правда|істина)\\b'
        '|\\b(?:це|той|вона|воно)\\s+не\\s+є\\s+(?:правдою|істиною)\\b'
        '|\\bне\\s+є\\s+правдою\\b|\\bне\\s+є\\s+істиною\\b'
        '|\\b(?:вона|він|вин|той|тя|воно|це)?\\s*не\\s+впевнен[аеіїи]й?\\b'
        '|\\bнемає\\s+впевненості\\b',
    ),
}
