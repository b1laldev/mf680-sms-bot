# mf680-sms-bot

MF680 (4G LTE Mobile WiFi, "cho'ntak modem") ichidagi SIM kartaga kelgan
SMS'larni Telegram bot va/yoki webhook'ga forward qiladigan skript.

> **Eslatma:** faqat **o'zingizning SIM kartangizga** keladigan kodlar
> (shaxsiy tasdiqlash kodlari va h.k.) uchun ishlating. Boshqa birovning
> hisobiga tegishli kodlarni ushlab olish uchun ishlatish — noqonuniy.

## Kashfiyot: bu AT-modem emas, balki mini-Android qurilma

Dastlab MF680'ga klassik AT buyruqlari (`AT+CMGL`) orqali ulanish
rejalashtirilgan edi. Lekin qurilmani tekshirganda ma'lum bo'ldiki:

- USB descriptor'ida **RNDIS** (tarmoq) va **ADB (Android Debug Bridge)**
  interfeyslari bor — demak qurilma ichida AT-modem emas, to'liq **Android
  4.4.4** (model: `MIFID`) ishlayotgan ekan.
- ADB **hech qanday avtorizatsiyasiz** ulanadi (xavfsiz bo'lmagan/engineering
  build — ishlab chiqaruvchi ADB'ni qulflamagan).
- `shell` foydalanuvchisida `READ_SMS` ruxsati yo'q va root (`su`) ham yo'q,
  shuning uchun SMS content provider'iga to'g'ridan-to'g'ri kira olmaymiz.
- **Lekin** qurilmaning firmware'i har bir kelgan SMS'ni tizim logiga
  (`logcat`, `SmsReceiverService` tegi ostida) **ochiq matn** holida yozib
  qo'yadi:
  ```
  V/SmsReceiverService(1401): handleSmsReceived messageUri: content://sms/163, address: +998901234567, body: Test
  ```
  Shundan foydalanib SMS o'qiladi — READ_SMS ruxsati yoki root shart emas.

## Qanday ishlaydi

```
                                  +--> SQLite (sms_store.db) --> web-dashboard (LAN, telefon)
MF680 (Android, SIM) --USB/ADB--> logcat --parse--> main.py --|
                                  +--> Telegram bot / webhook (internet bo'lsa)
```

`main.py` har necha soniyada (`POLL_INTERVAL`) logcat buferini o'qiydi,
yangi SMS yozuvlarini (`content://sms/<id>` bo'yicha, oldingisidan kattasi)
topadi. Har bir yangi SMS **avval mahalliy SQLite'ga saqlanadi** (internet
bor-yo'qligidan qat'iy nazar), so'ngra agar Telegram token/chat ID yoki
webhook sozlangan bo'lsa — forward qilinadi. Ishga tushgandagi **eski**
SMS'lar forward qilinmaydi — faqat shu paytdan keyin kelganlar.

### Web-dashboard (internet yo'q bo'lsa ham)

`main.py` ishga tushganda o'zi bilan birga kichik Flask web-server
(`web_app.py`) ham ko'taradi — shu kompyuter bilan bir Wi-Fi/LAN'da bo'lgan
har qanday telefon/noutbukdan brauzer orqali ochiladi:

```
http://<shu-kompyuterning-LAN-IP-manzili>:8765/
```

(`main.py` ishga tushganda konsolda aniq manzilni chiqaradi; `WEB_PORT`
orqali portni o'zgartirish mumkin.)

- Birinchi marta kirishda **kirish kodi** (`DASHBOARD_ACCESS_CODE`, `.env`'da)
  so'raladi. To'g'ri kod kiritilsa, cookie orqali **1 yil davomida** eslab
  qoladi — har safar qayta so'ramaydi.
- Sahifa mobilga mos (responsive), 4 soniyada bir avtomatik yangilanadi,
  har bir SMS yonida Telegram'ga yuborilgan/yuborilmaganini ko'rsatadi.
- Butunlay LAN ichida ishlaydi — internet shart emas.
- Oson eslab qolish uchun `http://mf680.local:8765/` nomi ham e'lon qilinadi
  (mDNS/Bonjour orqali, sudo kerak emas). Ba'zi Android brauzerlarda
  `.local` nomlar ishlamasligi mumkin — shunday holatda IP manzilni ishlating.
- **Sozlamalar** sahifasida (`/settings`) kirish kodini o'zingiz o'zgartira
  olasiz (eski kodni tasdiqlab).

### Qurilmaning o'z admin paneli (WiFi sozlamalari)

MF680'ning o'zi 192.168.100.1'da (ichkarida port 8000) to'liq admin panel
(WiFi SSID/parol, LTE band va h.k.) taqdim etadi. Mac'da bu tarmoqqa
to'g'ridan-to'g'ri RNDIS orqali kirib bo'lmaydi (drayver yo'q, sudo kerak
bo'lardi) — shuning uchun bu panel **ADB/USB orqali tunnel qilinib**,
dashboard'dagi "Qurilma paneli" tugmasi orqali alohida portda
(`http://<IP>:8766/`) ko'rsatiladi. Bir xil login/cookie bilan ishlaydi.

### Hozircha ishlamaydigan/qo'shilmagan narsalar

- **Ovozli qo'ng'iroq (ikki tomonlama gaplashish)** — texnik jihatdan
  imkonsiz: qurilmaning USB tuzilishida audio interfeys umuman yo'q
  (faqat RNDIS + ADB), ovozni USB orqali uzatib bo'lmaydi.
- **SMS yuborish** (dashboard'dan) — rasmiy Android API orqali bloklangan
  (SEND_SMS ruxsati shell'da yo'q); past darajadagi binder-hiyla sinaldi,
  lekin ishlamadi (xato ham chiqmadi, shunchaki hech narsa yubormadi).
- **Qo'ng'iroqlar tarixi** — content provider orqali bloklangan (xuddi
  SMS o'qish avval bloklangani kabi). Logcat orqali o'qish mumkinligini
  tekshirish uchun hali hech bo'lmaganda bitta haqiqiy qo'ng'iroq kerak.

## Talablar

| Narsa | Izoh |
| --- | --- |
| macOS yoki Linux | Windows'da ham ishlashi mumkin, sinalmagan |
| Python 3.9 yoki undan yuqori | |
| USB hub (agar kompyuterda USB-A port yo'q bo'lsa) | |
| MF680'dan kompyuterga **data** USB kabeli | Faqat quvvatlash kabeli ishlamaydi |
| Telegram bot tokeni (ixtiyoriy) | Pastda qanday olish yozilgan |
| **Homebrew/MacPorts/sudo — SHART EMAS** | Hammasi `pip` orqali, user-space'da |

## O'rnatish — boshidan oxirigacha

### 1. Repo'ni olish va virtual muhit

```bash
git clone https://github.com/b1laldev/mf680-sms-bot.git
cd mf680-sms-bot
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 2. macOS'da libusb muammosi (avtomatik hal qilinadi)

`python-libusb1` (`usb1` moduli) tizimda libusb-1.0 kutubxonasini
(odatda Homebrew bilan keladi) qidiradi. Biz buni **pip orqali** olib
kelamiz (`libusb` paketi binary dylib'ni o'z ichiga oladi) va
`usb_backend_fix.py` uni avtomatik kerakli joyga nusxalaydi — Homebrew
shart emas. Bu `android_sms.py` va `doctor.py` ishga tushganda avtomatik
bajariladi, qo'lda hech narsa qilish kerak emas.

### 3. MF680'ni ulash

USB hub orqali MF680'ni **data kabeli** bilan kompyuterga ulang. Tekshirish
(macOS): `system_profiler SPUSBDataType` buyrug'ida VID `05c6` PID `9024`,
nomi `Android` bo'lgan qurilma ko'rinishi kerak.

### 4. Ulanishni tekshirish

```bash
python3 doctor.py
```

Birinchi marta ishga tushganda `adbkey`/`adbkey.pub` (ADB kalit juftligi)
avtomatik yaratiladi. Muvaffaqiyatli bo'lsa, qurilma modeli va hozirgi
logcat'dagi SMS soni chiqadi.

### 5. Sozlash (`.env`)

```bash
cp .env.example .env
```

`.env` faylini oching va to'ldiring:

- `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` va/yoki `WEBHOOK_URL` — ixtiyoriy,
  internet bo'lganda forward qilish uchun.
- `DASHBOARD_ACCESS_CODE` — web-dashboard'ga kirish kodi, o'zingiz tanlang.
- `FLASK_SECRET_KEY` — tasodifiy maxfiy kalit:
  ```bash
  python3 -c "import secrets; print(secrets.token_hex(32))"
  ```
- `WEB_PORT` — standart `8765`, xohlasangiz o'zgartiring.

**`.env` fayli hech qachon git'ga chiqmaydi** (`.gitignore`'da) — tokenlar
va kirish kodi faqat shu kompyuterda qoladi.

### 6. Telegram bot yaratish (ixtiyoriy, lekin eng oson yo'l)

1. Telegram'da [@BotFather](https://t.me/BotFather) ga yozing, `/newbot`
   buyrug'ini yuboring, nom bering — sizga **token** beradi. Shuni
   `TELEGRAM_BOT_TOKEN` ga yozing.
2. [@userinfobot](https://t.me/userinfobot) ga `/start` yozib, o'z chat
   ID'ingizni bilib oling, `TELEGRAM_CHAT_ID` ga yozing.
3. Yangi botingizga Telegram'da **bitta marta** `/start` deb yozing.

### 7. Ishga tushirish

```bash
python3 main.py
```

`ADB orqali qurilmaga ulandi.` va web-dashboard manzili ko'rinsa — tayyor.
SIM'ga SMS kelganda bir necha soniya ichida SQLite'ga saqlanadi (darhol
dashboard'da ko'rinadi) va internet bo'lsa Telegram'ga/webhook'ga ham
tushadi.

## Xavfsizlik haqida eslatma

Bu qurilmada ADB **hech qanday autentifikatsiyasiz** ulanishga ruxsat
beradi — bu ishlab chiqaruvchining xatosi (yoki ataylab qoldirilgan debug
imkoniyati). Amalda bu degani: **shu qurilmaga USB orqali ulangan har
qanday kompyuter** unga to'liq shell darajasida kira oladi. Agar bu
qurilmani ishonchsiz joyda (masalan umumiy/notanish USB zaryadlash
stantsiyasida) zaryadlasangiz, nazariy jihatdan ma'lumotlaringiz xavf
ostida bo'lishi mumkin — shu sababli faqat o'z kabelingiz/zaryadlagichingiz
bilan ishlating.

## Muammolarni bartaraf etish

| Muammo | Yechim |
| --- | --- |
| `doctor.py`: "ULANMADI" | Data kabel ekanini, hub orqali qurilma `system_profiler`'da ko'rinishini tekshiring |
| `FileNotFoundError: cannot find a suitable libusb` | `usb_backend_fix.ensure_libusb_available()` ishlamagan — `pip install -r requirements.txt` to'liq o'tganini tekshiring |
| Telegram'ga xabar bormayapti | Botga avval `/start` yozganingizni, token/chat ID to'g'riligini tekshiring |
| Dashboard ochilmayapti | Telefon va kompyuter bir xil Wi-Fi/LAN'da ekanini, portni (`WEB_PORT`) to'g'ri yozganingizni tekshiring |
| Dashboard kirish kodini unutdim | `.env` faylidagi `DASHBOARD_ACCESS_CODE`'ni ochib ko'ring |

## Fayllar

| Fayl | Vazifasi |
| --- | --- |
| `usb_backend_fix.py` | libusb dylib'ni pip paketidan avtomatik joylashtirish |
| `android_sms.py` | ADB ulanish + logcat'dan SMS parslash |
| `doctor.py` | Ulanishni bir martalik tekshirish |
| `forward.py` | Telegram/webhook'ga yuborish |
| `storage.py` | SQLite'da SMS'larni saqlash (dashboard + dublikat nazorati uchun manba) |
| `web_app.py` | Mobilga mos web-dashboard (kirish kodi + cookie orqali login, sozlamalar) |
| `device_link.py` | ADB ulanishni va lock'ni butun dastur bo'ylab umumiy qilish |
| `adb_tcp.py` | ADB/USB ustida xom TCP tunnel (admin panelga yetish uchun) |
| `panel_proxy.py` | Qurilmaning 192.168.100.1 admin panelini LAN'ga proksi qilish |
| `mdns.py` | `mf680.local` nomini LAN'ga e'lon qilish (Bonjour/mDNS) |
| `main.py` | Asosiy doimiy loop: ADB, saqlash, forward, web-server, proksi |
| `sms_store.db` | SQLite ma'lumotlar bazasi (avtomatik yaraladi, commit qilinmaydi) |
| `adbkey` / `adbkey.pub` | ADB autentifikatsiya kaliti (avtomatik yaraladi, commit qilinmaydi) |

## Litsenziya

MIT — [LICENSE](LICENSE).
