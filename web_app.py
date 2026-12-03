"""Mobilga mos web-dashboard: kirish kodi bilan bir martalik login,
keyin cookie orqali eslab qoladi. Internet yo'q bo'lsa ham (faqat LAN
orqali) SMS'larni ko'rsatadi.
"""
from __future__ import annotations

import os

from flask import Flask, jsonify, redirect, request, session

import storage

PANEL_PORT = int(os.environ.get("PANEL_PORT", "8766"))

app = Flask(__name__)
app.secret_key = os.environ["FLASK_SECRET_KEY"]
app.permanent_session_lifetime = __import__("datetime").timedelta(days=365)


def _access_code() -> str:
    return storage.get_setting("access_code", os.environ["DASHBOARD_ACCESS_CODE"])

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
  nav { display:flex; gap:10px; margin-bottom:16px; }
  nav a { flex:1; text-align:center; padding:10px; border-radius:10px; background:#1a1d24;
          color:#9ca3af; text-decoration:none; font-size:13px; }
  #search { width:100%; box-sizing:border-box; padding:12px; font-size:15px; border-radius:10px;
            border:1px solid #333; background:#1a1d24; color:#fff; margin-bottom:14px; }
  .copy-btn { font-size:11px; padding:2px 8px; border-radius:6px; border:1px solid #333;
              background:#0f1115; color:#9ca3af; margin-left:6px; }
  .copy-btn.copied { color:#6ee7b7; border-color:#064e3b; }
</style>
</head>
<body>
  <nav>
    <a href="#" id="panel-link">Qurilma paneli</a>
    <a href="/settings">Sozlamalar</a>
  </nav>
  <h1>Kelgan SMS'lar</h1>
  <input id="search" placeholder="Qidirish (yuboruvchi yoki matn)...">
  <div id="list"></div>
  <div class="empty" id="empty" style="display:none">Hozircha SMS yo'q</div>
<script>
document.getElementById('panel-link').href =
  `${location.protocol}//${location.hostname}:__PANEL_PORT__/`;

if (window.Notification && Notification.permission === 'default') {
  Notification.requestPermission();
}

function beep() {
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const osc = ctx.createOscillator();
    osc.frequency.value = 880;
    osc.connect(ctx.destination);
    osc.start();
    osc.stop(ctx.currentTime + 0.15);
  } catch (e) {}
}

function notifyNew(sms) {
  beep();
  if (window.Notification && Notification.permission === 'granted') {
    new Notification('Yangi SMS: ' + sms.sender, { body: sms.body });
  }
}

let allMessages = [];
let seenIds = new Set();
let firstLoad = true;

function render() {
  const q = document.getElementById('search').value.trim().toLowerCase();
  const data = !q ? allMessages : allMessages.filter(
    m => m.sender.toLowerCase().includes(q) || m.body.toLowerCase().includes(q)
  );
  const list = document.getElementById('list');
  const empty = document.getElementById('empty');
  if (data.length === 0) { list.innerHTML = ''; empty.style.display = 'block'; return; }
  empty.style.display = 'none';
  list.innerHTML = data.map(m => `
    <div class="msg">
      <div class="meta">
        <span>${m.sender}</span>
        <span>${m.sms_timestamp.slice(0, 11)}</span>
      </div>
      <div class="body">${m.body.replace(/</g, '&lt;')}</div>
      <button class="copy-btn" data-id="${m.sms_id}">Nusxa olish</button>
      <span class="tg ${m.telegram_sent ? 'sent' : 'notsent'}">${m.telegram_sent ? 'Telegram: yuborildi' : 'Telegram: yuborilmadi'}</span>
    </div>`).join('');
}

document.getElementById('list').addEventListener('click', async (e) => {
  const btn = e.target.closest('.copy-btn');
  if (!btn) return;
  const id = Number(btn.dataset.id);
  const sms = allMessages.find(m => m.sms_id === id);
  if (!sms) return;
  try {
    await navigator.clipboard.writeText(sms.body);
    btn.textContent = 'Nusxalandi';
    btn.classList.add('copied');
    setTimeout(() => { btn.textContent = 'Nusxa olish'; btn.classList.remove('copied'); }, 1500);
  } catch (e) {}
});

document.getElementById('search').addEventListener('input', render);

async function load() {
  const res = await fetch('/api/messages');
  allMessages = await res.json();

  if (!firstLoad) {
    const fresh = allMessages.filter(m => !seenIds.has(m.sms_id));
    fresh.forEach(notifyNew);
  }
  allMessages.forEach(m => seenIds.add(m.sms_id));
  firstLoad = false;

  render();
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
        if request.form.get("code", "").strip() == _access_code():
            session.permanent = True
            session["authed"] = True
            return redirect("/")
        err = '<div class="err">Noto\'g\'ri kod</div>'
    return LOGIN_PAGE.replace("__ERR__", err)


@app.route("/")
def dashboard():
    if not _logged_in():
        return redirect("/login")
    return DASHBOARD_PAGE.replace("__PANEL_PORT__", str(PANEL_PORT))


SETTINGS_PAGE = """
<!doctype html>
<html lang="uz">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sozlamalar</title>
<style>
  body { font-family: -apple-system, system-ui, sans-serif; background:#0f1115; color:#e6e6e6;
         margin:0; padding:16px; }
  a.back { color:#9ca3af; font-size:13px; text-decoration:none; display:inline-block; margin-bottom:16px; }
  h1 { font-size:18px; margin:0 0 16px; }
  label { font-size:13px; color:#9ca3af; display:block; margin:14px 0 6px; }
  input { width:100%; box-sizing:border-box; padding:12px; font-size:16px; border-radius:10px;
          border:1px solid #333; background:#1a1d24; color:#fff; }
  button { width:100%; padding:14px; font-size:16px; border:none; border-radius:10px;
           background:#3b82f6; color:#fff; font-weight:600; margin-top:18px; }
  .ok { color:#6ee7b7; margin-top:12px; }
  .err { color:#f87171; margin-top:12px; }
</style>
</head>
<body>
  <a class="back" href="/">&larr; Orqaga</a>
  <h1>Kirish kodini o'zgartirish</h1>
  <form method="post">
    <label>Eski kod</label>
    <input name="old_code" autocomplete="off">
    <label>Yangi kod</label>
    <input name="new_code" autocomplete="off">
    __MSG__
    <button type="submit">Saqlash</button>
  </form>
</body>
</html>
"""


@app.route("/settings", methods=["GET", "POST"])
def settings():
    if not _logged_in():
        return redirect("/login")

    msg = ""
    if request.method == "POST":
        old_code = request.form.get("old_code", "").strip()
        new_code = request.form.get("new_code", "").strip()
        if old_code != _access_code():
            msg = '<div class="err">Eski kod noto\'g\'ri</div>'
        elif not new_code:
            msg = '<div class="err">Yangi kod bo\'sh bo\'lmasin</div>'
        else:
            storage.set_setting("access_code", new_code)
            msg = '<div class="ok">Saqlandi. Keyingi kirishda yangi koddan foydalaning.</div>'

    return SETTINGS_PAGE.replace("__MSG__", msg)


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
