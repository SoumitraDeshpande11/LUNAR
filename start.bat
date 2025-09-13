@echo off
echo 🚀 Starting Spacecraft Autopilot System...

:: Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found. Please install Python 3.8+
    pause
    exit /b 1
)

:: Check if Node.js is installed  
node --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Node.js not found. Please install Node.js
    pause
    exit /b 1
)

:: Create virtual environment if it doesn't exist
if not exist venv (
    echo 📦 Creating Python virtual environment...
    python -m venv venv
)

:: Activate virtual environment
echo 📦 Activating virtual environment...
call venv\Scripts\activate.bat

:: Install Python dependencies
echo 📦 Installing Python dependencies...
pip install -r requirements.txt

:: Install Node dependencies if needed
if not exist node_modules (
    echo 📦 Installing Node.js dependencies...
    npm install --legacy-peer-deps
)

:: Start AI server in background
echo 🤖 Starting AI Bridge Server...
start "AI Bridge Server" python ai_bridge_server.py

:: Wait for AI server to start
timeout /t 3 /nobreak >nul

:: Start frontend
echo 🌐 Starting Frontend...
echo 🎯 Landing page will open at: http://localhost:3000
echo 🚀 Demo will be available at: http://localhost:3000/demo
echo.
echo Press Ctrl+C to stop both servers
npm run dev

pause
