@echo off
echo Restarting backend with backup fix...
echo.

echo Stopping any existing backend process on port 8000...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do (
    echo Found process: %%a
    taskkill /F /PID %%a 2>nul
)

timeout /t 2 /nobreak >nul

echo.
echo Starting backend...
cd /d D:\LAN2\backend
start "LAN Backend" python -m uvicorn app.main_v2:app --host 127.0.0.1 --port 8000

echo.
echo Waiting for backend to start...
timeout /t 5 /nobreak >nul

echo.
echo Testing health endpoint...
curl -s http://127.0.0.1:8000/api/health

echo.
echo.
echo Backend restarted. You can now run UAT Test 02.
echo Backend console is in the new window that opened.
pause
