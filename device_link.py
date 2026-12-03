"""Qurilmaga yagona ADB/USB ulanishni butun dastur bo'ylab umumiy qilib
beradi. USB ulanish bir vaqtda faqat bitta "egasi"ga ruxsat beradi, shuning
uchun logcat so'rovlari (main.py) va admin-panel tunneli (panel_proxy.py)
BITTA ulanishni, lock bilan navbat kutib, ishlatishi kerak.
"""
from __future__ import annotations

import threading

import adb_tcp
from android_sms import connect

_lock = threading.Lock()
_device = None


def _ensure_connected():
    global _device
    if _device is None:
        _device = connect(auth_timeout_s=10)
    return _device


def shell(command: str, transport_timeout_s: float = 15.0) -> str:
    """Qurilmada shell buyrug'ini bajaradi, uzilgan bo'lsa qayta ulanadi."""
    global _device
    with _lock:
        try:
            device = _ensure_connected()
            return device.shell(command, transport_timeout_s=transport_timeout_s)
        except Exception:  # noqa: BLE001
            _device = None
            device = _ensure_connected()
            return device.shell(command, transport_timeout_s=transport_timeout_s)


def tcp(port: int, request_bytes: bytes, timeout_s: float = 15.0) -> bytes:
    """Qurilmaning ichki `port`'iga xom TCP so'rov yuboradi (admin panel uchun)."""
    global _device
    with _lock:
        try:
            device = _ensure_connected()
            return adb_tcp.tcp_roundtrip(device, port, request_bytes, timeout_s, timeout_s)
        except Exception:  # noqa: BLE001
            _device = None
            device = _ensure_connected()
            return adb_tcp.tcp_roundtrip(device, port, request_bytes, timeout_s, timeout_s)
