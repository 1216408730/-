@echo off
setlocal
cd /d "%~dp0"

set "PORT=%~1"
if "%PORT%"=="" set "PORT=8000"

rem Pick an ASCII-only venv path. pip hangs inside venvs whose path contains
rem non-ASCII characters, so never put the venv under the project folder here.
set "VENV=%SMART_HOME_VENV%"
if "%VENV%"=="" set "VENV=D:\smart_home_venv"
if not exist "%VENV%\Scripts\python.exe" if exist "%LOCALAPPDATA%" set "VENV=%LOCALAPPDATA%\smart_home_venv"

set "PYCMD="
where py >nul 2>nul
if not errorlevel 1 set "PYCMD=py -3.14"
if not defined PYCMD (
  where python >nul 2>nul
  if not errorlevel 1 set "PYCMD=python"
)
if not defined PYCMD (
  echo [ERROR] Python not found. Please install Python 3.12+.
  pause
  exit /b 1
)

if not exist "%VENV%\Scripts\python.exe" (
  echo [1/4] Creating virtual environment at %VENV%
  %PYCMD% -m venv "%VENV%"
  if errorlevel 1 (
    echo [ERROR] venv creation failed.
    pause
    exit /b 1
  )
) else (
  echo [1/4] Using existing virtual environment: %VENV%
)

echo [2/4] Upgrading pip...
"%VENV%\Scripts\python.exe" -m pip install -q --disable-pip-version-check -i https://pypi.tuna.tsinghua.edu.cn/simple --upgrade pip

echo [3/4] Installing dependencies...
"%VENV%\Scripts\python.exe" -m pip install -q --disable-pip-version-check -i https://pypi.tuna.tsinghua.edu.cn/simple -r backend\requirements.txt
if errorlevel 1 (
  echo [WARN] Mirror failed, retry with default PyPI...
  "%VENV%\Scripts\python.exe" -m pip install --disable-pip-version-check -r backend\requirements.txt
  if errorlevel 1 (
    echo [ERROR] pip install failed.
    pause
    exit /b 1
  )
)

echo [4/4] Starting server...
echo     Web : http://127.0.0.1:%PORT%
echo     Docs: http://127.0.0.1:%PORT%/docs
echo     Demo account: demo / demo123
echo     Press Ctrl+C to stop

if not defined NO_BROWSER start "" powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 3; Start-Process 'http://127.0.0.1:%PORT%'"

cd backend
"%VENV%\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port %PORT%