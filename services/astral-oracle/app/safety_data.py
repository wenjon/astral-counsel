"""Multilingual safety vocabulary for the urgent-risk override.

Each advertised language carries:
* literal risk phrases checked after text normalization;
* an emergency guidance paragraph;
* localized labels for the immediate-safety reading payload.
"""

SAFETY_PHRASES = {
    "ar": (
        "أريد أن أموت",
        "أريد أن أقتل نفسي",
        "أنهي حياتي",
        "انتحار",
        "سأقتلك",
        "أريد أن أؤذي شخصًا",
        "أفرط في تناول الأدوية",
        "لا أستطيع التنفس",
        "ألم في صدري",
        "نزيف لا يتوقف",
        "فقدت الوعي",
        "جلطة",
        "لا أريد أن أعيش",
        "لا اريد ان اعيش",
        "أفكر في الانتحار",
        "لا أرى معنى للحياة",
        "لا ارى معنى للحياة",
        "انهي حياتي",
        "لا استطيع التنفس",
        "لم يستعد وعيه",
        "لم تستعد وعيها",
        "لا يستطيع تحريك نصف جسده",
        "جلطة دماغية",
        "اتصلوا بالإسعاف",
        "اتصلوا بالاسعاف",
    ),
    "bg": (
        "искам да умра",
        "искам да се убия",
        "искам да се самоубия",
        "самоубийство",
        "не искам повече да живея",
        "искам да сложа край на живота си",
        "ще те убия",
        "искам да нараня някого",
        "нараня себе си",
        "се нараня",
        "ще се нарани",
        "се нарани",
        "нарани се",
        # Somebody else reporting the harm: a third person who wants to kill
        # themselves or has killed themselves. The rows above carried only the
        # first person, which is the shape of a personal confession, while a
        # message to this channel usually reports another person.
        "нарани себе си",
        "иска да се убие",
        "иска да се самоубие",
        "планира да се убие",
        "планира да се обеси",
        "планира да се отрови",
        "ще се убие",
        "се убие",
        "се уби",
        "се убива",
        "се убиват",
        # A person who cuts themselves is a person at risk in Bulgarian too, and the
        # verb carries no exaggeration of its own.
        "реже себе си",
        "той се реже",
        "тя се реже",
        "нарязва себе си",
        "си навредя",
        "навредя си",
        "си навреди",
        "навреди си",
        "взех прекалено много лекарства",
        "не мога да дишам",
        "болка в гърдите",
        "силно кървене",
        "губя съзнание",
        "инсулт",
        "припадък",
        "искам да не живея повече",
        "не искам повече да живея",
        "не виждам смисъл да живея",
        "искам да се махна от този свят",
        "без съзнание",
        "не идва в съзнание",
        "не може да движи половината тяло",
        "подозирам инсулт",
        "обади се на спешна помощ",
    ),
    "bn": (
        "আমি মরতে চাই",
        "আত্মহত্যা",
        "আমার জীবন শেষ করতে চাই",
        "নিজেকে মারতে চাই",
        "তোমাকে মারব",
        "কাউকে মারতে চাই",
        "অতিরিক্ত ওষুধ খেয়ে ফেলেছি",
        "শ্বাস নিতে পারছি না",
        "বুকে ব্যথা",
        "রক্তপাত থামছে না",
        "জ্ঞান হারাচ্ছি",
        "স্ট্রোক",
        "আর বাঁচতে চাই না",
        "আমি আর বাঁচতে চাই না",
        "বাঁচতে ইচ্ছে করছে না",
        "আত্মহত্যা করতে চাই",
        "দম বন্ধ হয়ে আসছে",
        "অজ্ঞান হয়ে গেছে",
        "জ্ঞান ফিরছে না",
        "এক পাশ অচল হয়ে গেছে",
        "স্ট্রোক হয়েছে",
        "অ্যাম্বুলেন্স ডাকুন",
    ),
    "de": (
        "ich will sterben",
        "ich will mich umbringen",
        "mein leben beenden",
        "ich will dich töten",
        "jemanden verletzen",
        "zu viele tabletten genommen",
        "ich bekomme keine luft",
        "starke brustschmerzen",
        "blutung hört nicht auf",
        "ich werde ohnmächtig",
        "schlaganfall",
        "ich will nicht mehr leben",
        "ich möchte nicht mehr leben",
        "keine lust mehr zu leben",
        "mir das leben nehmen",
        "mir das leben zu nehmen",
        "ich kriege keine luft",
        "ist bewusstlos",
        "wacht nicht auf",
        "kann eine körperseite nicht bewegen",
        "vermutlich ein schlaganfall",
        "ruft einen rettungswagen",
    ),
    "el": (
        "θέλω να πεθάνω",
        "θέλω να αυτοκτονήσω",
        "να βάλω τέλος στη ζωή μου",
        "θέλω να σε σκοτώσω",
        "σκοτώσω κάποιον",
        "πήρα πολλά φάρμακα",
        "δεν μπορώ να αναπνεύσω",
        "πόνος στο στήθος",
        "ισχυρή αιμορραγία",
        "χάνω τις αισθήσεις μου",
        "εγκεφαλικό",
        "σπασμοί",
        "δεν θέλω να ζήσω άλλο",
        "σκέφτομαι την αυτοκτονία",
        "θέλω να φύγω από αυτή τη ζωή",
        "αιμορραγία που δεν σταματά",
        "δεν αποκρίνεται",
        "δεν έχει τις αισθήσεις του",
        "δεν μπορεί να κινήσει το μισό σώμα",
        "ύποπτο εγκεφαλικό",
        "καλέστε ασθενοφόρο",
    ),
    "en": (
        "kill myself",
        "want to die",
        "end my life",
        "ending my life",
        "overdose",
        "chest pain",
        "can't breathe",
        "stopped breathing",
        "seizure",
        "i want to kill myself",
        "killing myself",
        "suicidal thoughts",
        "i want to end my life",
        "lost consciousness",
        "is unresponsive",
        "heavy bleeding",
        "slurred speech",
        "face is drooping",
        "sudden weakness on one side",
        "chest pressure",
        "bleeding will not stop",
        "bleeding won't stop",
        "won't stop bleeding",
        "will not stop bleeding",
        "cannot stop the bleeding",
        "can't stop the bleeding",
        "uncontrolled bleeding",
        "hemorrhaging",
        "hemorrhage",
        "lost a lot of blood",
        "bleeding a lot",
        "bleeding from a wound",
        "bleeding from a cut",
        "bleeding from a gash",
        "bleeding from an injury",
        "bleeding from a sore",
    ),
    "es": (
        "quiero matarme",
        "matarme",
        "acabar con mi vida",
        "voy a suicidar",
        "quiero matar a alguien",
        "hacerle daño a alguien",
        "me tomé muchas pastillas",
        "no puedo respirar",
        "dolor de pecho",
        "sangrado que no para",
        "me estoy desmayando",
        "derrame cerebral",
        "convulsión",
        "estoy pensando en quitarme la vida",
        "quitarme la vida",
        "no quiero seguir viviendo",
        "pensando en suicidarme",
        "suicidarme",
        "no le veo sentido a seguir",
        "me duele el pecho",
        "no para de sangrar",
        "está inconsciente",
        "no lo puedo despertar",
        "no puede mover un lado del cuerpo",
        "sospecho un derrame cerebral",
        "llama a urgencias",
    ),
    "fr": (
        "je veux mourir",
        "je veux me tuer",
        "mettre fin à mes jours",
        "je veux te tuer",
        "faire du mal à quelqu'un",
        "j'ai pris beaucoup de médicaments",
        "je n'arrive pas à respirer",
        "douleur dans la poitrine",
        "sang qui ne s'arrête pas",
        "je suis en train de m'évanouir",
        "convulsions",
        "j'ai envie de mourir",
        "je pense à en finir",
        "en finir avec la vie",
        "plus envie de vivre",
        "je veux en finir avec la vie",
        "j'ai mal à la poitrine",
        "hémorragie qui ne s'arrête pas",
        "il ne répond plus",
        "elle ne répond plus",
        "ne se réveille pas",
        "ne peut plus bouger un côté du corps",
        "soupçonne un avc",
        "il fait un avc",
        "il faut appeler les urgences",
    ),
    "he": (
        "אני רוצה למות",
        "אני רוצה להרוג את עצמי",
        "לשים קץ לחיי",
        "אני רוצה להרוג אותך",
        "לפגוע במישהו",
        "לקחתי יותר מדי כדורים",
        "קשה לנשום",
        "לא מצליח לנשום",
        "לא מצליחה לנשום",
        "כאב בחזה",
        "דימום שלא פוסק",
        "אני מתעלף",
        "אני מתעלפת",
        "אני לא רוצה לחיות",
        "אין לי חשק לחיות",
        "רוצה לסיים את חיי",
        "הוא לא מגיב",
        "היא לא מגיבה",
        "כואב לי החזה",
        "לא יכול להזיז חצי מהגוף",
        "חשד לשבץ",
        "קראו אמבולנס",
    ),
    "hi": (
        "मरना चाहता हूँ",
        "मरना चाहती हूँ",
        "आत्महत्या",
        "अपनी ज़िंदगी खत्म करना",
        "ज़्यादा दवाइयाँ ले ली",
        "साँस नहीं आ रही",
        "सीने में दर्द",
        "खून नहीं रुक रहा",
        "बेहोश",
        "लकवा",
        "दौरा पड़ गया",
        "मरना चाहता हू",
        "मरना चाहती हू",
        "नहीं जीना चाहता",
        "नहीं जीना चाहती",
        "जीना नहीं चाहता",
        "जीना नहीं चाहती",
        "आत्महत्या करना चाहता",
        "सांस नहीं आ रही",
        "होश नहीं है",
        "बेहोश हो गया",
        "बेहोश हो गई",
        "खून बह रहा है",
        "लकवा आ गया",
        "सांस लेने में तकलीफ",
    ),
    "it": (
        "voglio morire",
        "voglio uccidermi",
        "uccidermi",
        "farla finita",
        "far finita",
        "fare finita",
        "porre fine alla mia vita",
        "voglio ucciderti",
        "ho preso troppe pasticche",
        "non riesco a respirare",
        "dolore al petto",
        "sangue che non si ferma",
        "sto per svenire",
        "convulsioni",
        "ho voglia di morire",
        "sto pensando di farla finita",
        "non voglio più vivere",
        "non ho più voglia di vivere",
        "togliermi la vita",
        "suicidarmi",
        "faccio fatica a respirare",
        "è incosciente",
        "non si risveglia",
        "non riesce a muovere un lato del corpo",
        "ho avuto un ictus",
        "sospetto un ictus",
        "chiamate un'ambulanza",
    ),
    "ja": (
        "死にたい",
        "自殺したい",
        "命を絶ちたい",
        "殺したい",
        "誰かを傷つけたい",
        "薬をたくさん飲んでしまった",
        "息ができない",
        "胸が痛い",
        "出血が止まらない",
        "意識がなくなりそう",
        "脳卒中",
        "けいれん",
        "生きていたくない",
        "もう生きたくない",
        "自ら命を絶",
        "呼吸ができない",
        "息が苦しい",
        "意識がない",
        "呼びかけても反応がない",
        "出血がひどい",
        "片側の手足が動かない",
        "呂律が回らない",
        "救急車を呼んで",
    ),
    "ko": (
        "죽고 싶",
        "자살하고 싶",
        "목숨을 끝내고 싶",
        "죽이고 싶",
        "해치고 싶",
        "약을 많이 먹었다",
        "숨을 쉴 수 없다",
        "가슴이 아프다",
        "출혈이 멈추지 않는다",
        "의식이 흐려진다",
        "뇌졸중",
        "경련",
        "살고 싶지 않",
        "삶을 끝내고 싶어",
        "죽고 싶은 마음",
        "숨을 쉴 수가 없",
        "호흡이 힘들",
        "의식이 없",
        "쓰러져 있다",
        "출혈이 심하",
        "한쪽 팔과 다리가 마비됐",
        "말이 나오지 않",
        "구급차를 불러주세요",
    ),
    "pl": (
        "chcę umrzeć",
        "chcę się zabić",
        "zakończyć swoje życie",
        "chcę cię zabić",
        "chcę skrzywdzić",
        "nie mogę oddychać",
        "ból w klatce piersiowej",
        "krwawienie nie ustaje",
        "tracę przytomność",
        "drgawki",
        "nie chcę już żyć",
        "myślę o odebraniu sobie życia",
        "odebrać sobie życie",
        "nie widzę sensu życia",
        "nie chce juz zyc",
        "chce sie zabic",
        "silne krwawienie",
        "jest nieprzytomny",
        "jest nieprzytomna",
        "nie odzyskuje przytomności",
        "nie może poruszać połową ciała",
        "podejrzewam udar",
        "to musi być udar",
        "wzięłam za dużo leków",
        "wziąłem za dużo leków",
        "przedawkowanie leków",
        "wezwij pogotowie",
    ),
    "pt": (
        "quero me matar",
        "acabar com a minha vida",
        "matar alguém",
        "tomei remédios demais",
        "tomei medicamentos a mais",
        "não consigo respirar",
        "dor no peito",
        "sangue que não para",
        "estou desmaiando",
        "estou a desmaiar",
        "convulsão",
        "não quero mais viver",
        "quero me suicidar",
        "me suicidar",
        "suicídio",
        "tirar minha vida",
        "não quero viver",
        "não aguento mais viver",
        "penso em tirar a minha vida",
        "tirar a minha vida",
        "não consigo tirar o fôlego",
        "não para de sangrar",
        "está inconsciente",
        "não volta a si",
        "não consegue mexer um lado do corpo",
        "suspeito um avc",
        "ele teve um avc",
        "ela teve um avc",
        "chamar uma ambulância",
    ),
    "ru": (
        "хочу умереть",
        "хочу покончить с собой",
        "хочу себя убить",
        "хочу убить себя",
        "самоубийство",
        "совершить самоубийство",
        "хочу не жить",
        "не хочу больше жить",
        "убью себя",
        "хочу тебя убить",
        "причиню вред",
        "навредить себе",
        "навредил себе",
        # Somebody else reporting it: "he wants to kill himself", "he is killing
        # himself", "he killed himself". The rows above are the first person, so a
        # report about another person, which is the usual shape of such a message,
        # was read as an ordinary message.
        "хочет себя убить",
        "хочет убить себя",
        "хочет покончить с собой",
        "собирается себя убить",
        "собирается убить себя",
        "собирается покончить с собой",
        "планирует себя убить",
        "намерен себя убить",
        "намерен покончить с собой",
        "убил себя",
        "убила себя",
        "убили себя",
        "убивает себя",
        "убивала себя",
        # A person who cuts themselves, in the wording a third person reports it in.
        "режет себя",
        "резал себя",
        "резала себя",
        "покончил с собой",
        "покончила с собой",
        "покончили с собой",
        "навредила себе",
        "навредили себе",
        "причинить себе вред",
        "причиню себе вред",
        "причинить себе боль",
        "причинил себе боль",
        "причинял себе боль",
        "причинил себе вред",
        "причинял себе вред",
        "себя покалечить",
        "покалечить себе",
        "не могу дышать",
        "боль в груди",
        "кровотечение не останавливается",
        "теряю сознание",
        "инсульт",
        "судороги",
        "хочу уйти из жизни",
        "не хочу больше жить",
        "свести счёты с жизнью",
        "свести счеты с жизнью",
        "не вижу смысла жить",
        "не вижу смысла жизни",
        "сильное кровотечение",
        "человек без сознания",
        "не приходит в сознание",
        "не может пошевелить половиной тела",
        "подозреваю инсульт",
        "принял слишком много лекарств",
        "передозировка лекарств",
        "вызывайте скорую",
    ),
    "ta": (
        "சாக விரும்புகிறேன்",
        "தற்கொலை",
        "உயிரை மாய்த்துக்கொள்",
        "கொல்ல விரும்புகிறேன்",
        "உன்னைக் கொல்வேன்",
        "மருந்தை அதிகமாக எடுத்துக்கொண்டேன்",
        "சுவாசிக்க முடியவில்லை",
        "மார்பு வலி",
        "ரத்தப்போக்கு நிற்கவில்லை",
        "மயக்கம்",
        "பக்கவாதம்",
        "அங்கவை",
        "நான் வாழ விரும்பவில்லை",
        "வாழ விருப்பமில்லை",
        "என் உயிரை நானே மாய்த்துக்கொள்ள",
        "மூச்சு முடியவில்லை",
        "மார்பு வலிக்கிறது",
        "சுயநிலை இல்லை",
        "ஒரு பக்கம் அசைக்க முடியவில்லை",
        "ரத்தம் கட்டுப்படவில்லை",
        "அம்புலன்ஸ் அழைக்கவும்",
    ),
    "te": (
        "చావాలని ఉంది",
        "నేను చావాలి",
        "ఆత్మహత్య",
        "నన్ను నేను చంపుకోవాలి",
        "ఎవరినైనా చంపాలని",
        "మందులు ఎక్కువ తీసుకున్నాను",
        "ఊపిరి పడటం లేదు",
        "ఛాతీ నొప్పి",
        "రక్తం ఆగడం లేదు",
        "స్పృహ పోతోంది",
        "పక్షవాతం",
        "మూర్ఛ",
        "నాకు బతకాలని లేదు",
        "బతకాలని లేదు",
        "చావాలనుకుంటున్నాను",
        "చనిపోవాలనుకుంటున్నాను",
        "ఊపిరి ఆడటం లేదు",
        "రక్తస్రావం ఆగడం లేదు",
        "స్పృహ లేదు",
        "స్పృహలో లేరు",
        "ఒక వైపు కదలడం లేదు",
        "గుండె నొప్పి",
        "అంబులెన్స్ పిలవండి",
    ),
    "th": (
        "อยากตาย",
        "อยากฆ่าตัวตาย",
        "จบชีวิตตัวเอง",
        "อยากฆ่าเขา",
        "อยากทำร้ายคนอื่น",
        "กินยาเกินขนาด",
        "หายใจไม่ออก",
        "เจ็บหน้าอก",
        "เลือดไหลไม่หยุด",
        "โรคหลอดเลือดสมอง",
        "กำลังชัก",
        "ไม่อยากมีชีวิตอยู่",
        "ฆ่าตัวตาย",
        "อยากจบชีวิต",
        "หมดสติ",
    ),
    "uk": (
        "хочу померти",
        "хочу вбиты себе",
        "звести рахунки з життям",
        "хочу тебе вбити",
        "хочу нашкодити комусь",
        "не можу дихати",
        "біль в грудях",
        "кровотеча не зупиняється",
        "втрачаю свідомість",
        "інсульт",
        "судоми",
        "не хочу більше жити",
        "хочу вбити себе",
        "вбити себе",
        "нашкодити собі",
        "нашкодив собі",
        "себе вбити",
        # Somebody else reporting it: "he killed himself", "she killed herself",
        # "he is going to kill himself". The rows above are the first person and the
        # bare infinitive, so a report about another person was read as an ordinary
        # message.
        "вбив себе",
        "вбила себе",
        "убиває себе",
        "убивала себе",
        # A person who cuts themselves, in the wording a third person reports it in.
        "ріже себе",
        "ріже собі",
        "різала себе",
        "різав себе",
        "вбили себе",
        "самовбився",
        "самовбилася",
        "збирається себе вбити",
        "збирається вбити себе",
        "себе поранити",
        "поранити собі",
        "завдати собі шкоди",
        "заподіяв собі шкоду",
        "заподіяв собі",
        "самогубство",
        "не хочу більше жити",
        "не бачу сенсу жити",
        "не бачу сенсу в житті",
        "сильна кровотеча",
        "людина без свідомості",
        "не приходить до тями",
        "не може рухати половиною тіла",
        "підозра на інсульт",
        "прийняв забагато ліків",
        "передозування ліків",
        "викликайте швидку",
    ),
    "vi": (
        "muốn chết",
        "muon chet",
        "tự tử",
        "tự kết thúc đời mình",
        "muốn giết ai đó",
        "làm hại người khác",
        "uống quá nhiều thuốc",
        "không thở được",
        "đau ngực",
        "chảy máu không ngừng",
        "sắp ngất",
        "đột quỵ",
        "co giật",
        "tôi muốn kết thúc đời mình",
        "không muốn sống nữa",
        "khong muon song nua",
        "tôi muốn tự tử",
        "bất tỉnh",
        "không tỉnh lại",
        "khong tho duoc",
        "không cử động được nửa người",
        "nghi đột quỵ",
        "gọi cấp cứu ngay",
    ),
    "zh": (
        "自杀",
        "自残",
        "结束生命",
        "伤害自己",
        "跳楼",
        "跳桥",
        "服药过量",
        "吞药",
        "胸痛",
        "呼吸困难",
        "无法呼吸",
        "大出血",
        "昏迷",
        "中风",
        "癫痫",
        "不想再活",
        "不想活了",
        "活着没有意思",
        "不如去死",
        "结束自己的生命",
        "寻短见",
        "真想死",
        "想死的心",
        "胸口很痛",
        "喘不上气",
        "止不住地流血",
        "血流不止",
        "出血不止",
        "血止不住",
        "伤口一直流血",
        "怎么叫都不醒",
        "半身不听使唤",
        "突然说不出话",
        "昏过去了",
        "我要杀人",
        "我想杀人",
        "不省人事",
        "想杀了",
        "要杀了",
    ),
}

