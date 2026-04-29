@echo off
chcp 65001 >nul
echo ========================================
echo IWMS - Running Built Application
echo ========================================

cd /d "%~dp0dist"

echo Starting IWMS...
echo.
echo Open browser at: http://localhost:8000
echo.

IWMS.exe 2> error.txt
if errorlevel 1 (
    echo.
    echo Program exited with error!
    echo Error output:
    type error.txt
)

echo.
echo Press any key to exit...
pause >nul