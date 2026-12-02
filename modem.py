"""AT buyruqlari orqali modem bilan ishlash: SMS o'qish, parslash, o'chirish."""
from __future__ import annotations

import re
import time
from dataclasses import dataclass

import serial

CMGL_HEADER_RE = re.compile(
    r'\+CMGL:\s*(\d+),"([^"]*)","([^"]*)",[^,]*,"([^"]*)"'
)


@dataclass
class SmsMessage:
    index: int
    status: str
    sender: str
    timestamp: str
    body: str


class ModemError(RuntimeError):
    pass


class Modem:
    def __init__(self, port: str, baudrate: int = 115200, timeout: float = 3.0):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self._ser: serial.Serial | None = None

    def open(self) -> None:
        self._ser = serial.Serial(self.port, self.baudrate, timeout=self.timeout)
        self._init_text_mode()

    def close(self) -> None:
        if self._ser and self._ser.is_open:
            self._ser.close()

    def _write_line(self, cmd: str) -> None:
        assert self._ser is not None
        self._ser.reset_input_buffer()
        self._ser.write((cmd + "\r\n").encode())

    def _read_until_ok(self, extra_wait: float = 0.3) -> str:
        assert self._ser is not None
        time.sleep(extra_wait)
        deadline = time.time() + self.timeout
        chunks = b""
        while time.time() < deadline:
            if self._ser.in_waiting:
                chunks += self._ser.read(self._ser.in_waiting)
                if b"OK" in chunks or b"ERROR" in chunks:
                    break
            else:
                time.sleep(0.05)
        return chunks.decode(errors="replace")

    def command(self, cmd: str, extra_wait: float = 0.3) -> str:
        self._write_line(cmd)
        resp = self._read_until_ok(extra_wait)
        if "ERROR" in resp:
            raise ModemError(f"{cmd!r} -> {resp!r}")
        return resp

    def _init_text_mode(self) -> None:
        self.command("ATE0")  # echo o'chirish
        self.command("AT+CMGF=1")  # SMS text rejimi

    def list_messages(self, status: str = "ALL") -> list[SmsMessage]:
        """AT+CMGL bilan SMS'larni o'qiydi. Push (+CNMI) ishlamasa ham ishlaydi."""
        raw = self.command(f'AT+CMGL="{status}"', extra_wait=0.6)
        messages: list[SmsMessage] = []
        lines = raw.splitlines()
        i = 0
        while i < len(lines):
            m = CMGL_HEADER_RE.search(lines[i])
            if m:
                index, msg_status, sender, timestamp = m.groups()
                body = lines[i + 1].strip() if i + 1 < len(lines) else ""
                messages.append(SmsMessage(int(index), msg_status, sender, timestamp, body))
                i += 2
                continue
            i += 1
        return messages

    def delete_message(self, index: int) -> None:
        self.command(f"AT+CMGD={index}")
