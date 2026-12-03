"""MF680'ning o'z admin paneli (qurilma ichida 192.168.100.1:8000'da
ishlaydi) ni ADB/USB tunnel orqali shu LAN'dagi alohida portga proksi
qilish — Mac'da RNDIS drayveri yo'qligi sababli to'g'ridan-to'g'ri tarmoq
orqali ko'rinmaydi, lekin ADB ulanishi orqali ko'rinadi.

Admin panelining statik fayllari ildizdan (``/static/...``) ishora
qilingani uchun bu proksi ALOHIDA portda, prefikssiz (``/``) ishlaydi —
shunda havolalar buzilmaydi. Login session cookie asosiy dashboard bilan
bir xil ``FLASK_SECRET_KEY`` orqali ulashiladi (cookie port bo'yicha emas,
domain bo'yicha ajratiladi, shuning uchun bitta marta kirish ikkalasida
ham ishlaydi).
"""
from __future__ import annotations

import os

from flask import Flask, Response, redirect, request, session

import device_link

DEVICE_PORT = int(os.environ.get("DEVICE_PANEL_PORT", "8000"))

app = Flask(__name__, static_folder=None)
app.secret_key = os.environ["FLASK_SECRET_KEY"]

_HOP_BY_HOP = {"connection", "keep-alive", "transfer-encoding", "content-length"}


def _logged_in() -> bool:
    return session.get("authed") is True


def _parse_response(raw: bytes):
    if b"\r\n\r\n" not in raw:
        return 502, {}, b""

    head, _, body = raw.partition(b"\r\n\r\n")
    lines = head.split(b"\r\n")
    status_line = lines[0].decode("latin1", "replace")
    try:
        status = int(status_line.split(" ")[1])
    except (IndexError, ValueError):
        status = 200

    headers = {}
    for line in lines[1:]:
        if b":" not in line:
            continue
        name, _, value = line.partition(b":")
        headers[name.decode("latin1").strip()] = value.decode("latin1").strip()

    if headers.get("Transfer-Encoding", "").lower() == "chunked":
        body = _dechunk(body)

    return status, headers, body


def _dechunk(data: bytes) -> bytes:
    out = bytearray()
    while data:
        size_line, _, rest = data.partition(b"\r\n")
        try:
            size = int(size_line.strip(), 16)
        except ValueError:
            break
        if size == 0:
            break
        out += rest[:size]
        data = rest[size:].lstrip(b"\r\n")
    return bytes(out)


@app.route("/", defaults={"subpath": ""}, methods=["GET", "POST", "PUT", "DELETE"])
@app.route("/<path:subpath>", methods=["GET", "POST", "PUT", "DELETE"])
def proxy(subpath):
    if not _logged_in():
        return redirect("/login")

    target_path = "/" + subpath
    if request.query_string:
        target_path += "?" + request.query_string.decode("latin1")

    body = request.get_data()
    header_lines = [f"{request.method} {target_path} HTTP/1.1", "Host: 127.0.0.1:8000"]
    for name, value in request.headers.items():
        if name.lower() in ("host", "connection", "cookie", "accept-encoding"):
            continue
        header_lines.append(f"{name}: {value}")
    header_lines.append("Connection: close")
    header_lines.append("Accept-Encoding: identity")
    if body:
        header_lines.append(f"Content-Length: {len(body)}")

    raw_request = ("\r\n".join(header_lines) + "\r\n\r\n").encode("latin1") + body

    raw_response = device_link.tcp(DEVICE_PORT, raw_request)
    status, headers, resp_body = _parse_response(raw_response)

    out_headers = [(k, v) for k, v in headers.items() if k.lower() not in _HOP_BY_HOP]
    return Response(resp_body, status=status, headers=out_headers)


@app.route("/login")
def login_redirect():
    # Login faqat asosiy dashboard'da — shu yerga kelgan bo'lsa, o'shaniki.
    return redirect(f"//{request.host.split(':')[0]}:{os.environ.get('WEB_PORT', '8765')}/login")


def run(port: int) -> None:
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)
