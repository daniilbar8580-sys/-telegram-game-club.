import os
from flask import Flask, jsonify
app = Flask(__name__)
@app.route('/')
def home():
    return '''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Game Club</title><style>body{font-family:Arial;background:#111827;color:white;text-align:center;padding:30px}button{padding:14px;border:0;border-radius:10px;background:#22c55e;margin:5px;font-size:17px}</style><h1>🎮 Telegram Game Club</h1><h2>Камень · Ножницы · Бумага</h2><p id="r">Выбери ход!</p><button onclick="p('Камень')">Камень</button><button onclick="p('Ножницы')">Ножницы</button><button onclick="p('Бумага')">Бумага</button><script>function p(x){let a=['Камень','Ножницы','Бумага'][Math.floor(Math.random()*3)];let w=(x==='Камень'&&a==='Ножницы')||(x==='Ножницы'&&a==='Бумага')||(x==='Бумага'&&a==='Камень');document.getElementById('r').textContent='Бот выбрал '+a+'. '+(x===a?'Ничья!':w?'Ты победил!':'Ты проиграл!')}</script></html>'''
@app.route('/health')
def health(): return jsonify(status='ok')
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 10000)))
