@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "RUNTIME=python"
if exist "dashboard\.venv\Scripts\python.exe" set "RUNTIME=dashboard\.venv\Scripts\python.exe"
"%RUNTIME%" -c "import openpyxl" >nul 2>&1
if errorlevel 1 (
  python -m venv dashboard\.venv || goto error
  dashboard\.venv\Scripts\python.exe -m pip install -r dashboard\requirements.txt || goto error
  set "RUNTIME=dashboard\.venv\Scripts\python.exe"
)
"%RUNTIME%" -B dashboard\server.py --open
if errorlevel 1 goto error
exit /b 0
:error
echo Check Python 3.10+ and dashboard/requirements.txt.
pause
exit /b 1
