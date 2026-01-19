# Test Cases for Project 03 Part B

## 1. Connection Test
*   **Step 1:** Run `python game_server.py`. (Server waits).
*   **Step 2:** Run `python game_client.py --name Test1`.
*   **Result:** Client window opens, status says "Oda Bekleniyor...".

## 2. Matchmaking Test
*   **Step 1:** Run `python game_client.py --name Test2`.
*   **Result:** Both clients should update status to "Oyun Basladi!". One is X, one is O.

## 3. Game Logic (X Wins)
*   **Step 1:** X plays top-left.
*   **Step 2:** O plays top-center.
*   **Step 3:** X plays middle-left.
*   **Step 4:** O plays middle-center.
*   **Step 5:** X plays bottom-left.
*   **Result:** X gets 3 vertical. Both clients show "KAZANDIN" or "KAYBETTIN" popup.

## 4. Illegal Move Test
*   **Step 1:** While it is X's turn, O tries to click.
*   **Result:** Client shows "Sira sizde degil" warning (Client-side check).
*   **Step 2:** X tries to click a filled cell.
*   **Result:** Nothing happens locally (checked), or Server returns Illegal Move if bypassed.

## 5. Disconnection Test (Robustness)
*   **Step 1:** During a game, close Player 1's window.
*   **Result:** Player 2 should get a warning: "Rakip oyundan ayrildi. Kazandin!".
