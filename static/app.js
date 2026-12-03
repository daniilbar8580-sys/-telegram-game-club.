const tg = window.Telegram?.WebApp;

if (tg) {
tg.ready();
tg.expand();
}

let coins = 0;
let playerName = “Игрок”;
let questionIndex = 0;
let correctAnswers = 0;
let tapCount = 0;

const questions = [
{
question: “Столица Франции?”,
answers: [“Берлин”, “Париж”, “Рим”],
correct: 1
},
{
question: “Сколько будет 5 × 5?”,
answers: [“20”, “25”, “30”],
correct: 1
},
{
question: “Какая планета ближе всего к Солнцу?”,
answers: [“Земля”, “Марс”, “Меркурий”],
correct: 2
},
{
question: “Сколько дней в неделе?”,
answers: [“5”, “7”, “10”],
correct: 1
},
{
question: “Какой океан самый большой?”,
answers: [“Тихий”, “Атлантический”, “Индийский”],
correct: 0
}
];

async function api(url, method = “GET”, body = null) {
const options = {
method,
headers: { “Content-Type”: “application/json” },
credentials: “same-origin”
};

if (body) options.body = JSON.stringify(body);
const response = await fetch(url, options);
const data = await response.json();
if (!response.ok) {
    throw new Error(data.error || "Ошибка сервера");
}
return data;

}

function updateBalance() {
const element = document.getElementById(“coins”);
if (element) element.textContent = coins;

const name = document.getElementById("playerName");
if (name) name.textContent = playerName;

}

function showStatus(message) {
const status = document.getElementById(“status”);
if (status) status.textContent = message;
}

async function login() {
try {
if (!tg?.initData) {
showStatus(“Открой игру через кнопку Telegram-бота.”);
return;
}

    const result = await api("/api/login", "POST", {
        initData: tg.initData
    });
    if (!result.ok) throw new Error("Не удалось войти");
    playerName = result.user.name || "Игрок";
    const profile = await api("/api/me");
    coins = profile.coins;
    playerName = profile.name || playerName;
    updateBalance();
    showStatus("✅ Подключение успешно!");
    loadLeaderboard();
} catch (error) {
    showStatus("Ошибка подключения: " + error.message);
}

}

// Переключение вкладок
document.querySelectorAll(”.tab”).forEach(button => {
button.addEventListener(“click”, () => {
document.querySelectorAll(”.tab”).forEach(tab =>
tab.classList.remove(“active”)
);

    button.classList.add("active");
    document.querySelectorAll(".panel").forEach(panel =>
        panel.classList.add("hidden")
    );
    const target = document.getElementById(button.dataset.tab);
    if (target) target.classList.remove("hidden");
});

});

// Викторина
document.getElementById(“quizBtn”).addEventListener(“click”, () => {
questionIndex = 0;
correctAnswers = 0;

document.getElementById("quiz").classList.remove("hidden");
document.getElementById("tap").classList.add("hidden");
showQuestion();

});

function showQuestion() {
const question = questions[questionIndex];

document.getElementById("question").textContent =
    question.question;
document.getElementById("quizResult").textContent =
    `Вопрос ${questionIndex + 1} из ${questions.length}`;
const answers = document.getElementById("answers");
answers.innerHTML = "";
question.answers.forEach((answer, index) => {
    const button = document.createElement("button");
    button.className = "primary";
    button.textContent = answer;
    button.addEventListener("click", () => checkAnswer(index));
    answers.appendChild(button);
});

}

async function checkAnswer(index) {
const question = questions[questionIndex];

if (index === question.correct) {
    correctAnswers++;
}
questionIndex++;
if (questionIndex < questions.length) {
    showQuestion();
    return;
}
const points = correctAnswers * 20;
document.getElementById("answers").innerHTML = "";
document.getElementById("question").textContent = "Викторина завершена!";
try {
    const result = await api("/api/score", "POST", {
        game: "quiz",
        score: points
    });
    coins += result.reward;
    updateBalance();
    document.getElementById("quizResult").textContent =
        `Правильных ответов: ${correctAnswers} из ${questions.length}. Получено ${result.reward} монет!`;
} catch (error) {
    document.getElementById("quizResult").textContent =
        `Правильных ответов: ${correctAnswers} из ${questions.length}. ${error.message}`;
}
const restart = document.createElement("button");
restart.className = "primary";
restart.textContent = "Играть ещё раз";
restart.addEventListener("click", () => {
    questionIndex = 0;
    correctAnswers = 0;
    showQuestion();
});
document.getElementById("answers").appendChild(restart);

}

// Кликер
document.getElementById(“tapBtn”).addEventListener(“click”, () => {
tapCount = 0;

document.getElementById("tap").classList.remove("hidden");
document.getElementById("quiz").classList.add("hidden");
document.getElementById("tapResult").textContent = "Осталось: 10";

});

document.getElementById(“tapAction”).addEventListener(“click”, () => {
if (tapCount >= 10) return;

tapCount++;
if (tapCount === 10) {
    document.getElementById("tapResult").textContent =
        "🎉 Отлично! Ты сделал 10 нажатий!";
    return;
}
document.getElementById("tapResult").textContent =
    `Осталось: ${10 - tapCount}`;

});

// Ежедневный бонус
document.getElementById(“dailyBtn”).addEventListener(“click”, async () => {
try {
const result = await api(”/api/daily”, “POST”);

    coins = result.coins;
    updateBalance();
    showStatus("🎁 " + result.message);
} catch (error) {
    showStatus(error.message);
}

});

// Таблица лидеров
async function loadLeaderboard() {
try {
const leaders = await api(”/api/leaderboard”);
const list = document.getElementById(“leaders”);

    list.innerHTML = "";
    leaders.forEach((leader, index) => {
        const item = document.createElement("li");
        item.textContent =
            `${index + 1}. ${leader.name} — ${leader.coins} монет`;
        list.appendChild(item);
    });
} catch (error) {
    console.error(error);
}

}

login();
