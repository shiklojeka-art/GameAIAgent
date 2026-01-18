@echo off
echo ==========================================
echo    STARTING GAME AI AGENT v1 (WINDOWS)
echo ==========================================
echo.
echo [1/2] Checking Python environment...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found! Please install Python from python.org
    pause
    exit /b
)

echo [2/2] Installing requirements (one-time setup)...
pip install -r requirements.txt

echo.
echo Launching AI Agent...
python main.py
echo.
echo Process finished.
pause
