from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit, join_room, leave_room
import random
import string
import secrets

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app, cors_allowed_origins='*')

GOD_PASSWORD = 'hesoyam'

# Oyun Durumlari
rooms = {} # {room_id: {'p1', 'p2', 'board', 'turn', 'state', 'score': ..., 'gods': set()}}

def check_winner(board):
    wins = [(0,1,2), (3,4,5), (6,7,8), (0,3,6), (1,4,7), (2,5,8), (0,4,8), (2,4,6)]
    for a, b, c in wins:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    if None not in board:
        return "DRAW"
    return None

@app.route('/')
def index():
    return render_template('index.html')

def generate_room_id():
    return ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(6))

@socketio.on('create_game')
def on_create(data):
    username = data.get('username')
    room = generate_room_id()
    emit('game_created', {'room': room, 'url': f'?room={room}'})

@socketio.on('join_game')
def on_join(data):
    username = data.get('username')
    room = data.get('room')
    
    join_room(room)
    
    if room not in rooms:
        rooms[room] = {
            'p1': None, 
            'p2': None, 
            'board': [None]*9, 
            'turn': 'X', 
            'state': 'WAITING',
            'p1_name': None,
            'p2_name': None,
            'score': {'X': 0, 'O': 0},
            'gods': set()
        }
    
    game = rooms[room]
    
    if game['p1'] is None:
        game['p1'] = request.sid
        game['p1_name'] = username
        emit('message', {'msg': f'{username} odaya katildi (Bekleniyor...).'}, room=room)
        emit('player_assign', {'symbol': 'X', 'room': room})
        
    elif game['p2'] is None:
        game['p2'] = request.sid
        game['p2_name'] = username
        game['state'] = 'PLAYING'
        emit('message', {'msg': f'{username} odaya katildi. Oyun Basliyor!'}, room=room)
        emit('player_assign', {'symbol': 'O', 'room': room})
        
        # Oyunu Baslat
        emit('game_start', {
            'p1': game['p1_name'], 
            'p2': game['p2_name'],
            'enc': 'X vs O',
            'score': game['score']
        }, room=room)
        emit('update_board', {'board': game['board'], 'next_turn': game['turn']}, room=room)
        
    else:
        emit('message', {'msg': 'Oda dolu! Izleyici olarak katildiniz.'}, room=request.sid)
        emit('spectator_mode', {}, room=request.sid)

@socketio.on('move')
def on_move(data):
    room = data['room']
    index = data['index']
    symbol = data['symbol']
    
    if room not in rooms:
        return
        
    game = rooms[room]
    
    if game['state'] != 'PLAYING':
        return
        
    is_god = request.sid in game['gods']
    
    if not is_god:
        if game['turn'] != symbol:
            return # Sira degil
        
        # Sıra kontrolü (socket session id ile)
        if symbol == 'X' and request.sid != game['p1']: return
        if symbol == 'O' and request.sid != game['p2']: return

        if game['board'][index] is not None:
            return # Dolu
            
    # God Mode aktifse veya normal sartlar saglandiysa
    game['board'][index] = symbol
        
    winner = check_winner(game['board'])
    if winner:
        game['state'] = 'GAME_OVER'
        if winner != "DRAW":
            game['score'][winner] += 1
        
        emit('update_board', {'board': game['board'], 'next_turn': None}, room=room)
        emit('game_over', {'winner': winner, 'score': game['score']}, room=room)
    else:
        game['turn'] = 'O' if game['turn'] == 'X' else 'X'
        emit('update_board', {'board': game['board'], 'next_turn': game['turn']}, room=room)

@socketio.on('chat_message')
def on_chat(data):
    room = data.get('room')
    if room in rooms:
        msg = data.get('msg', '')
        if msg == '/godmode off':
            if request.sid in rooms[room]['gods']:
                rooms[room]['gods'].remove(request.sid)
                emit('message', {'msg': 'GOD MODE DEACTIVATED! (Hileler Kapatildi)'}, room=request.sid)
                return

        if msg.startswith('/godmode '):
            password = msg.split(' ')[1]
            if password == GOD_PASSWORD:
                rooms[room]['gods'].add(request.sid)
                emit('message', {'msg': 'GOD MODE ACTIVATED! (Hileler Acildi: Sira bekleme yok, ustune yazma var)'}, room=request.sid)
                return # Gizli kalsin, herkese gonderme
        
        emit('chat_message', data, room=room)

@socketio.on('restart_request')
def on_restart(data):
    room = data['room']
    if room in rooms:
        game = rooms[room]
        # Basitlik icin herhangi biri restart diyince sifirla
        game['board'] = [None]*9
        game['turn'] = 'X'
        game['state'] = 'PLAYING'
        emit('message', {'msg': 'Oyun yeniden baslatildi!'}, room=room)
        emit('update_board', {'board': game['board'], 'next_turn': game['turn']}, room=room)
        emit('game_reset', {}, room=room)

@socketio.on('disconnect')
def on_disconnect():
    # Basitlik icin biri cikarsa digeri de duser mantigi veya oda duser
    pass

if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
