"""Kanal uchun tayyor maslahatlar (o'zbekcha). Har kuni bittadan, tartib bilan, aylanib chiqadi.
Yangi maslahat qo'shish: tegishli ro'yxatga (sarlavha, matn) juftligini yozing."""

CATS = {
    # kalit: (emoji, nom, heshteg, rang yuqori, rang past)
    "sug": ("💧", "SUG'ORISH", "sugorish", (14, 116, 190), (56, 189, 248)),
    "tup": ("🌱", "TUPROQ", "tuproq", (120, 83, 38), (34, 150, 80)),
    "bot": ("🌿", "BEGONA O'T VA ZARARKUNANDA", "himoya", (21, 128, 61), (101, 200, 90)),
    "dron": ("🛸", "DRON", "dron", (30, 64, 175), (96, 165, 250)),
    "hos": ("📈", "AGROTEXNIKA", "agrotexnika", (180, 83, 9), (250, 190, 70)),
    "ai": ("🤖", "AGROSKY AI", "AgroSkyAI", (4, 120, 87), (45, 212, 191)),
}

_RAW = {
    "sug": [
        ("Ertalab yoki kechqurun sug'oring",
         "Kunning issiq paytida sug'orilsa, suvning katta qismi bug'lanib ketadi. Erta tong yoki kechqurun sug'orish suvni tejaydi va o'simlikni issiqdan stressga solmaydi."),
        ("Tuproq namligini barmoq bilan tekshiring",
         "10-15 sm chuqurlikdan bir siqim tuproq oling.\n• Sochilib ketsa: quruq\n• Sharchaga yig'ilsa va qo'lni ho'llamasa: me'yorda\n• Suv sizib chiqsa: ortiqcha nam\nOddiy usul, lekin sug'orish vaqtini aniq topishga yordam beradi."),
        ("Barg sarg'ayishi har doim suv tanqisligi emas",
         "Sarg'ayish ortiqcha nam, oziq yetishmasligi yoki kasallikdan ham bo'lishi mumkin. Avval tuproq namligini tekshiring, keyin xulosa qiling. Shoshilib sug'orsangiz, ildiz kasalligini kuchaytirishingiz mumkin."),
        ("Kam-kam, lekin chuqur sug'oring",
         "Tez-tez sayoz sug'orish ildizni yuzada ushlab turadi. Kamroq, lekin chuqur sug'orilganda ildiz pastga o'sadi va o'simlik quruqchilikka chidamliroq bo'ladi."),
        ("Mulchalash: oddiy va foydali",
         "Tuproq yuzasini somon, quruq o't yoki qipiq bilan yopish bug'lanishni kamaytiradi va begona o'tni bostiradi. Ayniqsa sabzavot va ko'chat atrofida yaxshi natija beradi."),
        ("Tomchilatib sug'orishni sinab ko'ring",
         "Suv to'g'ridan-to'g'ri ildiz zonasiga beriladi, bug'lanish va oqib ketish kamayadi. Odatda egat usuliga qaraganda suv ancha tejaladi. Avval kichik maydonda sinab ko'ring."),
        ("Sho'rlanish belgilarini kuzating",
         "Dalada oq tuz qatlami, ekinning notekis o'sishi yoki kuygan chekka barglar sho'rlanishdan darak berishi mumkin. Sho'r yuvish va drenaj bo'yicha agronomdan maslahat oling."),
        ("Ob-havo bashoratiga qarab sug'oring",
         "Yaqin kunlarda yomg'ir kutilsa, sug'orishni kechiktiring. Bu suv va elektr xarajatini tejaydi, ildiz atrofida ortiqcha nam yig'ilib qolishining oldini oladi."),
    ],
    "tup": [
        ("Ochiq tuproq ko'p bo'lsa, sababini toping",
         "Ekin siyrak va ochiq tuproq ko'p ko'rinsa: urug' unmagan, suv yetishmagan yoki yuza qotib qolgan bo'lishi mumkin. Dalada bir necha joyni ko'zdan kechirib, sababni aniqlang."),
        ("Tuproq qatqalog'iga e'tibor bering",
         "Yomg'ir yoki sug'ordan keyin tuproq yuzasi qotib qolsa, maysalar chiqishga qiynaladi. Yengil yumshatish (borona, kultivatsiya) maysaga yo'l ochadi."),
        ("Tuproq tahlili: yilda bir marta",
         "Tahlil azot, fosfor, kaliy va kislotalik (pH) haqida ma'lumot beradi. O'g'itni taxminga emas, tahlilga qarab bering: pul tejaladi, hosil ham yaxshilanadi."),
        ("Almashlab ekish",
         "Bir dalaga ketma-ket yillar bir xil ekin ekilsa, kasallik va zararkunanda ko'payadi. Dukkakli ekinlar (beda, loviya, no'xat) bilan almashlab ekish tuproq unumdorligini oshiradi."),
        ("Chirigan go'ng va kompost",
         "Organik o'g'it tuproq tuzilishini yaxshilaydi va namni ushlab qoladi. Chirimagan go'ngni solmang: u ildizga zarar qilishi va begona o't urug'ini keltirishi mumkin."),
        ("Azotni me'yorida bering",
         "Azot ortiqcha bo'lsa, o'simlik bargi ko'p, lekin hosili kam bo'lishi va kasallikka moyilligi oshishi mumkin. Me'yorni tuproq tahlili va agronom tavsiyasiga qarab tanlang."),
    ],
    "bot": [
        ("Begona o'tni erta nazorat qiling",
         "Begona o't ekin bilan suv, yorug'lik va oziq uchun raqobatlashadi. Eng zararli davri: ekin yosh payti. Aynan shu vaqtda nazorat eng ko'p foyda beradi."),
        ("Begona o't urug' tugmasin",
         "Gullab, urug' bergan begona o'tni yo'q qilish juda qiyin: bir o'simlik minglab urug' qoldirishi mumkin. Gullashdan oldin tozalash kelgusi yildagi muammoni kamaytiradi."),
        ("Dalani haftada bir aylaning",
         "Barg ostini, poya tagini va dala chetlarini ko'zdan kechiring. Muammo erta topilsa, uni hal qilish arzon va oson bo'ladi. Dron suratlari esa ko'rinmas joylarni ko'rsatadi."),
        ("Avval aniqlang, keyin davolang",
         "Dori sepishdan oldin zararkunanda yoki kasallik turini aniqlang: noto'g'ri dori pul va vaqtni behuda ketkazadi. Aniq bo'lmasa, rasmni mahalliy agronomga ko'rsating."),
        ("Dori sepish qoidalari",
         "Shamolsiz, salqin vaqtda sepiladi. Qadoqdagi me'yor va kutish muddatiga rioya qiling, himoya kiyimi va niqob kiying. Ortiqcha dori hosilga ham, sizga ham zarar."),
        ("Foydali hasharotlarni asrang",
         "Ari, qo'ng'iz va oltinko'z kabi hasharotlar changlatadi va zararkundalarni yeydi. Keraksiz keng ta'sirli dorilar ularni ham yo'qotishi mumkin."),
    ],
    "dron": [
        ("Dron bilan suratga olish vaqti",
         "Soya uzun tushmaydigan, quyosh baland vaqtda (taxminan 10:00 dan 15:00 gacha) suratga oling. Yorug'lik bir xil bo'lsa, ranglar to'g'ri chiqadi va tahlil ishonchli bo'ladi."),
        ("Har safar bir xil balandlikda uching",
         "Ikki sanadagi suratni solishtirmoqchi bo'lsangiz, balandlik, kamera burchagi (yuqoridan, to'g'ri pastga) va marshrutni bir xil qoldiring. Shunda o'zgarish aniq ko'rinadi."),
        ("Shamolsiz kunni tanlang",
         "Kuchli shamol dronni titratadi va suratni xira qiladi. Bulutlar tez o'tib yorug'lik o'zgaruvchan bo'lsa, ranglar ham o'zgaradi. Tekis, yorug' kun eng yaxshisi."),
        ("Xira kadr tahlilni buzadi",
         "Titrash va fokus muammosi kichik dog'larni yo'qotadi. Kamera sozlamasida ekspozitsiya vaqtini qisqa qiling. AgroSky xira kadrlarni o'zi belgilab beradi."),
        ("Rasmni «Fayl» sifatida yuboring",
         "Telegram oddiy rasmni siqadi va GPS ma'lumotini o'chirib yuboradi. «Fayl» sifatida yuborsangiz, sifat saqlanadi va joylashuv xaritada ko'rinadi."),
        ("Suratlarning bir-birini qoplashi",
         "Dala xaritasi (ortomozaika) tuzmoqchi bo'lsangiz, ketma-ket suratlar bir-birini taxminan 70-80% qoplashi kerak. Aks holda ularni to'g'ri birlashtirib bo'lmaydi."),
        ("Dron uchirishdan oldin qoidalarni tekshiring",
         "O'zbekistonda dron uchirish qoidalari va ruxsat talablarini avvaldan aniqlang. Aeroport, harbiy va aholi zichligi yuqori hududlar yaqinida cheklovlar bo'lishi mumkin."),
    ],
    "hos": [
        ("Ekin siyrakligini erta toping",
         "Ko'chat qalinligi hosilga bevosita ta'sir qiladi. Siyrak joylarni erta aniqlasangiz, qayta ekish yoki ko'chat o'tqazish uchun vaqt qoladi. Havodan qaralganda bunday joylar yaqqol ko'rinadi."),
        ("Dala daftari yuriting",
         "Har dala uchun sana, sug'orish, o'g'it va dori yozuvlarini saqlang. Bir yildan keyin nima ishlaganini va nima ishlamaganini aniq ko'rasiz."),
        ("So'lish: vaqtinchalikmi yoki jiddiy?",
         "Kunning issiq paytida barg so'lib, kechga tiklansa, bu vaqtinchalik issiqlik stressi bo'lishi mumkin. Ertalab ham so'lgan bo'lsa, suv yoki ildiz bilan muammo bor: dalada tekshiring."),
        ("Yig'im-terimni bashoratga qarab rejalang",
         "Yomg'irdan oldin yig'ib olish yo'qotishni kamaytiradi. Mashina va ishchilarni oldindan tayyorlab qo'ying, ob-havo bashoratini har kuni kuzating."),
        ("Sovuq (qirov) xavfini unutmang",
         "Erta bahor va kech kuzdagi tungi sovuq yosh ekinga zarar yetkazadi. Ekish muddatini hududingiz sharoitiga moslang va bashoratni kuzatib turing."),
        ("Tajribani almashing",
         "Qo'shni fermerlar bilan nima ishlagani va nima ishlamagani haqida gaplashing. Mahalliy sharoitda sinalgan tajriba ko'pincha kitobdagi maslahatdan foydaliroq."),
    ],
    "ai": [
        ("10 soniyada dala tahlili",
         "Dala rasmini botga yuboring: suv yetishmasligi, quruq tuproq va begona o't ulushini foizda ko'rasiz, yana tavsiya ham olasiz. Aniqroq natija uchun rasmni «Fayl» sifatida yuboring."),
        ("Ikki sanani solishtiring",
         "/compare buyrug'i: bir dalaning eski va yangi suratini yuboring, bot zararlangan joylarni belgilab, o'zgarishni ko'rsatadi. Dalada nima o'zgarganini bir qarashda ko'rasiz."),
        ("Dron videosidan hisobot",
         "Videoni botga yuboring: u kadrlarga bo'linadi, eng muammoli 4 ta kadr ko'rsatiladi, CSV jadval va Google Earth uchun KML xarita tayyorlanadi."),
        ("Sezgirlikni o'zingiz sozlang",
         "/settings: «Sezgir», «Standart» yoki «Bardoshli» rejim. Kichik muammolarni ham ko'rmoqchi bo'lsangiz, «Sezgir» ni tanlang."),
        ("Natijaga ko'r-ko'rona ishonmang",
         "AgroSky rang va shaklga asoslangan taxminiy baho beradi, u agronom o'rnini bosmaydi. Qarorni dalada tekshirib qabul qiling: bot qayerga qarashni ko'rsatadi, xolos."),
        ("Katta fayllar uchun veb-ilova",
         "Telegram botlar 20 MB gacha fayl qabul qiladi. Katta videolar va batafsil sozlamalar uchun veb-ilovadan foydalaning: botda /web buyrug'i yoki «Veb-ilova» tugmasi."),
        ("Foydali bo'lsa, ulashing",
         "AgroSky AI bepul. Dehqon qo'shnilaringiz, fermer do'stlaringizga botni yuboring: har bir foydalanuvchi bizni yaxshilashga yordam beradi."),
    ],
}


def _interleave():
    """Kategoriyalarni navbatma-navbat aralashtiradi: ketma-ket ikki bir xil mavzu chiqmasin."""
    order = ["sug", "tup", "dron", "bot", "hos", "ai"]
    pools = {k: list(_RAW[k]) for k in order}
    out = []
    while any(pools.values()):
        for k in order:
            if pools[k]:
                t, b = pools[k].pop(0)
                out.append({"cat": k, "title": t, "body": b})
    return out


TIPS = _interleave()
