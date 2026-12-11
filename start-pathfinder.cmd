@echo off
setlocal
cd /d "%~dp0"
title Pathfinder AI

rem Pick a Python: project venv, shared backend venv, or system Python
set "PY="
if exist "%~dp0.venv\Scripts\python.exe" set "PY=%~dp0.venv\Scripts\python.exe"
if not defined PY if exist "%~dp0..\backend\.venv\Scripts\python.exe" set "PY=%~dp0..\backend\.venv\Scripts\python.exe"
if not defined PY set "PY=python"

"%PY%" -c "import fastapi, uvicorn" 2>nul
if errorlevel 1 (
  echo Installing requirements...
  "%PY%" -m pip install -r requirements.txt
)

echo.
echo  Pathfinder AI is starting at http://localhost:8001
echo  (Start Ollama for AI plans. Without it, the offline engine still works.)
echo  Press Ctrl+C to stop.
echo.
start "" /b cmd /c "timeout /t 3 >nul & start http://localhost:8001"
"%PY%" -m uvicorn app:app --app-dir "%~dp0" --host 127.0.0.1 --port 8001
echo Pathfinder stopped with exit code %errorlevel%.
pause
