# mf680-sms-bot

MF680 (4G LTE Mobile WiFi, "cho'ntak modem") ichidagi SIM kartaga kelgan
SMS'larni AT buyruqlari orqali o'qib, Telegram bot va/yoki webhook'ga
forward qiladigan skript. Qurilmaning veb-admin panelida SMS funksiyasi
yo'qligi uchun to'g'ridan-to'g'ri modemning USB AT-portiga ulaniladi.

> **Eslatma:** faqat **o'zingizning SIM kartangizga** keladigan kodlar
> (shaxsiy tasdiqlash kodlari va h.k.) uchun ishlating. Boshqa birovning
> hisobiga tegishli kodlarni ushlab olish uchun ishlatish — noqonuniy.

## Qanday ishlaydi

```
MF680 (SIM) --USB--> Komputer --AT+CMGL--> modem.py --> forward.py --> Telegram/Webhook
```

`main.py` har necha soniyada (`POLL_INTERVAL`) modemdan SMS ro'yxatini
so'raydi, yangilarini topadi, forward qiladi va (xohlasangiz) SIM
xotirasidan o'chiradi.

## Talablar

| Narsa | Izoh |
| --- | --- |
| macOS yoki Linux | Windows'da ham ishlaydi, faqat port nomi boshqacha (`COM3` kabi) |
| Python 3.9 yoki undan yuqori | `python3 --version` bilan tekshiring |
| USB hub (agar kompyuterda USB-A port yo'q bo'lsa, masalan MacBook Air) | |
| MF680'dan kompyuterga **data** USB kabeli | Faqat quvvatlash kabeli ishlamaydi |
| Telegram bot tokeni (ixtiyoriy) | Pastda qanday olish yozilgan |

## O'rnatish — boshidan oxirigacha

### 1. Python borligini tekshirish

```bash
python3 --version
```

Agar o'rnatilmagan bo'lsa (macOS): [python.org](https://www.python.org/downloads/)
dan yuklab oling yoki `brew install python3` (Homebrew bo'lsa).

### 2. Repo'ni olish

```bash
git clone https://github.com/b1laldev/mf680-sms-bot.git
cd mf680-sms-bot
```

### 3. Virtual muhit va kutubxonalar

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 4. MF680'ni ulash

USB hub orqali MF680'ni **data kabeli** bilan kompyuterga ulang (faqat
quvvatlash kabeli bo'lsa, qurilma port sifatida ko'rinmaydi).

### 5. Portni topish

```bash
python3 doctor.py
```

Bu skript barcha `/dev/cu.*` (yoki Linux'da `/dev/ttyUSB*`) portlarni va
bir nechta baud tezlikni sinab, `AT` buyrug'iga `OK` qaytargan portni
topib beradi. Masalan: `/dev/cu.usbmodem1101`.

### 6. Sozlash (`.env`)

```bash
cp .env.example .env
```

`.env` faylini oching va to'ldiring:

- `MODEM_PORT` — 5-qadamda topilgan port
- `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` — pastga qarang
- `WEBHOOK_URL` — ixtiyoriy, agar o'z serveringizga ham yubormoqchi bo'lsangiz

### 7. Telegram bot yaratish (ixtiyoriy, lekin eng oson yo'l)

1. Telegram'da [@BotFather](https://t.me/BotFather) ga yozing, `/newbot`
   buyrug'ini yuboring, nom bering — sizga **token** beradi
   (`123456:ABC-DEF...` ko'rinishida). Shuni `TELEGRAM_BOT_TOKEN` ga yozing.
2. O'z chat ID'ingizni bilish uchun [@userinfobot](https://t.me/userinfobot)
   ga `/start` yozing — u sizning ID raqamingizni qaytaradi. Shuni
   `TELEGRAM_CHAT_ID` ga yozing.
3. Yangi botingizga Telegram'da **bitta marta** `/start` deb yozing
   (aks holda bot sizga xabar yubora olmaydi).

### 8. Ishga tushirish

```bash
python3 main.py
```

Konsolda `Modemga ulandi.` ko'rinsa — tayyor. Endi SIM'ga SMS kelganda bir
necha soniya ichida Telegram'ga/webhook'ga tushadi.

## Doimiy fonda ishlashi uchun (macOS, ixtiyoriy)

Kompyuterni qayta ishga tushirganda ham avtomatik ishlashi uchun `launchd`
orqali sozlash mumkin — `~/Library/LaunchAgents/com.mf680.smsbot.plist`
fayli yarating:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.mf680.smsbot</string>
  <key>ProgramArguments</key>
  <array>
    <string>/Users/USERNAME/Documents/code/mf680-sms-bot/.venv/bin/python3</string>
    <string>/Users/USERNAME/Documents/code/mf680-sms-bot/main.py</string>
  </array>
  <key>WorkingDirectory</key><string>/Users/USERNAME/Documents/code/mf680-sms-bot</string>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
</dict>
</plist>
```

So'ngra: `launchctl load ~/Library/LaunchAgents/com.mf680.smsbot.plist`

## Muammolarni bartaraf etish

| Muammo | Yechim |
| --- | --- |
| `doctor.py` hech qanday port topmadi | Boshqa (data) kabel sinang; hub/kompyuter qayta ulang; `system_profiler SPUSBDataType` (macOS) bilan qurilma ko'rinayotganini tekshiring |
| Port topildi, lekin `main.py`da `CMGL xato` | Modem text rejimni (`AT+CMGF=1`) qo'llamasligi mumkin — `modem.py`ni PDU rejimiga moslashtirish kerak bo'ladi |
| Telegram'ga xabar bormayapti | Botga avval `/start` yozganingizni, token/chat ID to'g'ri yozilganini tekshiring |
| Bir xil SMS qayta-qayta yuborilyapti | `DELETE_AFTER_FORWARD=true` qiling yoki `seen.json` faylini tekshiring |

## Fayllar

| Fayl | Vazifasi |
| --- | --- |
| `doctor.py` | Portni topish va AT buyrug'ini sinash |
| `modem.py` | AT/seriya qatlami: SMS o'qish, o'chirish |
| `forward.py` | Telegram/webhook'ga yuborish |
| `main.py` | Asosiy doimiy loop, dedup, qayta ulanish |
| `seen.json` | Allaqachon forward qilingan SMS'lar hash ro'yxati (avtomatik yaraladi, commit qilinmaydi) |

## Litsenziya

MIT — [LICENSE](LICENSE).
