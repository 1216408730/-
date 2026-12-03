@echo off
setlocal
cd /d "%~dp0backend"

set "PORT=%~1"
if "%PORT%"=="" set "PORT=8000"

set "VENV=%SMART_HOME_VENV%"
if "%VENV%"=="" set "VENV=D:\smart_home_venv"
if not exist "%VENV%\Scripts\python.exe" if exist "%LOCALAPPDATA%" set "VENV=%LOCALAPPDATA%\smart_home_venv"

if not exist "%VENV%\Scripts\python.exe" (
  echo [INFO] Virtual environment not found, running start.bat first...
  call "%~dp0start.bat" %PORT%
  exit /b
)

echo Starting: http://127.0.0.1:%PORT%
echo Docs    : http://127.0.0.1:%PORT%/docs
echo Account : demo / demo123
if not defined NO_BROWSER start "" powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 3; Start-Process 'http://127.0.0.1:%PORT%'"
"%VENV%\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port %PORT%