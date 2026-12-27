@echo off
cd /d "%~dp0"
where py >nul 2>&1
if %errorlevel% equ 0 (
  set "PYTHON=py"
) else (
  set "PYTHON=python"
)
if not exist ".venv\Scripts\python.exe" (
  %PYTHON% -m venv .venv
  if errorlevel 1 (
    echo Python is required. Install Python 3.12 or 3.13 from python.org and check Add Python to PATH.
    pause
    exit /b 1
  )
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo Install failed. Check internet connection and Python installation.
  pause
  exit /b 1
)
echo Website: http://127.0.0.1:5000
".venv\Scripts\python.exe" app.py
pause
