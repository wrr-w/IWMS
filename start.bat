@echo off
chcp 65001 >nul
echo ========================================
echo IWMS - Start Application
echo ========================================

cd /d "%~dp0"

echo [1/3] Checking backend virtual environment...
cd backend
if not exist "venv" (
    echo   Creating virtual environment...
    python -m venv venv
)
call venv\Scripts\activate.bat

echo [2/3] Starting backend (port 8000)...
start "IWMS-Backend" cmd /k "cd /d %~dp0backend && venv\Scripts\activate && python -m uvicorn main:app --host localhost --port 8000"

echo.
echo [3/3] Checking frontend dependencies...
cd ..\frontend
if not exist "node_modules" (
    echo   Installing frontend dependencies...
    call npm install
)
echo   Starting frontend (port 3000)...
start "IWMS-Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo ========================================
echo Started Successfully!
echo ========================================
echo Backend:  http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo Frontend: http://localhost:3000
echo ========================================
echo.
echo Open in browser: http://localhost:3000
echo.
pause