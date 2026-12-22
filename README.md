![Android Yordamchi](rasmlar/muqova.png)

# Android Yordamchi

Sekinlashgan telefon, planshet, TV quti yoki Google TV'ni kompyuterdan tekshiradigan, keraksiz ilovalardan tozalaydigan va tezlashtiradigan dastur. Root kerak emas. Dastur kiritgan ilova, animatsiya va bosh ekran o'zgarishlarini bitta tugma bilan qaytarasiz.

**[⬇ Dasturni yuklab olish (ZIP)](https://github.com/Tohirjon-Odilov/android-yordamchi/releases/latest/download/Android-Yordamchi.zip)**

| Qurilma | Nima qila oladi |
|---|---|
| Android telefon va planshet | Tekshirish, tozalash, tezlashtirish, mikrofon sinovi |
| TV quti, Android TV, Google TV | Shularning hammasi va yengil bosh ekran |
| Apple TV | Faqat topadi va pult bilan qilinadigan qadamlarni ko'rsatadi. Apple bundan ortig'iga ruxsat bermaydi |
| iPhone va iPad | Ishlamaydi |

## Mundarija

1. [Dasturni ochish](#1-dasturni-ochish)
2. [Qurilmada debugging'ni yoqish](#2-qurilmada-debuggingni-yoqish)
3. [Qurilmani ulash](#3-qurilmani-ulash)
4. [Ishlatish](#4-ishlatish)
5. [Muammo chiqsa](#5-muammo-chiqsa)
6. [Bilib qo'ying](#6-bilib-qoying)

## 1. Dasturni ochish

ZIP'ni yuklab, ikki marta bosib oching. Keyin kompyuteringizga qarab davom eting.

### Mac

1. **Android Yordamchi**ni ikki marta bosing.
2. Mac "ochib bo'lmadi" deb ogohlantirsa, bu dastur App Store'dan emasligi uchun. **Tizim sozlamalari → Maxfiylik va xavfsizlik**ga kiring, pastda **Baribir ochish** (Open Anyway) ni bosing.
3. "Python kerak" yoki "command line developer tools" oynasi chiqsa, **O'rnatish** (Install) ni bosing. Tugagach, dasturni qayta oching.

### Windows

1. [python.org/downloads](https://www.python.org/downloads/) saytidan Python'ni o'rnating. O'rnatish oynasida **Add python.exe to PATH** katagini belgilang.
2. ZIP'dan chiqqan papkadagi **Windows uchun.bat**ni ikki marta bosing.
3. Qora oyna ochiladi, dastur ishlayotganda uni yopmang.

### Linux

```bash
sh "Linux uchun.sh"
```

Dastur brauzerda ochiladi. Birinchi marta quyidagi tugma chiqsa, uni bosing: dasturga kerakli ADB vositasi Google saytidan yuklanadi. Bu bir marta qilinadi.

![ADB'ni yuklab olish tugmasi](rasmlar/adb.png)

## 2. Qurilmada debugging'ni yoqish

"USB debugging" kompyuterga qurilma bilan gaplashishga ruxsat beradi. Usiz dastur hech narsa qila olmaydi.

![Debugging'ni yoqishning uch qadami](rasmlar/debugging.png)

*Chizma. Menyu nomlari telefoningizda biroz boshqacha bo'lishi mumkin.*

| Qurilma | Qayerni 7 marta bosish kerak | Keyin qayerda yoqiladi |
|---|---|---|
| Ko'p Android telefonlar | Sozlamalar → Telefon haqida → **Build number** | Sozlamalar → Tizim → Dasturchi sozlamalari |
| Samsung | Telefon haqida → Dasturiy ta'minot ma'lumoti → **Build number** | Sozlamalarning eng pasti |
| Xiaomi, Redmi, Poco | Telefon haqida → **MIUI / HyperOS versiyasi** | Qo'shimcha sozlamalar → Dasturchi sozlamalari |
| Google TV, Android TV | Settings → System → About → **Android TV OS build** | Settings → System → Developer options |

Xiaomi'da **USB debugging** bilan birga **Install via USB** va **USB debugging (Security settings)** ni ham yoqing.

## 3. Qurilmani ulash

### Telefon: kabel bilan

Ma'lumot uzatadigan kabel bilan ulang, telefonda **Allow** ni bosing. Telefon ro'yxatda chiqadi, **Tanlash**ni bosing (1).

![Ulangan qurilmani tanlash](rasmlar/ulash.png)

### Televizor: Wi-Fi bilan

Kompyuter va televizor bitta Wi-Fi'da bo'lsin. **Uy tarmog'idan qidirish**ni bosing (1), keyin televizoringiz yonidagi tugmani:

- **Ulash** (2): bosing va televizorda **Allow** deng.
- **Juftlash** (3): televizor ekranidagi 6 xonali kodni yozing.
- **Ochish** (4): Apple TV uchun qadamlar ochiladi.

![Televizorni tarmoqdan topish](rasmlar/topish.png)

Ro'yxatda chiqmasa, televizorning IP manzilini (Settings → Network) qo'lda yozib, **Ulash**ni bosing.

> [!IMPORTANT]
> Faqat o'zingizniki yoki egasi ruxsat bergan qurilmani ulang. Qidiruvni ish yoki umumiy Wi-Fi'da emas, uyda ishlating.

## 4. Ishlatish

Shu tartibda boring. Har qadamdan keyin farqini ko'ring, balki keyingisi kerak bo'lmas.

### Tekshirish

**Tekshirishni boshlash**ni bosing (1). Sabab va maslahat tepada chiqadi (2). Keyin solishtirish uchun hisobotni saqlab qo'ying (3). Bu bo'lim sozlamalarni o'zgartirmaydi.

![Tekshirish natijasi](rasmlar/tekshirish.png)

### Tozalash

**Tozalash**ga o'ting (1), ishlatmaydigan ilovalarni belgilang (2), tugmani bosing (3). Tanimagan ilovangizni belgilamang. "Ishlatmasangizgina o'chiring" guruhida ayniqsa ehtiyot bo'ling.

![Keraksiz ilovalarni belgilash](rasmlar/tozalash.png)

Ilovalar butunlay yo'qolmaydi, **Qaytarish** bo'limidan yoqib olasiz.

### Tezlashtirish

- **Animatsiya** (1): oynalar tezroq ochiladi, darhol seziladi.
- **Kesh** (2): vaqtinchalik fayllar o'chadi, rasm va hisoblar qoladi.
- **Optimallash** (3): 10-30 daqiqa olishi mumkin. Qurilmani quvvatga ulab qo'ying.

![Tezlashtirish tugmalari](rasmlar/tezlik.png)

Tugagach, qurilmani o'chirib yoqing.

### TV bosh ekrani

Zavod ekrani o'rniga reklamasiz, pult bilan boshqariladigan yengil ekran qo'yadi. **O'rnatish** (1) qo'yadi, **Eski ekranni qaytarish** (2) olib tashlaydi.

![TV bosh ekrani bo'limi](rasmlar/tv.png)

Televizorda shunday ko'rinadi. Ilovani tepaga qo'yish uchun pultda **OK** ni bosib turing.

![Televizordagi yangi bosh ekran](rasmlar/tvekran.png)

> [!WARNING]
> "Yordamchi ekran"ni televizorning o'zidan o'chirmang, aks holda u bosh ekransiz qolishi mumkin. Faqat dasturdagi **Eski ekranni qaytarish**ni bosing. Shu ekran turganda debugging'ni ham yoqiq qoldiring.

Yangi ekran asosan bosh ekranning o'zini chaqqonlashtiradi. YouTube yoki videoni tezlashtirmaydi. Google TV'ning film tavsiyalari va profillari unda ko'rinmaydi.

### Mikrofon

Telefon qulfini oching, **Sinovni boshlash**ni bosing (1) va tugaguncha baland ovozda sanang. Xulosani o'qing (2), yozuvlarni tinglang (3).

![Mikrofon sinovi natijasi](rasmlar/mikrofon.png)

Natija kuchli ishora beradi, lekin ustaning ko'rigi o'rnini bosmaydi.

### Qaytarish

Bitta ilovani (1) yoki hammasini (2) avvalgi holatiga qaytaradi. Tozalangan kesh qaytmaydi, lekin u keraksiz vaqtinchalik fayllar.

![O'zgarishlarni qaytarish](rasmlar/qaytarish.png)

> [!IMPORTANT]
> Qaytarish ro'yxati shu kompyuterda saqlanadi. Qurilmani tozalagan kompyuterning o'zidan qaytaring.

### Apple TV

Dastur Apple TV'ga o'zgartirish kirita olmaydi. Pult bilan qilinadigan qadamlarni ko'rsatadi, yuqoridan pastga qarab bajaring.

![Apple TV uchun qadamlar](rasmlar/apple.png)

## 5. Muammo chiqsa

| Holat | Nima qilish kerak |
|---|---|
| Telefon ro'yxatda yo'q | Boshqa kabelni sinang, ba'zilari faqat quvvat beradi. Telefon qulfini ochib, **Allow** so'rovini qidiring |
| "Allow bosing" yozuvi turibdi | Qurilma ekraniga qarang. So'rov yo'q bo'lsa, kabelni chiqarib qayta ulang |
| Televizor topilmadi | Ikkalasi bitta Wi-Fi'dami, tekshiring. Mac'da: Tizim sozlamalari → Maxfiylik va xavfsizlik → Mahalliy tarmoq, dasturga ruxsat bering |
| Televizor topildi, lekin tugmasi yo'q | Unda debugging yoqilmagan, [2-bo'lim](#2-qurilmada-debuggingni-yoqish)ga qarang |
| Qidirganda umuman ulanmaydi | Ba'zi arzon qutilar Wi-Fi orqali debugging'ga ruxsat bermaydi |
| Xiaomi'da ilova o'rnatilmadi | **Install via USB** ni yoqib, qayta urinib ko'ring |
| "Bu oyna eskirgan" yoki "Dastur yopilgan" | Brauzer oynasini yopib, dasturni qayta oching |
| O'zgarish qayta yoqqandan keyin yo'qoldi | "Saqlanmoqda" yozuvi tugamasdan qurilma o'chirilgan. Amalni qaytaring va kutib turing |

## 6. Bilib qo'ying

- **Maxfiylik.** Dastur faqat kompyuteringizda ishlaydi va qurilma ma'lumotini internetga yubormaydi. Internet faqat ADB'ni birinchi marta yuklashda kerak.
- **Tugatgach**, bosh ekranni almashtirmagan bo'lsangiz, qurilmada USB debugging'ni o'chirib qo'ying.
- **Nimada sinalgan.** Mac'da, Android 7, Android TV 12, Google TV 12 va Android 15 emulyatorlarida. Haqiqiy qurilmalarda, Windows va Linux'da hali to'liq sinalmagan. Shuning uchun avval bitta ilovani o'chirib, qaytarib ko'ring.
- **Rasmlar** namunaviy ma'lumot bilan olingan.
- Xato topsangiz, [Issues](https://github.com/Tohirjon-Odilov/android-yordamchi/issues) bo'limiga yozing: qurilma modeli, Android versiyasi va xato yozuvi.

<details>
<summary><b>Dasturchilar uchun</b></summary>

| Joy | Vazifasi |
|---|---|
| `dastur/server.py` | Mahalliy server va ADB amallari, faqat Python standart kutubxonasi |
| `dastur/topish.py` | Televizorlarni mDNS orqali topish |
| `dastur/oyna.html` | Brauzerdagi oyna |
| `dastur/ilovalar.json` | O'chirsa bo'ladigan ilovalar ro'yxati |
| `manba/ekran`, `manba/mikrofon` | Ikki Android ilovasining Java kodi |

Manbadan ishga tushirish: `python3 dastur/server.py`

APK, Mac ilovasi va ZIP'ni qayta yig'ish uchun Mac, JDK, Android SDK (`platforms;android-35`, `build-tools;35.0.0`) kerak:

```bash
bash manba/yig.sh
```

Birinchi yig'ishda `manba/kalit.jks` imzo kaliti yaratiladi, u repoga qo'shilmaydi. Boshqa kalit bilan yig'ilgan bosh ekranni eskisining ustiga o'rnatib bo'lmaydi: avval **Eski ekranni qaytarish**ni bosing.

Server faqat `127.0.0.1` da ishlaydi va har so'rovda tasodifiy kalit talab qiladi.

</details>
