"""MF680 (Android asosida ishlaydigan) qurilmaga ADB (USB) orqali ulanib,
tizim logidan (logcat) kelgan SMS'larni o'qish.

MF680'da oddiy `shell` foydalanuvchisida READ_SMS ruxsati yo'q va root
(`su`) ham yo'q, shuning uchun SMS content provider'iga to'g'ridan-to'g'ri
kira olmaymiz. Lekin bu qurilmaning firmware'i (engineering/debug build)
har bir kelgan SMS'ni ``SmsReceiverService`` tegi ostida logcat'ga ochiq
matn holida yozib qo'yadi — shundan foydalanamiz.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import usb_backend_fix

usb_backend_fix.ensure_libusb_available()

from adb_shell.adb_device import AdbDeviceUsb  # noqa: E402
from adb_shell.auth.keygen import keygen  # noqa: E402
from adb_shell.auth.sign_pythonrsa import PythonRSASigner  # noqa: E402

KEY_PATH = Path(__file__).parent / "adbkey"

SMS_LOG_RE = re.compile(
    r"^(?P<ts>\S+ \S+).*handleSmsReceived messageUri: content://sms/(?P<id>\d+), "
    r"address: (?P<addr>[^,]+), body: (?P<body>.*)$"
)


@dataclass
class SmsMessage:
    sms_id: int
    sender: str
    timestamp: str
    body: str


def _load_signer() -> PythonRSASigner:
    if not KEY_PATH.exists():
        keygen(str(KEY_PATH))
    priv = KEY_PATH.read_text()
    pub = Path(f"{KEY_PATH}.pub").read_text()
    return PythonRSASigner(pub, priv)


def connect(auth_timeout_s: float = 10.0) -> AdbDeviceUsb:
    device = AdbDeviceUsb()
    device.connect(rsa_keys=[_load_signer()], auth_timeout_s=auth_timeout_s)
    return device


def parse_sms_log(raw: str) -> list[SmsMessage]:
    """Logcat matnidan barcha SMS yozuvlarini ajratib oladi (eskisi ham)."""
    messages: list[SmsMessage] = []
    for line in raw.splitlines():
        m = SMS_LOG_RE.search(line)
        if m:
            messages.append(
                SmsMessage(
                    sms_id=int(m.group("id")),
                    sender=m.group("addr"),
                    timestamp=m.group("ts"),
                    body=m.group("body"),
                )
            )
    return messages


def read_all_sms(device: AdbDeviceUsb) -> list[SmsMessage]:
    """Hozirgi logcat buferidagi barcha SMS yozuvlarini qaytaradi (eskisi ham)."""
    return parse_sms_log(device.shell("logcat -d -v time 2>&1"))
