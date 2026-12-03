import os
import threading
import time
import requests
from flask import Flask, jsonify

app = Flask(__name__)
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
GAME_URL = os.getenv("GAME_URL", "").strip()
API = f"https://api.telegram.org/bot{BOT_TOKEN}" if BOT_TOKEN else None

@app.route("/")
def home():
    return """<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Game Club</title><style>body{font-family:Arial;background:#111827;color:white;text-align:center;padding:30px}
button{padding:14px;border:0;border-radius:10px;background:#22c55e;margin:5px;font-size:17px}</style></head>
<body><h1>🎮 Telegram Game Club</h1><h2>Камень · Ножницы · Бумага</h2><p id="r">Выбери ход!</p>
<button onclick="p('Камень')">Камень</button><button onclick="p('Ножницы')">Ножницы</button><button onclick="p('Бумага')">Бумага</button>
<script>function p(x){let a=['Камень','Ножницы','Бумага'][Math.floor(Math.random()*3)];
let w=(x==='Камень'&&a==='Ножницы')||(x==='Ножницы'&&a==='Бумага')||(x==='Бумага'&&a==='Камень');
document.getElementById('r').textContent='Бот выбрал '+a+'. '+(x===a?'Ничья!':w?'Ты победил!':'Ты проиграл!');}</script></body></html>"""

@app.route("/health")
def health():
    return jsonify(status="ok", telegram_bot_configured=bool(BOT_TOKEN))

def send_message(chat_id, text, reply_markup=None):
    if not API:
        print("BOT_TOKEN is missing in Render Environment.")
        return
    payload = {"chat_id": chat_id, "text": text}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        r = requests.post(f"{API}/sendMessage", json=payload, timeout=20)
        print("sendMessage:", r.status_code, r.text[:300])
    except Exception as e:
        print("Telegram sendMessage error:", repr(e))

def handle_update(update):
    message = update.get("message") or update.get("edited_message")
    if not message or not message.get("chat"):
        return
    chat_id = message["chat"]["id"]
    text = (message.get("text") or "").strip()
    if text.startswith("/start"):
        keyboard = {"keyboard": [[{"text": "🎮 Играть"}], [{"text": "ℹ️ Правила"}]], "resize_keyboard": True}
        send_message(chat_id, "Добро пожаловать в Telegram Game Club! 🎮\nНажми «Играть», чтобы открыть игру, или выбери игру на сайте.", keyboard)
    elif text == "🎮 Играть":
        if GAME_URL:
            inline = {"inline_keyboard": [[{"text": "Открыть игру 🌐", "url": GAME_URL}]]}
            send_message(chat_id, "Запускаем игру! Нажми кнопку ниже:", inline)
        else:
            send_message(chat_id, "Игра доступна на сайте. Добавь адрес сайта в Render → Environment как GAME_URL.")
    elif text == "ℹ️ Правила":
        send_message(chat_id, "Выбери Камень, Ножницы или Бумагу на сайте. Камень побеждает Ножницы, Ножницы побеждают Бумагу, Бумага побеждает Камень.")
    else:
        send_message(chat_id, "Напиши /start и выбери «🎮 Играть».")

def telegram_polling():
    if not BOT_TOKEN:
        print("BOT_TOKEN is missing. Telegram polling will not start.")
        return
    print("Telegram polling thread started.")
    offset = None
    try:
        requests.post(f"{API}/deleteWebhook", json={"drop_pending_updates": False}, timeout=20)
    except Exception as e:
        print("deleteWebhook error:", repr(e))
    while True:
        try:
            params = {"timeout": 25}
            if offset is not None:
                params["offset"] = offset
            response = requests.get(f"{API}/getUpdates", params=params, timeout=35)
            data = response.json()
            if not data.get("ok"):
                print("getUpdates returned:", data)
                time.sleep(5)
                continue
            for update in data.get("result", []):
                offset = update["update_id"] + 1
                handle_update(update)
        except Exception as e:
            print("Telegram polling error:", repr(e))
            time.sleep(5)

if BOT_TOKEN:
    threading.Thread(target=telegram_polling, daemon=True).start()
else:
    print("WARNING: BOT_TOKEN environment variable is not set.")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
