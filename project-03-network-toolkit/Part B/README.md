# Project 03 Part B - Multiplayer Tic-Tac-Toe
TOFIG VALIYEV 2020555303 
This is my Multiplayer Tic-Tac-Toe game. It uses a custom protocol I designed.
I used Python 3 and Tkinter.

## Requirements
No external libraries needed, just Python standard library (socket, threading, json, tkinter).

## How to Run

### 1. Start the Server
Open a terminal and run:
```bash
python game_server.py
```
*   The server will start and **print your Local IP address** (e.g., `192.168.1.35`).
*   Share this IP with your friend so they can connect.

### 2. Start the Clients (Players)
You can run the client in two ways:

**Option A: Simple Run (Pop-up Window)**
```bash
python game_client.py
```
*   A window will pop up asking for **Server IP**, **Port**, and **Name**.
*   Enter the IP you saw on the server terminal (leave Port as 12345 usually).

**Option B: Command Line Arguments (Faster)**
You can skip the typing by giving arguments:
```bash
python game_client.py --name Ali --host 192.168.1.35
```
*   The pop-up will appear filled with these values, just click "Baglan".

---

## Custom Protocol Specification (v1.1)
I designed a text-based protocol using JSON.

*   **Transport**: TCP (Reliable).
*   **Framing**: Each message ends with a newline character (`\n`).
*   **Version**: All messages have `"ver": 1.0`.

### Message Types

1.  **Handshake**
    *   **Client -> Server**: `{"type": "HELLO", "name": "Ali", "ver": 1.0}`
    *   **Server -> Client**: `{"type": "WELCOME", "msg": "Hosgeldin...", "id": 123}`

2.  **Game Flow**
    *   **JOIN**: Client asks to join a room.
    *   **START**: Server tells both players game started. `{"type": "START", "symbol": "X", "opponent": "Ayse"}`.
    *   **MOVE**: Client wraps a move. `{"type": "MOVE", "row": 1, "col": 1}`.

3.  **State Update**
    *   **UPDATE**: Server sends full board. `{"type": "UPDATE", "board": ["X", null, ...], "next_turn": "O"}`.
    *   **Info**: This update tells clients whose turn it is.

4.  **End Game & Rematch (New!)**
    *   **RESULT**: `{"type": "RESULT", "winner": "X"}` (or "DRAW").
    *   **REMATCH**: Client asks to play again. `{"type": "REMATCH"}`.
    *   **REMATCH_REQUEST**: Server asks the other player. `{"type": "REMATCH_REQUEST"}`.
    *   If both agree, Server sends **START** again with swapped symbols.
    *   **OPPONENT_LEFT**: If someone disconnects. `{"type": "OPPONENT_LEFT", "msg": "Rakip kacti"}`.

### Error Handling
*   If a client sends an illegal move (like playing on a full cell), Server sends `{"type": "ERROR", "msg": "Hucre dolu"}`.
*   Client shows this error in a popup.

## Notes
*   I handled "Sticky Packet" issues using a buffer loop.
*   If you can't connect, make sure you are entering the correct IP displayed on the Server terminal!
