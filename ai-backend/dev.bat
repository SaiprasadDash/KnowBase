@echo off

if "%1"=="start" (
    cd /d "E:\WORK\KB\ai-backend"
    call .venv\Scripts\activate.bat
    set PYTHONDONTWRITEBYTECODE=1
    python -m uvicorn app.main:app --reload --port 8001
) else (
    echo Usage: dev start
)