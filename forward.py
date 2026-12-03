"""Kelgan SMS'ni Telegram bot va/yoki webhook'ga yuborish."""
from __future__ import annotations

import requests

from android_sms import SmsMessage


def format_message(sms: SmsMessage) -> str:
    return (
        "\U0001F4F2 Yangi SMS\n"
        f"Kimdan: {sms.sender}\n"
        f"Vaqt: {sms.timestamp}\n\n"
        f"{sms.body}"
    )


def send_telegram(bot_token: str, chat_id: str, text: str, timeout: float = 10.0) -> bool:
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    try:
        resp = requests.post(url, data={"chat_id": chat_id, "text": text}, timeout=timeout)
        resp.raise_for_status()
        return True
    except requests.RequestException as exc:
        print(f"[telegram] yuborishda xato: {exc}")
        return False


def send_webhook(webhook_url: str, sms: SmsMessage, timeout: float = 10.0) -> bool:
    payload = {
        "sender": sms.sender,
        "timestamp": sms.timestamp,
        "body": sms.body,
    }
    try:
        resp = requests.post(webhook_url, json=payload, timeout=timeout)
        resp.raise_for_status()
        return True
    except requests.RequestException as exc:
        print(f"[webhook] yuborishda xato: {exc}")
        return False
