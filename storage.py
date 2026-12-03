"""Kelgan SMS'larni mahalliy SQLite'da saqlash — ham dublikat oldini olish,
ham web-dashboard uchun manba sifatida ishlatiladi. Internet bo'lmasa ham
(Telegram yuborilmasa ham) xabar shu yerda saqlanib qoladi.
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

DB_PATH = Path(__file__).parent / "sms_store.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    sms_id INTEGER PRIMARY KEY,
    sender TEXT NOT NULL,
    sms_timestamp TEXT NOT NULL,
    body TEXT NOT NULL,
    telegram_sent INTEGER NOT NULL DEFAULT 0,
    received_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


@dataclass
class StoredMessage:
    sms_id: int
    sender: str
    sms_timestamp: str
    body: str
    telegram_sent: bool
    received_at: str


def init_db() -> None:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.executescript(_SCHEMA)
        conn.commit()


def get_last_sms_id() -> int:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        row = conn.execute("SELECT MAX(sms_id) FROM messages").fetchone()
        return row[0] if row and row[0] is not None else 0


def save_message(sms_id: int, sender: str, timestamp: str, body: str, telegram_sent: bool) -> None:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO messages (sms_id, sender, sms_timestamp, body, telegram_sent) "
            "VALUES (?, ?, ?, ?, ?)",
            (sms_id, sender, timestamp, body, int(telegram_sent)),
        )
        conn.commit()


def get_setting(key: str, default: str) -> str:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row[0] if row else default


def set_setting(key: str, value: str) -> None:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        conn.commit()


def list_messages(limit: int = 100) -> list[StoredMessage]:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        rows = conn.execute(
            "SELECT sms_id, sender, sms_timestamp, body, telegram_sent, received_at "
            "FROM messages ORDER BY sms_id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [StoredMessage(*row[:4], bool(row[4]), row[5]) for row in rows]
