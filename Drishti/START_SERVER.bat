@echo off
REM Start the Mobile API Server for Offline Crowd Detection Alerts
echo ============================================================
echo Starting Mobile API Server...
echo ============================================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python and try again
    pause
    exit /b 1
)

REM Check if Flask is installed
python -c "import flask" >nul 2>&1
if errorlevel 1 (
    echo [WARNING] Flask is not installed. Installing...
    pip install flask flask-cors
)

REM Start the server
echo Starting server on port 5000...
echo Press CTRL+C to stop the server
echo.
python start_server.py

pause

