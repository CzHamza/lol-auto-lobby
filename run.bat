@echo off
REM Launch the tray app without a console window.
REM
REM Tries, in order:
REM   1. "pythonw" on the system PATH (standard python.org installs)
REM   2. "pyw" / "py -3" launchers (also python.org installs)
REM   3. Common Anaconda/Miniconda install folders directly, since conda's
REM      base environment is normally only added to PATH inside an activated
REM      terminal session (auto-activation via shell profile), NOT to the
REM      system PATH - so it's invisible to a double-clicked file even
REM      though "pythonw" works fine when you type it in a terminal.
REM
REM Everything is logged to bootstrap.log for troubleshooting.

setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ---- %date% %time% ---- > bootstrap.log
echo Working dir: %cd% >> bootstrap.log

where pythonw >> bootstrap.log 2>&1
if %errorlevel%==0 (
    echo Using: pythonw (PATH) >> bootstrap.log
    start "" pythonw "src\main.py"
    goto :eof
)

where pyw >> bootstrap.log 2>&1
if %errorlevel%==0 (
    echo Using: pyw (PATH) >> bootstrap.log
    start "" pyw "src\main.py"
    goto :eof
)

where py >> bootstrap.log 2>&1
if %errorlevel%==0 (
    echo Using: py -3 (PATH) >> bootstrap.log
    start "" py -3 "src\main.py"
    goto :eof
)

echo Not found on PATH, checking common Anaconda/Miniconda locations... >> bootstrap.log

set CANDIDATES=%USERPROFILE%\anaconda3\pythonw.exe;%USERPROFILE%\miniconda3\pythonw.exe;%USERPROFILE%\Miniconda3\pythonw.exe;%USERPROFILE%\Anaconda3\pythonw.exe;%LOCALAPPDATA%\Continuum\anaconda3\pythonw.exe;%ProgramData%\Anaconda3\pythonw.exe;%ProgramData%\Miniconda3\pythonw.exe

for %%P in ("%CANDIDATES:;=" "%") do (
    if exist %%P (
        echo Using: %%P >> bootstrap.log
        start "" %%P "src\main.py"
        goto :eof
    )
)

echo NONE of pythonw / pyw / py / known conda paths were found. >> bootstrap.log

echo =======================================================
echo  Python bulunamadi / Python not found.
echo.
echo  Eger Anaconda veya Miniconda kullaniyorsan (terminalde
echo  basinda "(base)" goruyorsan budur), sorun su: conda'nin
echo  Python'u sadece terminal icinde calisiyor, dosyaya cift
echo  tiklayinca gorunmuyor. Bu dosya bilinen conda klasorlerini
echo  otomatik kontrol etti ama bulamadi.
echo.
echo  Cozum: Anaconda Prompt'u ac, bu klasore "cd" ile gir,
echo  sonra su komutu yaz:
echo      pythonw src\main.py
echo.
echo  If you use Anaconda/Miniconda (you'll see "(base)" at the
echo  start of your terminal prompt), the issue is that conda's
echo  Python only works inside a terminal, not when double-
echo  clicking a file. This script checked common conda folders
echo  but didn't find yours.
echo.
echo  Fix: open "Anaconda Prompt", cd into this folder, then run:
echo      pythonw src\main.py
echo =======================================================
pause