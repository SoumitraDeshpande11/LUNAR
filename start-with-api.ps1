# Enhanced PowerShell script with AI server API management
Write-Host "🚀 Starting Spacecraft Autopilot System with Smart AI Management..." -ForegroundColor Green

# Check if Python is installed
try {
    $pythonVersion = python --version
    Write-Host "✅ Found Python: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python not found. Please install Python 3.8+" -ForegroundColor Red
    pause
    exit 1
}

# Check if Node.js is installed
try {
    $nodeVersion = node --version
    Write-Host "✅ Found Node.js: $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Node.js not found. Please install Node.js" -ForegroundColor Red
    pause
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

Write-Host "🌐 Starting AI Management API Server..." -ForegroundColor Cyan
$apiServer = Start-Process node -ArgumentList "ai-server-api.js" -PassThru -WindowStyle Minimized

# Wait a moment for API server to start
Start-Sleep 2

Write-Host "🌐 Starting Frontend with Smart AI Features..." -ForegroundColor Cyan
Write-Host "🎯 Landing page will open at: http://localhost:3000" -ForegroundColor Green
Write-Host "🚀 Demo with AI auto-start at: http://localhost:3000/demo" -ForegroundColor Green
Write-Host "🤖 AI Server API at: http://localhost:3001" -ForegroundColor Blue
Write-Host ""
Write-Host "✨ NEW FEATURES:" -ForegroundColor Magenta
Write-Host "  • AI server starts automatically when you click AI simulation buttons" -ForegroundColor White
Write-Host "  • Green/Red indicators show AI server status in real-time" -ForegroundColor White
Write-Host "  • No more manual AI server management!" -ForegroundColor White
Write-Host ""
Write-Host "Press Ctrl+C to stop all servers" -ForegroundColor Yellow

try {
    npm run dev
} finally {
    # Cleanup: Stop API server when frontend stops
    Write-Host "🛑 Stopping AI Management API..." -ForegroundColor Red
    Stop-Process -Id $apiServer.Id -Force -ErrorAction SilentlyContinue
    Write-Host "✅ All processes stopped" -ForegroundColor Green
}
