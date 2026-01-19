var socket = io();
var mySymbol = null;
var currentRoom = null;
var myUsername = "Ben";

// Sayfa yuklendiginde URL'deki oda kodunu kontrol et
window.onload = function () {
    const urlParams = new URLSearchParams(window.location.search);
    const roomParam = urlParams.get('room');
    if (roomParam) {
        document.getElementById('room-code').value = roomParam;
    }
}

function createGame() {
    var username = document.getElementById('username').value || "Oyuncu";
    myUsername = username;
    socket.emit('create_game', { username: username });
}

function joinGame() {
    var username = document.getElementById('username').value || "Misafir";
    var room = document.getElementById('room-code').value;

    if (!room) {
        alert("Lutfen bir oda kodu girin veya yeni oyun olusturun!");
        return;
    }
    myUsername = username;
    enterRoom(username, room);
}

function enterRoom(username, room) {
    currentRoom = room;
    document.getElementById('login-screen').style.display = 'none';
    document.getElementById('game-screen').style.display = 'block';

    // Sohbeti de goster
    document.getElementById('chat-sidebar').style.display = 'flex';

    socket.emit('join_game', { username: username, room: room });
    addLog("Odaya baglaniliyor...");

    // URL Guncelle
    if (!window.location.search.includes('room=')) {
        var newUrl = window.location.protocol + "//" + window.location.host + window.location.pathname + '?room=' + room;
        window.history.pushState({ path: newUrl }, '', newUrl);
    }
}

socket.on('message', function (data) {
    addLog(data.msg);
});

socket.on('game_created', function (data) {
    currentRoom = data.room;
    var newUrl = window.location.protocol + "//" + window.location.host + window.location.pathname + '?room=' + data.room;
    window.history.pushState({ path: newUrl }, '', newUrl);

    document.getElementById('room-code').value = data.room;
    document.getElementById('invite-link').value = newUrl;
    document.getElementById('invite-area').style.display = 'block';

    var username = document.getElementById('username').value || "Oyuncu";
    document.getElementById('login-screen').style.display = 'none';
    document.getElementById('game-screen').style.display = 'block';
    document.getElementById('chat-sidebar').style.display = 'flex';

    socket.emit('join_game', { username: username, room: currentRoom });
    addLog("Oyun olusturuldu. Baglaniliyor...");
});

socket.on('player_assign', function (data) {
    if (data.room === currentRoom) {
        mySymbol = data.symbol;
        document.getElementById('status').innerText = "Senin Sembolun: " + mySymbol;
        addLog("Sembol atandi: " + mySymbol);
    }
});

socket.on('game_start', function (data) {
    document.getElementById('players-info').innerText = data.enc;
    addLog("Oyun Basladi!");
    updateScore(data.score);
});

socket.on('update_board', function (data) {
    var board = data.board;
    var nextTurn = data.next_turn;

    for (var i = 0; i < 9; i++) {
        var cell = document.getElementById('cell-' + i);
        cell.innerText = board[i] ? board[i] : "";
        cell.classList.remove('x', 'o');
        if (board[i]) cell.classList.add(board[i].toLowerCase());
    }

    if (nextTurn) {
        if (nextTurn === mySymbol) {
            document.getElementById('status').innerText = "SIRA SENDE (" + mySymbol + ")";
            document.getElementById('status').style.color = "#2ecc71";
        } else {
            document.getElementById('status').innerText = "Rakip Bekleniyor (" + nextTurn + ")";
            document.getElementById('status').style.color = "#f1c40f";
        }
    }
});

socket.on('game_over', function (data) {
    var winner = data.winner;
    document.getElementById('status').innerText = winner === "DRAW" ? "BERABERE!" : (winner === mySymbol ? "KAZANDIN!" : "KAYBETTIN!");
    document.getElementById('status').style.color = winner === "DRAW" ? "orange" : (winner === mySymbol ? "#2ecc71" : "#e74c3c");
    document.getElementById('restart-btn').style.display = 'inline-block';

    if (data.score) {
        updateScore(data.score);
    }
});

function updateScore(scoreObj) {
    if (!scoreObj) return;
    document.getElementById('score-x').innerText = scoreObj.X;
    document.getElementById('score-o').innerText = scoreObj.O;
}

socket.on('game_reset', function () {
    document.getElementById('restart-btn').style.display = 'none';
    addLog("Oyun sifirlandi.");
});

// --- CHAT FONKSIYONLARI ---

socket.on('chat_message', function (data) {
    var chatBox = document.getElementById('chat-messages');
    var isMe = (data.sender === myUsername);
    var color = isMe ? "#2ecc71" : "#3498db";
    var align = isMe ? "right" : "left";

    var html = `<div style="text-align: ${align}; margin: 5px;">
        <span style="font-weight:bold; color: ${color}; font-size: 0.8em;">${data.sender}:</span>
        <span style="background: #34495e; padding: 3px 8px; border-radius: 5px;">${data.msg}</span>
    </div>`;

    chatBox.innerHTML += html;
    chatBox.scrollTop = chatBox.scrollHeight;
});

function sendMessage() {
    var input = document.getElementById('chat-input');
    var msg = input.value;
    if (!msg) return;

    socket.emit('chat_message', { room: currentRoom, sender: myUsername, msg: msg });
    input.value = "";
    input.focus();
}

function sendEmoji(emoji) {
    socket.emit('chat_message', { room: currentRoom, sender: myUsername, msg: emoji });
}

function checkEnter(event) {
    if (event.key === "Enter") {
        sendMessage();
    }
}

// ---------------------------

function makeMove(index) {
    if (!mySymbol) return;
    socket.emit('move', { room: currentRoom, index: index, symbol: mySymbol });
}

function requestRestart() {
    socket.emit('restart_request', { room: currentRoom });
}

function copyLink() {
    var copyText = document.getElementById("invite-link");
    copyText.select();
    document.execCommand("copy");
    alert("Link kopyalandi: " + copyText.value);
}

function addLog(msg) {
    var logs = document.getElementById('logs');
    logs.innerHTML += "<div>" + msg + "</div>";
    logs.scrollTop = logs.scrollHeight;
}
