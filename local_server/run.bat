@echo off
setlocal
cd /d "%~dp0"

echo [1/3] Python paketleri kuruluyor...
pip install -r requirements.txt

echo [2/3] Lokal TTS servisi baslatiliyor (http://127.0.0.1:5005) ...
python server.py

pause
