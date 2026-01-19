# Project 02 - Test Cases & Verification Guide

This guide outlines how to test the Chat System to ensure it meets all requirements specified in the project PDF.

## 1. Server Startup & Configuration
**Objective:** Verify server listens on specified ports.
1.  **Action:** Run `python chat_server.py --port 5000 --http_port 8000 --ws_port 8765`
2.  **Expected Output:** Console should show "Chat Server listening on port 5000...", "HTTP server started on port 8000", "WebSocket server started on port 8765".
3.  **Verification:** Open a browser to `http://localhost:8000`. It should load the log viewer page.

## 2. Client Connection & Nicknames
**Objective:** Verify nickname assignment and uniqueness.
1.  **Action:** Open Terminal A and run `python chat_client.py --name Alice`
    *   **Expected:** "Welcome! You are connected as Alice".
2.  **Action:** Open Terminal B and run `python chat_client.py --name Alice`
    *   **Expected:** Server should detect the name is taken and assign a suffix (e.g., "Welcome! You are connected as Alice123").
3.  **Action:** In Terminal A, type `!list`.
    *   **Expected:** Should list "Alice" and "Alice123".

## 3. Public Messaging
**Objective:** Verify broadcasting and timestamps.
1.  **Action:** In Terminal A (Alice), type `Hello Everyone`.
2.  **Expected (Terminal B - Alice123):** Should receive `[HH:MM:SS] Alice: Hello Everyone`.
3.  **Expected (Terminal A):** Should see the message reflected back or confirmed (depending on implementation, usually broadcasted back).
4.  **Log Check:** Check `chat_log.txt` or the Web Interface. The message should appear there with a timestamp.

## 4. Private Messaging
**Objective:** Verify privacy and delivery.
1.  **Action:** In Terminal A (Alice), type `!private Alice123 Secret Message`.
2.  **Expected (Terminal B - Alice123):** Should receive `[Private from Alice at HH:MM:SS]: Secret Message`.
3.  **Expected (Terminal A):** Should receive `[Private to Alice123 at HH:MM:SS]: Secret Message`.
4.  **Verification:** Open a third client (Terminal C - Bob). Bob should **NOT** see this message.
5.  **Log Check:** The server logs should record the private message (sender, recipient, timestamp).

## 5. Client Management (Join/Leave)
**Objective:** Verify list updates.
1.  **Action:** In Terminal C (Bob), type `!exit` or press Ctrl+C.
2.  **Expected (Terminal A & B):** Should receive `Server: Bob has left the chat.`
3.  **Action:** In Terminal A, type `!list`.
    *   **Expected:** Bob should no longer be in the list.

## 6. Rate Limiting (Spam Protection)
**Objective:** Verify spam prevention.
1.  **Action:** In Terminal A, quickly copy-paste or type 6-10 messages in under 2 seconds.
2.  **Expected:** After the limit (e.g., 5 messages/2s), the server should send a warning: `Server: You are sending messages too fast. Slow down!` and ignore the excess messages.

## 7. Web Interface & Logging
**Objective:** Verify real-time web monitoring.
1.  **Action:** Keep the chat running.
2.  **Action:** Open `http://localhost:8000` in a web browser.
3.  **Action:** Send a message from any client.
4.  **Expected:** The message should appear instantly on the web page without refreshing (via WebSockets).
5.  **Action:** Check `chat_log.txt` in the project folder. It should contain all the chat history.

## 8. Relay Functionality (Optional)
**Objective:** Verify relay connects and modifies nickname.
1.  **Action:** Start the relay: `python chat_relay.py --port 5001`
2.  **Action:** Start a client connecting to the relay: `python chat_client.py --name RelayUser --port 5001`
3.  **Expected (Client):** Should connect successfully.
4.  **Expected (Server Console):** Should show a connection from the Relay.
5.  **Action:** In the Client, type `!list` or send a message.
6.  **Expected:** The nickname should appear as `*RelayUser` (with the asterisk) in the user list and messages.

## 9. Performance Monitoring
**Objective:** Verify server stats.
1.  **Action:** Watch the Server Console.
2.  **Expected:** Every 10 seconds (as configured), it should print `[STATUS] Connected Clients: X | Total Messages Processed: Y`.
