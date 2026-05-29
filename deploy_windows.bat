@echo off
echo ========================================================
echo         FRIDAY Native Windows Deployment Setup
echo ========================================================
echo.

:: 1. Set up Python Virtual Environment
echo [1/3] Setting up Python Virtual Environment...
if not exist "venv" (
    python -m venv venv
    echo Virtual environment created.
) else (
    echo Virtual environment already exists.
)

:: 2. Install Dependencies
echo [2/3] Installing FRIDAY dependencies...
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install fastapi uvicorn smolagents langchain langchain-core litellm textblob nltk PyPDF2 cryptography plotly networkx yfinance wikipedia opencv-python python-dotenv requests beautifulsoup4 arxiv paho-mqtt tinytuya langchain-google-genai chromadb playwright speechbrain torchaudio
playwright install chromium

:: 3. Finish
echo.
echo [3/3] Deployment complete!
echo.
echo ========================================================
echo FRIDAY is ready to run on Windows natively.
echo.
echo To START FRIDAY invisibly in the background:
echo Double-click 'start_friday_silent.vbs'
echo.
echo To STOP FRIDAY:
echo Double-click 'stop_friday.bat'
echo ========================================================
pause
