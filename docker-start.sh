#!/bin/bash

echo "🚀 Starting Spacecraft Autopilot System in Docker..."

# Start AI bridge server in background
echo "🤖 Starting AI Bridge Server..."
python ai_bridge_server.py &
AI_PID=$!

# Wait for AI server to be ready
sleep 5

# Start frontend server
echo "🌐 Starting Frontend Server..."
serve -s dist -p 3000 &
FRONTEND_PID=$!

echo "✅ System started successfully!"
echo "🎯 Landing page: http://localhost:3000"
echo "🚀 Demo: http://localhost:3000/demo"
echo "🤖 AI Server: ws://localhost:8765"

# Function to handle shutdown
cleanup() {
    echo "🛑 Shutting down services..."
    kill $AI_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    exit 0
}

# Set up signal handlers
trap cleanup SIGTERM SIGINT

# Wait for both processes
wait
