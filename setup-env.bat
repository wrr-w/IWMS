@echo off
chcp 65001 >nul
echo ========================================
echo IWMS - Setup Virtual Environment
echo ========================================

cd /d "%~dp0backend"

if not exist "venv" (
    echo [1/2] Creating virtual environment...
    python -m venv venv
) else (
    echo [1/2] Virtual environment exists, skipping...
)

echo [2/2] Installing dependencies...
call venv\Scripts\activate.bat
pip install -r requirements.txt

echo.
echo ========================================
echo Setup Complete!
echo ========================================
echo Backend start command:
echo   cd backend
echo   call venv\Scripts\activate.bat
echo   python -m uvicorn main:app --host localhost --port 8000
echo.
echo Frontend start command:
echo   cd frontend
echo   npm install
echo   npm run dev
echo ========================================

pause