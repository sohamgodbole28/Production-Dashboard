@echo off
title Manufacturing Record System Launcher
echo =======================================================
echo     MANUFACTURING RECORD SYSTEM LAUNCHER
echo =======================================================
echo.
echo [1/3] Checking virtual environment...

if not exist "venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment 'venv' not found!
    echo Please make sure you have run the setup instructions first.
    pause
    exit /b
)

echo [2/3] Starting FastAPI Uvicorn Server...
:: Start uvicorn in a separate window so you can monitor the application logs
start "FastAPI Web Server" venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000

echo Waiting 3 seconds for database check and server initialization...
timeout /t 3 /nobreak >nul

echo [3/3] Launching Web Application...
start http://127.0.0.1:8000/

echo.
echo =======================================================
echo  The server is running! Keep the log window open.
echo  Press any key in this window to close this launcher.
echo =======================================================
pause >nul
