@echo off
cd /d "%~dp0"
echo ========================================================
echo   Launching F.R.I.D.A.Y. Autonomous Cognitive Cockpit
echo ========================================================
echo.
if not exist ".\venv\Scripts\python.exe" (
    echo [ERROR] Python virtual environment not found in .\venv\
    pause
    exit /b 1
)
".\venv\Scripts\python.exe" -m friday dashboard --port 5000 --host 0.0.0.0
pause
