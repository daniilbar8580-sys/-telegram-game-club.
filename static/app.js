const tg = window.Telegram?.WebApp;
if (tg) {
    tg.ready();
    tg.expand();
}

let user = null;

async function login() {
    try {
        const response = await fetch('/api/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                initData: tg?.initData || ''
            })
        });

        const data = await response.json();

        if (data.ok) {
            user = data.user;
            updateProfile();
        }
    } catch (error) {
        console.error('Ошибка входа:', error);
    }
}

function updateProfile() {
    const name = document.getElementById('username');
    const balance = document.getElementById('balance');

    if (name) name.textContent = user.username || 'Игрок';
    if (balance) balance.textContent = user.balance ?? 0;
}

async function dailyBonus() {
    const response = await fetch('/api/daily', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ initData: tg?.initData || '' })
    });

    const data = await response.json();
    alert(data.message || 'Бонус обработан');
    if (data.user) {
        user = data.user;
        updateProfile();
    }
}

login();
