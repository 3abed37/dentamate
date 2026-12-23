@echo off
rem Double-click this file to start DentaMate on Windows.
cd /d "%~dp0"

rem First time only: create the Python environment and install the packages.
if not exist ".venv\Scripts\python.exe" py -m venv .venv
.venv\Scripts\python.exe -c "import streamlit, chromadb, pymupdf, dotenv, google.genai" 2>nul || .venv\Scripts\python.exe -m pip install -r requirements.txt

rem First time only: create the .env file that holds the secret key.
if not exist ".env" copy ".env.example" ".env" >nul

rem If the key is still empty, open the file so you can paste it.
findstr /r /c:"^GEMINI_API_KEY=." .env >nul
if errorlevel 1 (
    echo Paste your Gemini key after GEMINI_API_KEY= in Notepad, then save.
    start "" notepad ".env"
)

echo Starting DentaMate. Close this window to stop it.
.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
pause