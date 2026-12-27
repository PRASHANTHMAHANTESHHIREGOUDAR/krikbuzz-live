@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo First-time setup:
  py -3 -m venv .venv
  call .venv\Scripts\activate
  python -m pip install --upgrade pip
  pip install -r requirements.txt
) else (
  call .venv\Scripts\activate
)
if not exist ".env" (
  echo ERROR: Copy .env.example to .env and add your MongoDB URI and JWT_SECRET.
  pause
  exit /b 1
)
python app.py
pause
