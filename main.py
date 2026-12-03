import os, time, sqlite3, threading, requests, hmac, hashlib, json
from urllib.parse import parse_qsl
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, abort

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET", "change-this-secret-before-production")
DB = os.environ.get("DATABASE_PATH", "game.db")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
GAME_URL = os.environ.get("GAME_URL", "").rstrip("/")
ADMIN_SECRET = os.environ.get("ADMIN_SECRET", "")

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users(
            tg_id TEXT PRIMARY KEY, username TEXT DEFAULT '', first_name TEXT DEFAULT '',
            coins INTEGER DEFAULT 0, daily_at INTEGER DEFAULT 0, created_at INTEGER DEFAULT 0
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS scores(
            id INTEGER PRIMARY KEY AUTOINCREMENT, tg_id TEXT, game TEXT, score INTEGER, created_at INTEGER
        )""")

def validate_telegram_data(init_data):
    if not BOT_TOKEN or not init_data:
        return None
    try:
        pairs = dict(parse_qsl(init_data, keep_blank_values=True))
        received_hash = pairs.pop("hash", "")
        auth_date = int(pairs.get("auth_date", "0"))
        if not received_hash or abs(time.time() - auth_date) > 86400:
            return None
        data_check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
        secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
        expected = hmac.new(secret, data_check.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, received_hash):
            return None
        user = json.loads(pairs.get("user", "{}"))
        return user if user.get("id") else None
    except Exception:
        return None

def current_user():
    tg_id = session.get("tg_id")
    if not tg_id:
        return None
    with db() as con:
        return con.execute("SELECT * FROM users WHERE tg_id=?", (tg_id,)).fetchone()

@app.get("/")
def home():
    return render_template("index.html", game_url=GAME_URL)

@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    user = validate_telegram_data(data.get("initData", ""))
    # Browser preview mode is intentionally read-only/demo; real accounts require Telegram validation.
    if not user:
        return jsonify(ok=False, error="Открой игру через кнопку в Telegram-боте."), 401
    tg_id = str(user["id"])
    with db() as con:
        con.execute("""INSERT INTO users(tg_id, username, first_name, created_at)
            VALUES(?,?,?,?) ON CONFLICT(tg_id) DO UPDATE SET username=excluded.username, first_name=excluded.first_name""",
            (tg_id, user.get("username",""), user.get("first_name","Игрок"), int(time.time())))
    session["tg_id"] = tg_id
    return jsonify(ok=True, user={"name": user.get("first_name","Игрок")})

@app.get("/api/me")
def me():
    u = current_user()
    if not u: return jsonify(ok=False), 401
    return jsonify(ok=True, name=u["first_name"] or "Игрок", coins=u["coins"])

@app.post("/api/daily")
def daily():
    u = current_user()
    if not u: return jsonify(ok=False), 401
    now = int(time.time())
    if now - u["daily_at"] < 86400:
        return jsonify(ok=False, error="Бонус уже получен. Возвращайся завтра."), 400
    with db() as con:
        con.execute("UPDATE users SET coins=coins+100, daily_at=? WHERE tg_id=?", (now, u["tg_id"]))
    return jsonify(ok=True, coins=u["coins"] + 100, message="+100 монет!")

@app.post("/api/score")
def score():
    u = current_user()
    if not u: return jsonify(ok=False), 401
    data = request.get_json(silent=True) or {}
    game = str(data.get("game",""))[:30]
    points = max(0, min(int(data.get("score",0)), 100))
    if game != "quiz": return jsonify(ok=False), 400
    reward = points
    with db() as con:
        con.execute("INSERT INTO scores(tg_id,game,score,created_at) VALUES(?,?,?,?)",
                    (u["tg_id"], game, points, int(time.time())))
        con.execute("UPDATE users SET coins=coins+? WHERE tg_id=?", (reward, u["tg_id"]))
    return jsonify(ok=True, reward=reward)

@app.get("/api/leaderboard")
def leaderboard():
    with db() as con:
        rows = con.execute("SELECT first_name, coins FROM users ORDER BY coins DESC LIMIT 10").fetchall()
    return jsonify([{"name":r["first_name"] or "Игрок", "coins":r["coins"]} for r in rows])

@app.get("/admin")
def admin():
    if not ADMIN_SECRET or request.args.get("key") != ADMIN_SECRET: abort(403)
    with db() as con:
        users = con.execute("SELECT tg_id,username,first_name,coins,created_at FROM users ORDER BY coins DESC LIMIT 100").fetchall()
    return render_template("admin.html", users=users)

@app.get("/health")
def health():
    return jsonify(status="ok", bot_token_configured=bool(BOT_TOKEN), game_url_configured=bool(GAME_URL))

def telegram_send(chat_id, text, markup=None):
    payload = {"chat_id": chat_id, "text": text}
    if markup: payload["reply_markup"] = markup
    requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", json=payload, timeout=15)

def bot_loop():
    if not BOT_TOKEN: return
    offset = None
    try: requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/deleteWebhook", timeout=10)
    except Exception: pass
    while True:
        try:
            r = requests.get(f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates",
                             params={"timeout":25, "offset":offset}, timeout=35)
            for upd in r.json().get("result", []):
                offset = upd["update_id"] + 1
                msg = upd.get("message", {})
                chat = msg.get("chat", {}).get("id")
                txt = msg.get("text", "")
                if not chat: continue
                if txt.startswith("/start"):
                    if GAME_URL:
                        markup = {"inline_keyboard":[[{"text":"🎮 Открыть игру","web_app":{"url":GAME_URL}}]]}
                        telegram_send(chat, "Добро пожаловать в Game Club! Нажми кнопку ниже, чтобы открыть игру.", markup)
                    else:
                        telegram_send(chat, "Добавь адрес сайта в Render → Environment как GAME_URL.")
                elif txt.startswith("/help"):
                    telegram_send(chat, "Открой игру кнопкой из /start. Монеты внутри игры виртуальные.")
        except Exception as e:
            print("Telegram polling error:", e, flush=True)
            time.sleep(5)

if __name__ == "__main__":
    init_db()
    if BOT_TOKEN:
        threading.Thread(target=bot_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
