"""IP manzil o'rniga oson eslab qolinadigan `http://mf680.local:PORT/`
nomidan foydalanish uchun mDNS (Bonjour) orqali e'lon qilish.

Hech qanday sudo yoki tizim sozlamasi kerak emas — bu kompyuterning o'zi
jarayon ichidan "men mf680.local nomiman" deb LAN'ga e'lon qiladi (iOS va
Android telefonlar buni avtomatik tanib oladi).
"""
from __future__ import annotations

import socket

from zeroconf import ServiceInfo, Zeroconf

_zeroconf: Zeroconf | None = None
_infos: list[ServiceInfo] = []


def _local_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    finally:
        s.close()


def announce(hostname: str, ports: dict[str, int]) -> None:
    """`hostname` (masalan "mf680") nomini LAN'ga e'lon qiladi.

    `ports`: {"dashboard": 8765, "panel": 8766} kabi — har biri uchun
    alohida _http._tcp xizmat yozuvi yaratiladi, hammasi bitta `.local`
    nomga ishora qiladi.
    """
    global _zeroconf
    ip = _local_ip()
    server = f"{hostname}.local."
    _zeroconf = Zeroconf()
    for name, port in ports.items():
        info = ServiceInfo(
            type_="_http._tcp.local.",
            name=f"{hostname}-{name}._http._tcp.local.",
            addresses=[socket.inet_aton(ip)],
            port=port,
            server=server,
        )
        _zeroconf.register_service(info)
        _infos.append(info)
