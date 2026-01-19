# Project 02 - Chat System
TOFIG VALIYEV 2020555303

Hi, this is my project for the multi-user chat system. I used the examples from week 3 and week 5 to build this.

## Files in this folder
*   `chat_server.py`: This is the main server. It handles everything like messages, logging and the web page.
*   `chat_client.py`: This is the client program for users to chat.
*   `chat_relay.py`: This is the relay (proxy) that adds '*' to the name.
*   `chat_log.txt`: The server saves messages here.

## Requirements
I used Python 3.
You also need `websockets` library for the web part to work.
To install it, please run:
```
pip install websockets
```

## How to Run the Code

### 1. Starting the Server
First, you need to start the server. It uses port 5000 for chat.
```
python chat_server.py
```
If you want to change ports, you can use arguments like this:
`python chat_server.py --port 6000 --http_port 8080`

### 2. Starting the Clients
Open a new terminal for each user.
Run this command (change "Alice" to your name):
```
python chat_client.py --name Alice
```
**Note:** You cannot use a name starting with `*` because that is for relay users only.

Commands you can use in chat:
*   `!list`: Shows who is online.
*   `!private <name> <message>`: Sends a private message to someone.
*   `!exit`: Quits the chat.

### 3. Using the Relay (Optional)
If you want to test the relay, run this in another terminal:
```
python chat_relay.py
```
It listens on port 5001 and sends to 5000.
Then connect a client to the relay port:
```
python chat_client.py --name MyName --port 5001
```
Your name will show up as `*MyName` in the chat.

### 4. Web Page
The server also has a web page to see logs.
Open `http://localhost:8000` in your browser.
It updates automatically when messages come.

## Features
*   **Unique Names**: If you pick a taken name, the server gives you a random suffix.
*   **Private Messages**: You can send secret messages.
*   **Rate Limit**: If you spam, the server warns you.
*   **Logging**: Everything is saved to a file.
*   **Relay**: Works as a proxy and adds '*' to names.

I tested everything and it works.
