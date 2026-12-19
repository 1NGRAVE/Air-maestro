@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "APP_PY=.venv\Scripts\python.exe"
if not exist "%APP_PY%" set "APP_PY=runtime\python.exe"
if not exist "%APP_PY%" (
  echo Please use the portable release or D:\air-maestro.
  pause
  exit /b 1
)
"%APP_PY%" -B -m ma %*
if errorlevel 1 pause
