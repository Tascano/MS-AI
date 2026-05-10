@echo off
REM ======================================================================
REM One-click launcher. Double-click this file each time you want to use
REM the app. It activates the virtual environment and starts Streamlit,
REM which will open the UI in your default browser.
REM ======================================================================

cd /d "%~dp0"

if not exist .venv\Scripts\activate.bat (
    echo [ERROR] The project hasn't been set up yet.
    echo Please double-click setup.bat first.
    echo.
    pause
    exit /b 1
)

call .venv\Scripts\activate.bat

echo.
echo ============================================================
echo  Starting the Fee Benchmark app...
echo  A browser tab should open automatically at
echo      http://localhost:8501
echo  If it doesn't, copy that address into Chrome / Edge.
echo  To stop the app, close this window.
echo ============================================================
echo.

streamlit run streamlit_app.py
