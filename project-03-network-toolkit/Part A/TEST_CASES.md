# Test Cases for Project 03 A

Follow these steps to verify that everything works correctly.

## 1. Setup
*   Install requirements: `pip install -r requirements.txt`
*   Run the main program: `python main_toolkit.py`

## 2. Testing Broadcast (Module F)
*   **Step 1:** Open `main_toolkit.py`.
*   **Step 2:** In the "Broadcast Mesaj Gonder" box at the bottom, type "Hello World".
*   **Step 3:** Click "Gonder".
*   **Result:** You should see a Popup Window saying "Yeni Broadcast Mesaji: Hello World".
*   (If you run another instance, it should appear there too).

## 3. Testing Port Scanner (Module A)
*   **Step 1:** Click "A. Port Tarayici". A new window opens.
*   **Step 2:** Enter Target IP: `google.com` (or `127.0.0.1`).
*   **Step 3:** Enter Start Port: `79`, End Port: `81`.
*   **Result:** It should say "Port 80 Acik - Servis: http".

## 4. Testing Device Scanner (Module B)
*   **Step 1:** Click "B. Cihaz Tarayici".
*   **Step 2:** Press Enter to accept default subnet.
*   **Result:** It will list active IPs (e.g., your router).

## 5. Testing File Transfer (Module C)
*   **Step 1:** Create a file in `shared_files` folder (e.g., `test.txt`).
*   **Step 2:** Click "C. Dosya Transferi".
*   **Step 3:** Type `server` and press Enter. (Server starts).
*   **Step 4:** Open another instance of Module C.
*   **Step 5:** Type `client` and Enter. Enter IP: `127.0.0.1` only if it works in your pc.
*   **Result:** You should see `1. test.txt`. Select it to download.

## 6. Testing Web Crawler (Module D)
*   **Step 1:** Click "D. Web Crawler".
*   **Step 2:** Enter URL: `https://www.google.com`.
*   **Step 3:** Enter Extension: `.png` (or `*`).
*   **Result:** It lists found image links.

## 7. Testing Wikipedia (Module E)
*   **Step 1:** Click "E. Wikipedia Ozet".
*   **Step 2:** Enter Topic: `Python (programming language)`.
*   **Result:** Displays a short summary of Python.

## 8. Closing
*   Close the main window.
*   Confirm "Cikis". The program and background listener should stop.
