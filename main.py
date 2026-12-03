#!/usr/bin/env python3
"""MF680'dagi SIM'ga kelgan SMS'larni ADB/logcat orqali o'qib:

  1) mahalliy SQLite'da saqlaydi (internet bo'lsa ham, bo'lmasa ham),
  2) web-dashboard orqali ko'rsatadi (LAN orqali, telefon brauzeridan),
  3) internet bo'lsa Telegram bot/webhook'ga ham forward qiladi.
"""
from __future__ import annotations

import os
import threading
import time

from dotenv import load_dotenv

load_dotenv()  # web_app/storage import vaqtida env o'qigani uchun bu yerda, boshida bo'lishi kerak

import device_link  # noqa: E402
import mdns  # noqa: E402
import panel_proxy  # noqa: E402
import storage  # noqa: E402
import web_app  # noqa: E402
from android_sms import parse_sms_log  # noqa: E402
from forward import format_message, send_telegram, send_webhook  # noqa: E402


def run() -> None:
    poll_interval = float(os.getenv("POLL_INTERVAL", "5"))
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    webhook_url = os.getenv("WEBHOOK_URL")
    web_port = int(os.getenv("WEB_PORT", "8765"))
    panel_port = int(os.getenv("PANEL_PORT", "8766"))

    storage.init_db()

    threading.Thread(target=web_app.run, args=(web_port,), daemon=True).start()
    threading.Thread(target=panel_proxy.run, args=(panel_port,), daemon=True).start()
    try:
        mdns.announce("mf680", {"dashboard": web_port, "panel": panel_port})
        print("mDNS: http://mf680.local:%d/ deb ham ochish mumkin" % web_port)
    except Exception as exc:  # noqa: BLE001
        print(f"mDNS e'lon qilinmadi ({exc}), faqat IP orqali ishlaydi")

    print(f"Web-dashboard: http://<shu-kompyuter-IP>:{web_port}/ (LAN orqali, telefon brauzeridan ham ochiladi)")
    print(f"Qurilma admin paneli (proksi): http://<shu-kompyuter-IP>:{panel_port}/")

    last_id = storage.get_last_sms_id()
    bootstrapped = last_id > 0

    while True:
        try:
            raw = device_link.shell("logcat -d -v time 2>&1")
        except Exception as exc:  # noqa: BLE001
            print(f"ADB aloqasi yo'q ({exc}), {poll_interval}s dan keyin qayta urinamiz...")
            time.sleep(poll_interval)
            continue

        if not bootstrapped:
            # Birinchi ishga tushganda logcat'da turgan ESKI SMS'larni forward
            # qilmaymiz — faqat shu paytdan keyingi eng katta id'ni asos qilib olamiz.
            existing = parse_sms_log(raw)
            last_id = max((m.sms_id for m in existing), default=0)
            bootstrapped = True
            print(f"Boshlang'ich holat: last_sms_id={last_id} (eski SMS'lar o'tkazib yuborildi)")
        else:
            messages = [m for m in parse_sms_log(raw) if m.sms_id > last_id]
            messages.sort(key=lambda m: m.sms_id)

            for sms in messages:
                sent_ok = False
                if bot_token and chat_id:
                    sent_ok = send_telegram(bot_token, chat_id, format_message(sms)) or sent_ok
                if webhook_url:
                    sent_ok = send_webhook(webhook_url, sms) or sent_ok

                storage.save_message(sms.sms_id, sms.sender, sms.timestamp, sms.body, sent_ok)
                last_id = sms.sms_id
                status = "forward qilindi" if sent_ok else "saqlandi (faqat web-dashboard'da, forward muvaffaqiyatsiz/sozlanmagan)"
                print(f"{status}: {sms.sender} -> {sms.body!r}")

        time.sleep(poll_interval)


if __name__ == "__main__":
    run()
