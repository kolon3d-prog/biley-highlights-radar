@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ============================================================
echo   BILEY TOP-10 HIGHLIGHTS RADAR — Launcher
echo ============================================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python 3.11+ was not found on PATH.
    echo Download Python from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

where ffmpeg >nul 2>nul
if errorlevel 1 (
    echo [WARNING] ffmpeg was not found on PATH.
    echo Twitch VOD export requires ffmpeg. Install it in PowerShell with:
    echo   winget install Gyan.FFmpeg
    echo (Then reopen this launcher after installation.)
    echo.
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creating local Python virtual environment (.venv)...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
)

echo [2/3] Checking/installing dependencies...
".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies. Check your internet connection.
    pause
    exit /b 1
)

if not exist ".env" (
    copy ".env.example" ".env" >nul
    echo.
    echo [SETUP] Created .env from .env.example.
    echo Get a free FACEIT Server-Side API Key at https://developers.faceit.com/
    echo Paste it into FACEIT_API_KEY= in Notepad, save, and close Notepad to continue.
    echo.
    notepad ".env"
)

echo [3/3] Starting Biley Top-10 Highlights Radar dashboard...
".venv\Scripts\python.exe" run.py serve
pause
