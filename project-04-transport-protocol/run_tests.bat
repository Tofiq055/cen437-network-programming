@echo off
REM CEN437 Project 04 - Wireshark Test Runner (Windows)
REM Bu script tum test senaryolarini calistirir

echo ========================================
echo   CEN437 Project 04 - Test Runner
echo ========================================
echo.

REM Virtual environment aktif et
call venv\Scripts\activate.bat

echo [1/3] Unit testleri calistiriliyor...
python -m pytest tests/ -v
echo.

echo [2/3] OBFS Mode testi baslatiliyor...
echo Server'i ayri terminal'de baslatmaniz gerekiyor:
echo   python server.py -m 3 -v --stats
echo.
echo Client otomatik test (5 mesaj):
timeout /t 5
python client.py -m 3 --auto-test 5 --verbose --stats
echo.

echo [3/3] Test tamamlandi!
echo.
echo Wireshark capture dosyalarini kaydetmeyi unutmayin:
echo   - default_mode_basic.pcapng
echo   - obfs_mode_http.pcapng
echo   - secure_obfs_mode.pcapng
echo.
pause
