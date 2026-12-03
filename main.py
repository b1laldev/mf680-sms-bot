#!/usr/bin/env python3
"""MF680'dagi SIM'ga kelgan SMS'larni ADB/logcat orqali o'qib, Telegram
bot va/yoki webhook'ga forward qiladi.

Doimiy ishlaydigan jarayon: har POLL_INTERVAL soniyada logcat buferini
tekshiradi, yangi SMS topsa forward qiladi.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv

from android_sms import connect, read_all_sms
from forward import format_message, send_telegram, send_webhook

STATE_FILE = Path(__file__).parent / "state.json"


def load_last_id() -> int | None:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text()).get("last_sms_id")
    return None


def save_last_id(last_id: int) -> None:
    STATE_FILE.write_text(json.dumps({"last_sms_id": last_id}))


def run() -> None:
    load_dotenv()

    poll_interval = float(os.getenv("POLL_INTERVAL", "5"))
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    webhook_url = os.getenv("WEBHOOK_URL")

    if not bot_token and not webhook_url:
        raise SystemExit("TELEGRAM_BOT_TOKEN yoki WEBHOOK_URL dan kamida bittasi kerak (.env)")

    last_id = load_last_id()

    while True:
        try:
            device = connect(auth_timeout_s=10)
            print("ADB orqali qurilmaga ulandi.")
        except Exception as exc:  # noqa: BLE001
            print(f"Ulanib bo'lmadi ({exc}), 5s dan keyin qayta urinamiz...")
            time.sleep(5)
            continue

        if last_id is None:
            # Birinchi ishga tushganda logcat'da turgan ESKI SMS'larni forward
            # qilmaymiz — faqat shu paytdan keyingi eng katta id'ni asos qilib olamiz.
            existing = read_all_sms(device)
            last_id = max((m.sms_id for m in existing), default=0)
            save_last_id(last_id)
            print(f"Boshlang'ich holat: last_sms_id={last_id} (eski SMS'lar o'tkazib yuborildi)")

        try:
            while True:
                messages = [m for m in read_all_sms(device) if m.sms_id > last_id]
                messages.sort(key=lambda m: m.sms_id)

                for sms in messages:
                    text = format_message(sms)
                    ok = True
                    if bot_token and chat_id:
                        ok = send_telegram(bot_token, chat_id, text) and ok
                    if webhook_url:
                        ok = send_webhook(webhook_url, sms) and ok

                    if ok:
                        last_id = sms.sms_id
                        save_last_id(last_id)
                        print(f"Forward qilindi: {sms.sender} -> {sms.body!r}")
                    else:
                        print(f"Forward MUVAFFAQIYATSIZ, keyingi aylanishda qayta urinamiz: {sms.sender}")
                        break  # tartibni buzmaslik uchun shu yerda to'xtaymiz

                time.sleep(poll_interval)
        except Exception as exc:  # noqa: BLE001
            print(f"ADB aloqasi uzildi ({exc}), 5s dan keyin qayta ulanamiz...")
            time.sleep(5)


if __name__ == "__main__":
    run()
