@echo off
cd /d "%~dp0"
if exist venv\Scripts\python.exe (
  venv\Scripts\python.exe -m uvicorn main:app
) else (
  python -m uvicorn main:app
)