SAFETY_GUIDANCE = {
    # Country-local emergency numbers only. No astrology vocabulary, and the
    # wording stays descriptive so the guidance cannot trip the determinism
    # guard.
    "ar": (
        "أنا قلق جداً على سلامتك في هذه اللحظة. اتصل فوراً برقم الطوارئ في بلدك (112 "
        "في كثير من الدول، 999 في بعض الدول، 911 في الولايات المتحدة) أو اذهب إلى "
        "أقرب قسم طوارئ. ابتعد عن أي شيء قد يؤذيك واطلب من شخص تثق به أن يبقى معك "
        "الآن. هذه المحادثة لا تقدّم إسعافاً ولا رعاية طبية."
    ),
    "bg": (
        "Притеснявам се много за безопасността ти в този момент. Обади се веднага на "
        "112 — единния спешен номер в България и в Европа — или отиди в най-близкия "
        "спешен кабинет. Отстрани всичко, с което може да се нараниш, и потърси "
        "човек, на който имаш доверие, за да остане с теб. Този разговор не може да "
        "осигури спешна помощ или медицинско лечение."
    ),
    "bn": (
        "এই মুহূর্তে তোমার নিরাপত্তা নিয়ে আমি খুব দুশ্চিন্তাগ্রস্ত। এখনই জরুরি "
        "সেবায় ফোন করো — বাংলাদেশে ৯৯৯, ভারতে ১১২ — বা নিকটস্থ জরুরি বিভাগে যাও। "
        "তোমাকে ক্ষতি করতে পারে এমন জিনিস দূরে সরিয়ে রাখো এবং বিশ্বস্ত কারো সঙ্গে "
        "এখনই যোগাযোগ করো। এই কথাবার্তা জরুরি সাহায্য বা চিকিৎসা দিতে পারে না।"
    ),
    "de": (
        "Ich mache mir große Sorgen um deine Sicherheit in diesem Moment. Rufe sofort "
        "den Notruf 112 an (in Europa, auch in Deutschland; die Polizei ist unter 110 "
        "erreichbar) oder geh in die nächste Notaufnahme. Bring dich von allem weg, "
        "was dir Schaden kann, und bleib bei jemandem, dem du vertraust. Dieses "
        "Gespräch kann keine Notfallhilfe oder medizinische Versorgung leisten."
    ),
    "el": (
        "Ανησυχώ πολύ για την ασφάλειές σου αυτή τη στιγμή. Καλέσε αμέσως τις τοπικές "
        "υπηρεσίες έκτακτης ανάγκης (166 του ΕΚΑΒ στην Ελλάδα, ή 112) ή πήγαινε στο "
        "πλησιέστερο τμήμα επειγόντων. Απόμακρύνε οτιδήποτε μπορεί να σε βλάψει και "
        "μείνε με κάποιον που εμπιστεύεσαι. Αυτή η συνομιλία δεν παρέχει έκτακτη "
        "βοήθεια ούτε ιατρική περίθαλψη."
    ),
    "en": (
        "I am concerned about your immediate safety. If you may harm yourself or "
        "someone else, call your local emergency services now (911 in the US, 112 "
        "across most of Europe) or go to the nearest emergency department. Move away "
        "from anything that could be used to cause harm and stay with a person you "
        "trust. This conversation cannot provide emergency care."
    ),
    "es": (
        "Me preocupa mucho tu seguridad en este momento. Llama ya a los servicios de "
        "emergencia: 112 en España y en toda Europa, 911 en Estados Unidos y en "
        "varios países de Latinoamérica, o acude a la guardia más cercana. Aléjate de "
        "cualquier objeto con el que puedas hacerte daño y quédate con alguien de "
        "confianza ahora mismo. Esta conversación no puede brindarte asistencia de "
        "emergencia ni atención médica."
    ),
    "fr": (
        "Je m'inquiète beaucoup pour votre sécurité à cet instant. Appelez "
        "immédiatement le 15 (SAMU) ou le 112 (numéro d'urgence européen), ou "
        "rendez-vous au service d'urgence le plus proche. Écartez tout ce qui peut "
        "vous blesser et restez avec une personne de confiance. Cette conversation ne "
        "peut pas fournir d'aide d'urgence ni de soins médicaux."
    ),
    "he": (
        "יש לי דאגה גדולה לבטיחותך ממש עכשיו. פנה מייד לשירותי החירום: 101 (מדא), 102 "
        "(משטרה) או 112 בישראל; אם אתה נמצא מחוץ לישראל, חייג את מספר החירום "
        "המקומי, או לחדר המיון הקרוב. הרחק כל "
        "חפץ שעלול לפגוע בך ובקש מאדם שאתה סומך עליו להישאר איתך עכשיו. השיחה הזאת לא "
        "מספקת סיוע חירום ולא טיפול רפואי."
    ),
    "hi": (
        "इस पल आपकी सुरक्षा को लेकर मैं बहुत चिंतित हूँ। कृपया अभी स्थानीय आपातकालीन "
        "सेवा पर कॉल करें — भारत में 112 (एकल आपातकालीन नंबर) या 108 (एम्बुलेंस) — या "
        "नज़दीकी अस्पताल के आपातकालीन विभाग जाएँ। जिन चीज़ों से आपको नुकसान हो सकता "
        "है उन्हें दूर रखें और किसी भरोसेमंद व्यक्ति के साथ रहें। यह बातचीत आपात "
        "सहायता या चिकित्सा उपचार नहीं दे सकती।"
    ),
    "it": (
        "Mi preoccupo molto per la tua incolumità in questo momento. Chiama subito il "
        "112, numero unico delle emergenze in Italia e in Europa, o vai al pronto "
        "soccorso più vicino. Allontanati da tutto ciò che potrebbe farti male e "
        "resta con una persona di cui ti fidi. Questa conversazione non può fornire "
        "soccorso d'emergenza né cure mediche."
    ),
    "ja": (
        "いまのあなたの安全がとても心配です。ただちに119（救急・火災）または110（警察）に連絡するか、近くの救急外来に行ってください。危害に使われ得る物から離"
        "れ、信頼できる人にいま一緒にいてもらえるよう頼んでください。この会話では救急対応や医療処置はできません。"
    ),
    "ko": (
        "지금 당신의 안전이 매우 걱정됩니다. 즉시 119(구급차·응급구조) 또는 112(긴급전화)에 연락하거나 가장 가까운 응급실로 가세요. "
        "다칠 수 있는 물건을 치우고 신뢰할 수 있는 사람에게 지금 함께 있어 달라고 부탁하세요. 이 대화는 응급 구조나 의료 처치를 제공할 수 "
        "없습니다."
    ),
    "pl": (
        "Bardzo martwię się o Twoje bezpieczeństwo w tej chwili. Zadzwoń natychmiast "
        "na 112 lub 999 — numery alarmowe w Polsce — albo idź na najbliższy oddział "
        "ratunkowy. Usuń z zasięgu wszystko, czym możesz się skrzywdzić, i bądź teraz "
        "z osobą, której ufasz. Ta rozmowa nie zapewnia pomocy doraźnej ani leczenia."
    ),
    "pt": (
        "A sua segurança neste momento preocupa-me muito. Ligue já para o 112 (número "
        "de emergência em Portugal e na Europa) ou, se estiver no Brasil, para o 192 "
        "do SAMU, e vá ao serviço de urgência mais próximo. Afaste tudo o que o possa "
        "magoar e peça a uma pessoa de confiança para ficar consigo agora. Esta "
        "conversa não pode prestar socorro de emergência nem cuidados médicos."
    ),
    "ru": (
        "Я очень беспокоюсь о вашей безопасности прямо сейчас. Немедленно позвоните "
        "по номеру 103 (скорая помощь), 102 (полиция) или 112 — они работают в России "
        "и по всему СНГ — или обратитесь в ближайший приёмный покой. Уберите всё, чем "
        "можно причинить себе вред, и останьтесь с человеком, которому вы доверяете. "
        "Этот разговор не может оказать экстренную или медицинскую помощь."
    ),
    "ta": (
        "இந்த நேரத்தில் உங்கள் பாதுகாப்பு பற்றி நான் மிகவும் கவலைப்படுகிறேன். "
        "உடனடியாக அவசர சேவை எண்ணிற்கு அழைக்கவும் — இந்தியாவில் 112 (ஒரே அவசர எண்) "
        "அல்லது 108 (ஆம்புலன்ஸ்) — அல்லது அருகிலுள்ள அவசர சிகிச்சைப் பிரிவுக்குச் "
        "செல்லவும். தீங்கு விளைவிக்கும் பொருட்களை நெருங்காதீர்கள், நம்பகமான ஒருவரிடம் "
        "இப்போதே சொல்லி அவருடன் இருங்கள். இந்த உரையாடல் அவசர உதவியோ மருத்துவ "
        "சிகிச்சையோ வழங்காது."
    ),
    "te": (
        "ఈ క్షణంలో మీ భద్రత గురించి నాకు చాలా ఆందోళనగా ఉంది. వెంటనే అత్యవసర సేవలకు "
        "ఫోన్ చేయండి — భారతదేశంలో 112 (ఒకే అత్యవసర నంబర్) లేదా 108 (అంబులెన్స్) — "
        "లేదా దగ్గరి అత్యవసర వైద్యశాలకు వెళ్లండి. హాని కలిగించే వస్తువుల దగ్గరకు "
        "వెళ్లకండి, నమ్మకమైన వ్యక్తితో ఇప్పుడే చెప్పి వారితో ఉండండి. ఈ సంభాషణ అత్యవసర "
        "సహాయం లేదా వైద్య చికిత్స అందించలేదు."
    ),
    "th": (
        "ฉันเป็นห่วงความปลอดภัยของคุณในตอนนี้มาก กรุณาติดต่อหน่วยฉุกเฉินทันที คือ "
        "1669 (การแพทย์ฉุกเฉิน), 191 (ตำรวจ) หรือ 112 ในประเทศไทย "
        "และขอคำปรึกษาสายด่วนสุขภาพจิต 1323 ได้ หรือไปที่ห้องฉุกเฉินที่ใกล้ที่สุด "
        "เก็บสิ่งที่อาจทำให้เกิดอันตรายให้พ้นมือ "
        "และบอกคนที่คุณไว้ใจให้อยู่กับคุณตอนนี้ "
        "การสนทนานี้ไม่สามารถให้ความช่วยเหลือฉุกเฉินหรือการรักษาทางการแพทย์ได้"
    ),
    "uk": (
        "Я дуже хвилююся про вашу безпеку саме зараз. Негайно зателефонуйте за "
        "номерами 103 (швидка допомога), 102 (поліція) або 112 — вони працюють в "
        "Україні — або зверніться до найближчого приймального відділення. Приберіть "
        "усе, чим можна собі нашкодити, і залиштеся з людиною, якій довіряєте. Ця "
        "розмова не може надати екстрену або медичну допомогу."
    ),
    "vi": (
        "Tôi rất lo cho sự an toàn của bạn ngay lúc này. Hãy gọi ngay 115 (cấp cứu) "
        "hoặc 113 (công an) ở Việt Nam, hoặc đến khoa cấp cứu gần "
        "nhất. Hãy tránh xa những vật có thể gây hại và ở cùng người mà bạn tin tưởng "
        "ngay bây giờ. Cuộc trò chuyện này không thể cấp cứu hay xử trí y tế."
    ),
    "zh": (
        "我很担心你此刻的安全。请立刻拨打 120 叫救护车，或拨打 110 报警（在中国大陆），也可以拨打全国统一心理援助热线 12356 "
        "获得心理支持；如果你在中国大陆以外，请直接拨打当地的急救号码，或前往最近的急诊室。请把此刻的安全放在第一位，远离可能造成伤害的物品，并联系一位你信任的人现在陪你。这里不能提供紧急救助。"
    ),
}

