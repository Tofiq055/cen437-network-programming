#!/bin/bash
# CEN437 Project 04 - Wireshark Test Runner (Linux/Mac)

echo "========================================"
echo "  CEN437 Project 04 - Test Runner"
echo "========================================"
echo

# Activate virtual environment
source venv/bin/activate

echo "[1/3] Running unit tests..."
python -m pytest tests/ -v
echo

echo "[2/3] Starting OBFS mode test..."
echo "Start server in separate terminal:"
echo "  python server.py -m 3 -v --stats"
echo
echo "Client auto-test (5 messages):"
sleep 5
python client.py -m 3 --auto-test 5 --verbose --stats
echo

echo "[3/3] Tests completed!"
echo
echo "Don't forget to save Wireshark captures:"
echo "  - default_mode_basic.pcapng"
echo "  - obfs_mode_http.pcapng"
echo "  - secure_obfs_mode.pcapng"
