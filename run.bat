@echo off
REM Launch the tray app. Use pythonw so no console window stays open.
cd /d "%~dp0"
start "" pythonw "src\main.py"