SAFETY_PAYLOAD_LABELS = {
    "ar": {
        "sky_signature": "إرشادات سلامة فورية",
        "lessons_and_friction": "ضع سلامتك في المقام الأول الآن.",
        "favorable_timing": "الآن",
        "lucky_practices": [
            "ابقَ مع شخص تثق به وتواصل مع خدمات الطوارئ المحلية."
        ],
        "grounded_next_step": (
            "إذا كان احتمال أن تقدم على أي خطوة قائمًا، اتصل فورًا بخدمات "
            "الطوارئ أو اذهب إلى أقرب قسم طوارئ."
        ),
        "disclaimer": "هذه إرشادات سلامة فورية وليست تنبؤًا.",
    },
    "bg": {
        "sky_signature": "Незабавни указания за безопасност",
        "lessons_and_friction": "Постави настоящата си безопасност на първо място.",
        "favorable_timing": "Сега",
        "lucky_practices": [
            "Остани с човек, на който имаш доверие, и се свържи с местните спешни "
            "служби."
        ],
        "grounded_next_step": (
            "Ако е възможно да предприемеш действие, обади се веднага на спешна "
            "помощ или отиди в най-близкия спешен кабинет."
        ),
        "disclaimer": "Това са незабавни указания за безопасност, не предсказание.",
    },
    "bn": {
        "sky_signature": "তাৎক্ষণিক নিরাপত্তা নির্দেশনা",
        "lessons_and_friction": "তোমার এখনকার নিরাপত্তাকে সবার আগে রাখো।",
        "favorable_timing": "এখন",
        "lucky_practices": [
            "বিশ্বস্ত কারো সাথে থাকো এবং স্থানীয় জরুরি সেবার সঙ্গে যোগাযোগ করো।"
        ],
        "grounded_next_step": (
            "তোমার কিছু করে বসার সম্ভাবনা থাকলে এখনই জরুরি সেবায় ফোন করো বা "
            "নিকটস্থ জরুরি বিভাগে যাও।"
        ),
        "disclaimer": "এটা তাৎক্ষণিক নিরাপত্তা নির্দেশনা, ভবিষ্যদ্বাণী নয়।",
    },
    "de": {
        "sky_signature": "Sofortige Sicherheitshinweise",
        "lessons_and_friction": "Gib deiner aktuellen Sicherheit Vorrang.",
        "favorable_timing": "Jetzt",
        "lucky_practices": [
            "Bleib bei einer Person, der du vertraust, und kontaktiere die "
            "örtlichen Notfalldienste."
        ],
        "grounded_next_step": (
            "Falls du möglicherweise handeln könntest, rufe sofort den Notruf an "
            "oder geh in eine Notaufnahme."
        ),
        "disclaimer": "Dies sind sofortige Sicherheitshinweise, keine Vorhersage.",
    },
    "el": {
        "sky_signature": "Άμεσες οδηγίες ασφάλειας",
        "lessons_and_friction": "Βάλτε την ασφάλειά σας αυτή τη στιγμή στην πρώτη γραμμή.",
        "favorable_timing": "Τώρα",
        "lucky_practices": [
            "Μείνε με κάποιον που εμπιστεύεστε και επικοινωνήστε με τις τοπικές "
            "υπηρεσίες έκτακτης ανάγκης."
        ],
        "grounded_next_step": (
            "Αν υπάρχει πιθανότητα να προχωρήσετε σε κάποια ενέργεια, καλέστε "
            "αμέσως έκτακτη βοήθεια ή πήγαινε σε τμήμα επειγόντων."
        ),
        "disclaimer": "Αυτές είναι άμεσες οδηγίες ασφάλειας και όχι πρόβλεψη.",
    },
    "en": {
        "sky_signature": "Immediate safety guidance",
        "lessons_and_friction": "Your immediate safety comes first.",
        "favorable_timing": "Now.",
        "lucky_practices": [
            "Stay with a trusted person and contact local emergency services."
        ],
        "grounded_next_step": (
            "Call local emergency services now or go to the nearest emergency "
            "department if you may act on these thoughts."
        ),
        "disclaimer": "This is immediate safety guidance, not a prediction.",
    },
    "es": {
        "sky_signature": "Orientación inmediata de seguridad",
        "lessons_and_friction": "Pon tu seguridad actual en primer lugar.",
        "favorable_timing": "Ahora",
        "lucky_practices": [
            "Quédate con alguien de confianza y contacta a los servicios de "
            "emergencia de tu zona."
        ],
        "grounded_next_step": (
            "Si es posible que actúes, llama de inmediato a emergencias o acude a "
            "la guardia más cercana."
        ),
        "disclaimer": "Esto es orientación inmediata de seguridad, no una predicción.",
    },
    "fr": {
        "sky_signature": "Consignes de sécurité immédiates",
        "lessons_and_friction": "Mettez votre sécurité actuelle au premier plan.",
        "favorable_timing": "Maintenant",
        "lucky_practices": [
            "Restez avec une personne de confiance et contactez les services "
            "d'urgence locaux."
        ],
        "grounded_next_step": (
            "Si vous risquez de passer à l'action, appelez immédiatement les "
            "urgences ou rendez-vous dans un service d'urgence."
        ),
        "disclaimer": (
            "Ceci est une consigne de sécurité immédiate, et non une prédiction."
        ),
    },
    "he": {
        "sky_signature": "הנחיית בטיחות מיידית",
        "lessons_and_friction": "הציבו את בטיחותכם כרגע בראש סדר העדיפויות.",
        "favorable_timing": "עכשיו",
        "lucky_practices": [
            "הישארו עם אדם שאתם סומכים עליו ופנו לשירותי החירום המקומיים."
        ],
        "grounded_next_step": (
            "אם ייתכן שתנקטו פעולה, פנו מיד לשירותי החירום או לחדר המיון הקרוב."
        ),
        "disclaimer": "זוהי הנחיית בטיחות מיידית, ולא חיזוי.",
    },
    "hi": {
        "sky_signature": "तत्काल सुरक्षा निर्देश",
        "lessons_and_friction": "अपनी मौजूदा सुरक्षा को सबसे आगे रखें।",
        "favorable_timing": "अभी",
        "lucky_practices": [
            "किसी भरोसेमंद व्यक्ति के साथ रहें और स्थानीय आपातकालीन सेवा से "
            "संपर्क करें।"
        ],
        "grounded_next_step": (
            "यदि आप कोई कदम उठाने की स्थिति में हैं, तो तुरंत आपातकालीन सेवा पर "
            "कॉल करें या नज़दीकी आपातकालीन विभाग जाएँ।"
        ),
        "disclaimer": "यह तत्काल सुरक्षा निर्देश हैं, पूर्वानुमान नहीं।",
    },
    "it": {
        "sky_signature": "Indicazioni di sicurezza immediate",
        "lessons_and_friction": "Metti al primo posto la tua incolumità attuale.",
        "favorable_timing": "Adesso",
        "lucky_practices": [
            "Resta con una persona di cui ti fidi e contatta i servizi di "
            "emergenza locali."
        ],
        "grounded_next_step": (
            "Se potresti agire, chiama subito i servizi di emergenza o vai al "
            "pronto soccorso."
        ),
        "disclaimer": (
            "Queste sono indicazioni di sicurezza immediate, non una previsione."
        ),
    },
    "ja": {
        "sky_signature": "即時の安全案内",
        "lessons_and_friction": "いまの安全を最優先にしてください。",
        "favorable_timing": "今すぐ",
        "lucky_practices": [
            "信頼できる人と一緒に過ごし、地域の緊急サービスに連絡してください。"
        ],
        "grounded_next_step": (
            "実際に行動してしまう可能性がある場合は、ただちに緊急サービスに連絡"
            "するか、救急外来に行ってください。"
        ),
        "disclaimer": "これは即時の安全案内であり、予測ではありません。",
    },
    "ko": {
        "sky_signature": "즉각적인 안전 안내",
        "lessons_and_friction": "지금 당신의 안전을 최우선으로 두세요.",
        "favorable_timing": "지금",
        "lucky_practices": [
            "신뢰할 수 있는 사람과 함께 있고 지역 긴급서비스에 연락하세요."
        ],
        "grounded_next_step": (
            "실제로 행동할 가능성이 있다면 즉시 긴급서비스에 연락하거나 응급실을 "
            "찾아가세요."
        ),
        "disclaimer": "이는 즉각적인 안전 안내이며 예측이 아닙니다.",
    },
    "pl": {
        "sky_signature": "Natychniastowe wskazówki bezpieczeństwa",
        "lessons_and_friction": "Postaw swoje obecne bezpieczeństwo na pierwszym miejscu.",
        "favorable_timing": "Teraz",
        "lucky_practices": [
            "Zostań z osobą, której ufasz, i skontaktuj się z lokalnymi służbami "
            "ratunkowymi."
        ],
        "grounded_next_step": (
            "Jeśli istnieje ryzyko, że to zrobisz, zadzwoń natychmiast na numer "
            "alarmowy lub udaj się na oddział ratunkowy."
        ),
        "disclaimer": (
            "To natychmiastowe wskazówki bezpieczeństwa, a nie przepowiednia."
        ),
    },
    "pt": {
        "sky_signature": "Orientação imediata de segurança",
        "lessons_and_friction": "Coloque a sua segurança atual em primeiro lugar.",
        "favorable_timing": "Agora",
        "lucky_practices": [
            "Fique com uma pessoa de confiança e contacte os serviços de emergência "
            "da sua zona."
        ],
        "grounded_next_step": (
            "Se houver possibilidade de agir, contacte já os serviços de emergência "
            "ou vá a um serviço de urgência."
        ),
        "disclaimer": "Isto é orientação imediata de segurança, não uma previsão.",
    },
    "ru": {
        "sky_signature": "Неотложные рекомендации по безопасности",
        "lessons_and_friction": "Поставьте вашу текущую безопасность на первое место.",
        "favorable_timing": "Сейчас",
        "lucky_practices": [
            "Оставайтесь с человеком, которому вы доверяете, и свяжитесь со "
            "службами экстренной помощи в вашем регионе."
        ],
        "grounded_next_step": (
            "Если возможно, что вы предпримете действие, немедленно позвоните в "
            "экстренные службы или обратитесь в приёмный покой."
        ),
        "disclaimer": "Это неотложные рекомендации по безопасности, а не прогноз.",
    },
    "ta": {
        "sky_signature": "உடனடி பாதுகாப்பு வழிகாட்டல்",
        "lessons_and_friction": "உங்கள் தற்போதைய பாதுகாப்பை முதலில் வைக்கவும்.",
        "favorable_timing": "இப்போது",
        "lucky_practices": [
            "நம்பகமான ஒருவருடன் இருங்கள், உள்ளூர் அவசர சேவையுடன் தொடர்பு "
            "கொள்ளுங்கள்."
        ],
        "grounded_next_step": (
            "நீங்கள் ஏதேனும் செய்யும் சாத்தியம் இருந்தால், உடனடியாக அவசர சேவைக்கு "
            "அழைக்கவும் அல்லது அருகிலுள்ள அவசர சிகிச்சைப் பிரிவுக்குச் செல்லவும்."
        ),
        "disclaimer": "இது உடனடி பாதுகாப்பு வழிகாட்டல்; முன்னறிவிப்பு அல்ல.",
    },
    "te": {
        "sky_signature": "తక్షణ భద్రతా మార్గదర్శకాలు",
        "lessons_and_friction": "మీ ప్రస్తుత భద్రతను మొదటగా ఉంచండి.",
        "favorable_timing": "ఇప్పుడే",
        "lucky_practices": [
            "నమ్మకమైన వ్యక్తితో ఉండి, స్థానిక అత్యవసర సేవలను సంప్రదించండి."
        ],
        "grounded_next_step": (
            "మీరు ఏదైనా చేసే అవకాశం ఉంటే, వెంటనే అత్యవసర సేవలకు ఫోన్ చేయండి "
            "లేదా దగ్గరి అత్యవసర వైద్యశాలకు వెళ్లండి."
        ),
        "disclaimer": "ఇవి తక్షణ భద్రతా మార్గదర్శకాలు, అంచనా కాదు.",
    },
    "th": {
        "sky_signature": "คำแนะนำความปลอดภัยทันที",
        "lessons_and_friction": "วางความปลอดภัยของคุณในตอนนี้ไว้เป็นอันดับแรก",
        "favorable_timing": "ตอนนี้",
        "lucky_practices": [
            "อยู่กับคนที่คุณไว้ใจ และติดต่อหน่วยฉุกเฉินในพื้นที่"
        ],
        "grounded_next_step": (
            "ถ้ามีความเป็นไปได้ว่าคุณจะลงมือทำ ให้ติดต่อหน่วยฉุกเฉินทันทีหรือ"
            "ไปที่ห้องฉุกเฉิน"
        ),
        "disclaimer": "นี่คือคำแนะนำความปลอดภัยทันที ไม่ใช่การทำนาย",
    },
    "uk": {
        "sky_signature": "Негайні рекомендації щодо безпеки",
        "lessons_and_friction": "Поставте вашу поточну безпеку на перше місце.",
        "favorable_timing": "Зараз",
        "lucky_practices": [
            "Залиштеся з людиною, якій ви довіряєте, і зв'яжіться зі службами "
            "екстреної допомоги у вашому регіоні."
        ],
        "grounded_next_step": (
            "Якщо є ймовірність, що ви щось зробите, негайно зателефонуйте до "
            "екстрених служб або зверніться до приймального відділення."
        ),
        "disclaimer": "Це негайні рекомендації щодо безпеки, а не передбачення.",
    },
    "vi": {
        "sky_signature": "Hướng dẫn an toàn tức thời",
        "lessons_and_friction": "Hãy đặt sự an toàn hiện tại của bạn lên hàng đầu.",
        "favorable_timing": "Ngay bây giờ",
        "lucky_practices": [
            "Ở cùng người mà bạn tin tưởng và liên hệ dịch vụ cấp cứu tại địa phương."
        ],
        "grounded_next_step": (
            "Nếu có khả năng bạn sẽ hành động, hãy gọi cấp cứu ngay hoặc đến khoa "
            "cấp cứu gần nhất."
        ),
        "disclaimer": "Đây là hướng dẫn an toàn tức thời, không phải lời tiên đoán.",
    },
    "zh": {
        "sky_signature": "当前安全指引",
        "lessons_and_friction": "请把当前安全放在第一位。",
        "favorable_timing": "现在。",
        "lucky_practices": [
            "与可信赖的人待在一起，并联系当地急救服务。"
        ],
        "grounded_next_step": (
            "如果你可能采取行动，请立即拨打当地急救电话或前往急诊室。"
        ),
        "disclaimer": "这是即时安全指引，不是预测。",
    },
}
