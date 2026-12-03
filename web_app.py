"""Mobilga mos web-dashboard: kirish kodi bilan bir martalik login,
keyin cookie orqali eslab qoladi. Internet yo'q bo'lsa ham (faqat LAN
orqali) SMS'larni ko'rsatadi.
"""
from __future__ import annotations

import os

from flask import Flask, jsonify, redirect, request, session

import storage

app = Flask(__name__)
app.secret_key = os.environ["FLASK_SECRET_KEY"]
app.permanent_session_lifetime = __import__("datetime").timedelta(days=365)

ACCESS_CODE = os.environ["DASHBOARD_ACCESS_CODE"]

LOGIN_PAGE = """
<!doctype html>
<html lang="uz">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kirish</title>
<style>
  body { font-family: -apple-system, system-ui, sans-serif; background:#0f1115; color:#e6e6e6;
         display:flex; align-items:center; justify-content:center; height:100vh; margin:0; }
  form { background:#1a1d24; padding:28px 24px; border-radius:14px; width:min(320px,90vw); }
  h1 { font-size:20px; margin:0 0 18px; text-align:center; }
  input { width:100%; box-sizing:border-box; padding:14px; font-size:18px; border-radius:10px;
          border:1px solid #333; background:#0f1115; color:#fff; margin-bottom:14px; text-align:center;
          letter-spacing:2px; }
  button { width:100%; padding:14px; font-size:16px; border:none; border-radius:10px;
           background:#3b82f6; color:#fff; font-weight:600; }
  .err { color:#f87171; text-align:center; margin-bottom:12px; font-size:14px; }
</style>
</head>
<body>
  <form method="post">
    <h1>SMS Dashboard</h1>
    __ERR__
    <input name="code" placeholder="Kirish kodi" autofocus autocomplete="off">
    <button type="submit">Kirish</button>
  </form>
</body>
</html>
"""

DASHBOARD_PAGE = """
<!doctype html>
<html lang="uz">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SMS Dashboard</title>
<style>
  * { box-sizing:border-box; }
  body { font-family: -apple-system, system-ui, sans-serif; background:#0f1115; color:#e6e6e6;
         margin:0; padding:16px; }
  h1 { font-size:18px; margin:0 0 16px; }
  .msg { background:#1a1d24; border-radius:12px; padding:14px 16px; margin-bottom:10px; }
  .meta { display:flex; justify-content:space-between; font-size:12px; color:#9ca3af; margin-bottom:6px; }
  .body { font-size:16px; word-wrap:break-word; white-space:pre-wrap; }
  .tg { font-size:11px; padding:2px 7px; border-radius:6px; }
  .tg.sent { background:#064e3b; color:#6ee7b7; }
  .tg.notsent { background:#422006; color:#fbbf24; }
  .empty { color:#6b7280; text-align:center; margin-top:40px; }
</style>
</head>
<body>
  <h1>Kelgan SMS'lar</h1>
  <div id="list"></div>
  <div class="empty" id="empty" style="display:none">Hozircha SMS yo'q</div>
<script>
async function load() {
  const res = await fetch('/api/messages');
  const data = await res.json();
  const list = document.getElementById('list');
  const empty = document.getElementById('empty');
  if (data.length === 0) { list.innerHTML = ''; empty.style.display = 'block'; return; }
  empty.style.display = 'none';
  list.innerHTML = data.map(m => `
    <div class="msg">
      <div class="meta">
        <span>${m.sender}</span>
        <span>${m.sms_timestamp}</span>
      </div>
      <div class="body">${m.body.replace(/</g, '&lt;')}</div>
      <span class="tg ${m.telegram_sent ? 'sent' : 'notsent'}">${m.telegram_sent ? 'Telegram: yuborildi' : 'Telegram: yuborilmadi'}</span>
    </div>`).join('');
}
load();
setInterval(load, 4000);
</script>
</body>
</html>
"""


def _logged_in() -> bool:
    return session.get("authed") is True


@app.route("/login", methods=["GET", "POST"])
def login():
    err = ""
    if request.method == "POST":
        if request.form.get("code", "").strip() == ACCESS_CODE:
            session.permanent = True
            session["authed"] = True
            return redirect("/")
        err = '<div class="err">Noto\'g\'ri kod</div>'
    return LOGIN_PAGE.replace("__ERR__", err)


@app.route("/")
def dashboard():
    if not _logged_in():
        return redirect("/login")
    return DASHBOARD_PAGE


@app.route("/api/messages")
def api_messages():
    if not _logged_in():
        return jsonify({"error": "unauthorized"}), 401
    messages = storage.list_messages(limit=200)
    return jsonify(
        [
            {
                "sms_id": m.sms_id,
                "sender": m.sender,
                "sms_timestamp": m.sms_timestamp,
                "body": m.body,
                "telegram_sent": m.telegram_sent,
            }
            for m in messages
        ]
    )


def run(port: int) -> None:
    storage.init_db()
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)
