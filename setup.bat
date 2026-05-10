@echo off
REM ======================================================================
REM First-time setup for Windows. Run this ONCE after installing Python.
REM Double-click this file, or right-click and "Run as administrator" if
REM you hit permission errors.
REM ======================================================================

setlocal enabledelayedexpansion
cd /d "%~dp0"

echo.
echo ============================================================
echo  Marketplace Fee Benchmark - First-time setup
echo ============================================================
echo.

REM --- Check Python is installed and on PATH ---
where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python is not installed or not on PATH.
    echo.
    echo Please install Python 3.11 or newer from:
    echo     https://www.python.org/downloads/windows/
    echo.
    echo During install, TICK the box "Add python.exe to PATH".
    echo Then close this window and double-click setup.bat again.
    echo.
    pause
    exit /b 1
)

for /f "tokens=*" %%v in ('python --version') do set PYVER=%%v
echo Found %PYVER%
echo.

REM --- Create virtual environment ---
if exist .venv (
    echo Virtual environment already exists, skipping creation.
) else (
    echo Creating virtual environment in .venv ...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment. See message above.
        pause
        exit /b 1
    )
)

REM --- Activate venv and install dependencies ---
call .venv\Scripts\activate.bat
if errorlevel 1 (
    echo [ERROR] Could not activate virtual environment.
    pause
    exit /b 1
)

echo.
echo Upgrading pip ...
python -m pip install --upgrade pip

echo.
echo Installing project and dependencies (this can take 3-5 minutes) ...
python -m pip install -e .
if errorlevel 1 (
    echo [ERROR] Dependency install failed. Check your internet connection.
    pause
    exit /b 1
)

echo.
echo Installing the Chromium browser used for capturing rate cards ...
python -m playwright install chromium
if errorlevel 1 (
    echo [ERROR] Browser install failed.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo  Setup complete!
echo  Now double-click run.bat to launch the app.
echo ============================================================
echo.
pause
