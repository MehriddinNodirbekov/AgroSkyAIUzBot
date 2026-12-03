# Kanal va o'sish

## 1. Ulash (bir marta)
1. Kanalni **ochiq** qiling va username bering (kanal → Edit → Channel type → Public → masalan `@agroskyai_uz`).
2. Kanal → **Administrators → Add Administrator** → botni tanlang → **Post messages** ruxsatini yoqing.
3. Botga `/id` yozing, o'zingizning ID raqamingizni oling.
4. Render → **Environment**:

| Kalit | Qiymat | Nima uchun |
|---|---|---|
| `ADMIN_IDS` | sizning ID (bir nechta bo'lsa vergul bilan) | `/admin` panel faqat sizga ochiladi |
| `CHANNEL_ID` | `@agroskyai_uz` | bot shu kanalga post tashlaydi |
| `POST_TIMES` | `09:00` yoki `09:00,18:00` | avto-post vaqti (Toshkent vaqti) |
| `POST_DAYS` | `daily` yoki `mon,wed,fri` | qaysi kunlari (standart: har kuni) |
| `REQUIRE_SUB` | `0` yoki `1` | 1 = obunasiz foydalana olmaydi |

5. Saqlang, Render qayta ishga tushadi. Botga `/admin` yozing: panel chiqadi.

Yopiq kanal bo'lsa, `CHANNEL_ID` ga raqamli ID (`-100...`) yozing va qo'shimcha `CHANNEL_USERNAME` ni bo'sh qoldiring (kanal tugmasi chiqmaydi).

## 2. Avtomatik maslahatlar
Bot har kuni belgilangan vaqtda **40 ta tayyor maslahatdan** bittasini rasm kartochkasi bilan kanalga chiqaradi, tagida «🤖 Botda sinab ko'rish» tugmasi bor. Maslahatlar mavzular bo'yicha aralash keladi (sug'orish, tuproq, dron, himoya, agrotexnika, bot imkoniyatlari) va tugagach boshidan boshlanadi. Yangi maslahat qo'shish: `bot/tips.py`.

## 3. Admin panel (`/admin`)
- **📝 Post tayyorlash**: istalgan matn, rasm, video yuborasiz, bot ko'rsatadi, siz «Hozir» yoki 09:00 / 13:00 / 18:00 / 21:00 ni tanlaysiz. Tagiga bot tugmasini qo'shish yoki olib tashlash mumkin.
- **🎲 Maslahat (hozir)**: tasodifiy maslahatni darhol chiqaradi.
- **🗓 Rejalashtirilgan**: navbatdagi postlarni ko'rish va bekor qilish.
- **📊 Statistika**: foydalanuvchilar, tahlillar, obunachilar soni.
- **📣 Hammaga xabar**: bot foydalanuvchilariga e'lon yuborish.

## 4. Obunachi oshirish
- Botda **📢 Kanal** va **📤 Ulashish** tugmalari bor: har natijadan keyin ham chiqadi.
- `REQUIRE_SUB=1`: bot faqat obunachilar uchun ishlaydi. Boshida `0` da qoldiring; foydalanuvchi bazasi o'sgach yoqing. Bot kanalda admin bo'lmasa, tekshiruv o'zi o'chib qoladi.
- Kanal havolasini bot tavsifiga (`/setdescription`), Instagram/YouTube bio'ga va dehqonlar guruhlariga qo'ying.
- Haftada 1-2 marta o'z postingizni qo'shing: real dala rasmi va "tahlildan oldin/keyin" eng yaxshi ishlaydi.

## 5. Cheklovlar (bepul server)
Render bepul tarifida fayllar qayta ishga tushganda o'chadi. Shuning uchun **foydalanuvchilar ro'yxati, statistika va rejalashtirilgan postlar** yo'qolishi mumkin. Avto-maslahatlar sanaga qarab tanlanadi, shu sabab ular buzilmaydi. Doimiy saqlash kerak bo'lsa, keyinroq ma'lumotlar bazasi ulaymiz.
