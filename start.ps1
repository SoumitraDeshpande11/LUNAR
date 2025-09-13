# PowerShell script to start both AI server and frontend
Write-Host "🚀 Starting Spacecraft Autopilot System..." -ForegroundColor Green

# Check if Python is installed
try {
    $pythonVersion = python --version
    Write-Host "✅ Found Python: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python not found. Please install Python 3.8+" -ForegroundColor Red
    exit 1
}

# Check if Node.js is installed
try {
    $nodeVersion = node --version
    Write-Host "✅ Found Node.js: $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Node.js not found. Please install Node.js" -ForegroundColor Red
    exit 1
}

# Install Python dependencies if needed
if (-not (Test-Path "venv")) {
    Write-Host "📦 Creating Python virtual environment..." -ForegroundColor Yellow
    python -m venv venv
}

Write-Host "📦 Activating virtual environment..." -ForegroundColor Yellow
& ".\venv\Scripts\Activate.ps1"

Write-Host "📦 Installing Python dependencies..." -ForegroundColor Yellow
pip install -r requirements.txt

# Install Node dependencies if needed
if (-not (Test-Path "node_modules")) {
    Write-Host "📦 Installing Node.js dependencies..." -ForegroundColor Yellow
    npm install --legacy-peer-deps
}

# Start AI server in background
Write-Host "🤖 Starting AI Bridge Server..." -ForegroundColor Cyan
$aiServer = Start-Process python -ArgumentList "ai_bridge_server.py" -PassThru -WindowStyle Minimized

# Wait a moment for AI server to start
Start-Sleep 3

# Start frontend
Write-Host "🌐 Starting Frontend..." -ForegroundColor Cyan
Write-Host "🎯 Landing page will open at: http://localhost:3000" -ForegroundColor Green
Write-Host "🚀 Demo will be available at: http://localhost:3000/demo" -ForegroundColor Green
Write-Host "" 
Write-Host "Press Ctrl+C to stop both servers" -ForegroundColor Yellow

try {
    npm run dev
} finally {
    # Cleanup: Stop AI server when frontend stops
    Write-Host "🛑 Stopping AI Bridge Server..." -ForegroundColor Red
    Stop-Process -Id $aiServer.Id -Force -ErrorAction SilentlyContinue
    Write-Host "✅ All processes stopped" -ForegroundColor Green
}
