@echo off
REM One-click launcher for Windows: creates a virtual environment on first run, installs packages, starts the app.
cd /d "%~dp0"
if not exist .venv (
  echo First run: setting up (a few minutes)...
  python -m venv .venv || (echo Python 3.10+ is required: https://www.python.org/downloads/ & pause & exit /b 1)
  call .venv\Scripts\activate.bat
  python -m pip install --upgrade pip
  pip install -r requirements.txt || (echo Install failed - check your internet connection. & pause & exit /b 1)
) else (
  call .venv\Scripts\activate.bat
)
if not exist .env copy .env.example .env >nul
streamlit run app.py
pause
