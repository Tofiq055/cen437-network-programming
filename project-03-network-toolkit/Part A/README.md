# Project 03 A - Modular Network Toolkit
TOFIG VALIYEV - 2020555303
This is my modular network toolkit. It has 6 different tools in a single menu.
I used Python 3 and Tkinter for the menu.

## Requirements
You need to install these libraries:
```
pip install -r requirements.txt
```
(It uses `requests`, `beautifulsoup4`, and `wikipedia`)

## How to Run
Just run the main file:
```
python main_toolkit.py
```
A window will open. You can click on the buttons to open each tool in a new window.
**Important:** The broadcast listener starts automatically when you open the program. If someone sends a message, you will see a popup!

## Modules
1.  **Port Scanner**: Finds open ports and tells you what service runs on them (Example: Port 80 -> HTTP).
2.  **Device Scanner**: Can scan your local network to find other devices.
3.  **File Transfer**:
    *   **Server**: Share files from the `shared_files` folder.
    *   **Client**: Download files to `downloads` folder.
4.  **Web Crawler**: Enter a URL and an extension (like `.jpg`) to find links.
5.  **Wikipedia Fetcher**: Enter a topic and get a summary.
6.  **Broadcast**: Send a message to everyone running this program.

## Notes
*   I used the `week04`, `week05`, and `week06` examples from class.
*   The "Broadcast" feature keeps listening in the background.

Enjoy!
