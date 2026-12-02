#!/usr/bin/env python3
"""MF680'dagi SIM'ga kelgan SMS'larni Telegram bot/webhook'ga forward qiladi.

Doimiy ishlaydigan jarayon: har POLL_INTERVAL soniyada AT+CMGL bilan SMS
ro'yxatini tekshiradi, yangilarini topib yuboradi.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv

from forward import format_message, send_telegram, send_webhook
from modem import Modem, ModemError, SmsMessage

SEEN_FILE = Path(__file__).parent / "seen.json"
MAX_SEEN = 500


def sms_hash(sms: SmsMessage) -> str:
    raw = f"{sms.sender}|{sms.timestamp}|{sms.body}".encode()
    return hashlib.sha256(raw).hexdigest()


def load_seen() -> set[str]:
    if SEEN_FILE.exists():
        return set(json.loads(SEEN_FILE.read_text()))
    return set()


def save_seen(seen: set[str]) -> None:
    trimmed = list(seen)[-MAX_SEEN:]
    SEEN_FILE.write_text(json.dumps(trimmed))


def run() -> None:
    load_dotenv()

    port = os.environ["MODEM_PORT"]
    baudrate = int(os.getenv("MODEM_BAUDRATE", "115200"))
    poll_interval = float(os.getenv("POLL_INTERVAL", "5"))
    delete_after_forward = os.getenv("DELETE_AFTER_FORWARD", "true").lower() == "true"

    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    webhook_url = os.getenv("WEBHOOK_URL")

    if not bot_token and not webhook_url:
        raise SystemExit("TELEGRAM_BOT_TOKEN yoki WEBHOOK_URL dan kamida bittasi kerak (.env)")

    seen = load_seen()
    print(f"Modem: {port} @ {baudrate}, poll={poll_interval}s, delete_after_forward={delete_after_forward}")

    while True:
        modem = Modem(port, baudrate)
        try:
            modem.open()
            print("Modemga ulandi.")
            while True:
                try:
                    messages = modem.list_messages("ALL")
                except ModemError as exc:
                    print(f"CMGL xato: {exc}")
                    time.sleep(poll_interval)
                    continue

                for sms in messages:
                    h = sms_hash(sms)
                    if h in seen:
                        continue

                    text = format_message(sms)
                    ok = True
                    if bot_token and chat_id:
                        ok = send_telegram(bot_token, chat_id, text) and ok
                    if webhook_url:
                        ok = send_webhook(webhook_url, sms) and ok

                    if ok:
                        seen.add(h)
                        save_seen(seen)
                        print(f"Forward qilindi: {sms.sender} ({sms.timestamp})")
                        if delete_after_forward:
                            try:
                                modem.delete_message(sms.index)
                            except ModemError as exc:
                                print(f"O'chirishda xato (index={sms.index}): {exc}")
                    else:
                        print(f"Forward MUVAFFAQIYATSIZ, qayta urinamiz: {sms.sender}")

                time.sleep(poll_interval)
        except Exception as exc:  # port uzilib qolishi mumkin
            print(f"Modem bilan aloqa uzildi ({exc}), 5s dan keyin qayta ulanamiz...")
            modem.close()
            time.sleep(5)


if __name__ == "__main__":
    run()
