@echo off
chcp 65001 >nul
echo ========================================
echo IWMS - Build Package
echo ========================================

cd /d "%~dp0"

echo [1/4] Building frontend...
cd frontend
call npm run build
if errorlevel 1 (
    echo Frontend build failed!
    pause
    exit /b 1
)

echo.
echo [2/4] Copying frontend to backend static...
cd ..
if not exist "backend\static" mkdir backend\static
xcopy /E /I /Y frontend\dist\* backend\static\n
echo.
echo [3/4] Installing build dependencies...
cd backend
call venv\Scripts\activate.bat
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
    call venv\Scripts\activate.bat
)
pip install -r requirements.txt

echo.
echo [4/4] Building executable with PyInstaller...
pyinstaller --clean build.spec

echo.
echo ========================================
echo Build Complete!
echo ========================================
echo Executable: dist\IWMS.exe
echo ========================================

pause