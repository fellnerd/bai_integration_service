@echo off
REM Startet die Middleware im Ordner dieser Datei. Klont und loescht nichts.
cd /d "%~dp0"
IF NOT EXIST ".venv" "C:\Program Files\Python313\python.exe" -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe main.py
