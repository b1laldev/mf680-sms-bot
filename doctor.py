#!/usr/bin/env python3
"""MF680'ga ADB (USB) orqali ulanishni tekshiradigan skript.

Ishlatish: python3 doctor.py
"""
import sys

from android_sms import SMS_LOG_RE, connect


def main() -> int:
    print("ADB (USB) orqali qurilmaga ulanishga urinilmoqda...")
    try:
        device = connect(auth_timeout_s=10)
    except Exception as exc:  # noqa: BLE001
        print(f"ULANMADI: {type(exc).__name__}: {exc}")
        print("\nTekshiring:")
        print("  - USB hub+kabel to'g'ri ulanganmi (system_profiler SPUSBDataType'da")
        print("    VID=05c6 PID=9024 'Android' qurilma ko'rinishi kerak)")
        print("  - requirements.txt'dagi barcha paketlar o'rnatilganmi")
        return 1

    print("ULANDI.\n")
    model = device.shell("getprop ro.product.model").strip()
    brand = device.shell("getprop ro.product.brand").strip()
    android_ver = device.shell("getprop ro.build.version.release").strip()
    print(f"Model: {model}  Brand: {brand}  Android: {android_ver}")

    raw = device.shell("logcat -d -v time 2>&1")
    found = [l for l in raw.splitlines() if SMS_LOG_RE.search(l)]
    print(f"\nLogcat buferida hozircha {len(found)} ta SMS yozuvi bor (eski test SMS'lar bo'lishi mumkin).")
    print("Hammasi tayyor — main.py'ni ishga tushirishingiz mumkin.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
