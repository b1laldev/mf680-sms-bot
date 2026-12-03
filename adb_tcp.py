"""ADB/USB orqali qurilmaning ICHKI tarmoq portlariga (masalan admin panel
8000-port) xom TCP tunnel ochish.

Mac'da RNDIS drayveri (HoRNDIS) yo'q, shuning uchun 192.168.100.1'ga
to'g'ridan-to'g'ri tarmoq orqali kirib bo'lmaydi. Lekin ADB protokolining
o'zi "tcp:<port>" xizmatiga ulanishni qo'llab-quvvatlaydi (`adb forward`
aslida shu asosda ishlaydi) — bu modul shu xom protokolni ADB/USB ulanishi
ustida qo'lda amalga oshiradi.
"""
from __future__ import annotations

from adb_shell import constants
from adb_shell.adb_message import AdbMessage

_CHUNK_SIZE = 4096


def tcp_roundtrip(
    device,
    port: int,
    request_bytes: bytes,
    transport_timeout_s: float = 15.0,
    read_timeout_s: float = 15.0,
) -> bytes:
    """Qurilmaning ichki `port`'iga `request_bytes`'ni yuboradi va javobni
    (CLSE kelguncha yoki timeout bo'lguncha) qaytaradi.
    """
    adb_info = device._open(  # noqa: SLF001
        f"tcp:{port}".encode(), transport_timeout_s, read_timeout_s, None
    )

    for i in range(0, len(request_bytes), _CHUNK_SIZE):
        chunk = request_bytes[i : i + _CHUNK_SIZE]
        msg = AdbMessage(constants.WRTE, adb_info.local_id, adb_info.remote_id, chunk)
        device._io_manager.send(msg, adb_info)  # noqa: SLF001
        device._io_manager.read([constants.OKAY], adb_info)  # noqa: SLF001

    try:
        return b"".join(device._read_until_close(adb_info))  # noqa: SLF001
    except Exception:  # noqa: BLE001
        # Server WRTE jo'natib CLSE yubormasdan ulanishni ushlab turishi
        # mumkin (HTTP keep-alive) — shu paytgacha kelgan narsa bilan
        # qanoatlanamiz.
        return b""
