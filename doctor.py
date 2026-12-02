#!/usr/bin/env python3
"""Hub+kabel kelgach birinchi ishga tushiriladigan skript.

MF680 qaysi /dev/cu.* portda AT buyruqlariga javob berayotganini topadi.
Ishlatish: python3 doctor.py
"""
from __future__ import annotations

import glob
import sys
import time

import serial

CANDIDATE_GLOBS = [
    "/dev/cu.usbmodem*",
    "/dev/cu.usbserial*",
    "/dev/cu.wchusbserial*",
    "/dev/cu.SLAB_USBtoUART*",
    "/dev/cu.*",
]

BAUD_RATES = [115200, 9600, 57600, 460800]

SKIP_SUBSTRINGS = ("Bluetooth", "BLTH", "TWS", "debug-console")


def candidate_ports():
    seen = set()
    for pattern in CANDIDATE_GLOBS:
        for path in sorted(glob.glob(pattern)):
            if path in seen or any(s in path for s in SKIP_SUBSTRINGS):
                continue
            seen.add(path)
            yield path


def try_at(port: str, baud: int) -> str | None:
    try:
        with serial.Serial(port, baud, timeout=1) as ser:
            ser.write(b"AT\r\n")
            time.sleep(0.3)
            resp = ser.read(ser.in_waiting or 64)
            if b"OK" in resp:
                return resp.decode(errors="replace").strip()
    except (serial.SerialException, OSError):
        return None
    return None


def main() -> int:
    ports = list(candidate_ports())
    if not ports:
        print("Hech qanday /dev/cu.* port topilmadi.")
        print("Tekshiring: kabel data liniyasi bormi, hub orqali qurilma ko'rinyaptimi (System Information > USB).")
        return 1

    print(f"{len(ports)} ta nomzod port topildi: {ports}\n")
    found = []
    for port in ports:
        for baud in BAUD_RATES:
            print(f"-> {port} @ {baud} ...", end=" ", flush=True)
            resp = try_at(port, baud)
            if resp:
                print(f"AT JAVOB BERDI: {resp!r}")
                found.append((port, baud))
                break
            print("javob yo'q")

    if not found:
        print("\nHech bir port AT buyrug'iga javob bermadi.")
        print("Mumkin bo'lgan sabablar: qurilma hali modem rejimiga o'tmagan, yoki bu AT portni")
        print("umuman chiqarmaydi (faqat tarmoq adapteri sifatida ishlaydi).")
        return 1

    print("\n=== Ishlaydigan portlar ===")
    for port, baud in found:
        print(f"  {port}  (baud={baud})")
    print("\nShu port(lar)ni .env faylidagi MODEM_PORT ga yozing.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
