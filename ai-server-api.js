#!/usr/bin/env node
/**
 * 🤖 AI Server Management API - Simple HTTP server to manage Python AI server
 * This allows the frontend to start/stop the AI server as needed
 */

const express = require('express');
const { spawn, exec } = require('child_process');
const path = require('path');
const fs = require('fs');

const app = express();
const port = 3001; // Different from the main frontend port

app.use(express.json());
app.use(express.static('dist')); // Serve built frontend

let aiServerProcess = null;
let aiServerStatus = {
  isRunning: false,
  processId: null,
  startTime: null,
  attempts: 0
};

// CORS headers for development
app.use((req, res, next) => {
  res.header('Access-Control-Allow-Origin', '*');
  res.header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS');
  res.header('Access-Control-Allow-Headers', 'Origin, X-Requested-With, Content-Type, Accept');
  next();
});

/**
 * Check if AI server is running by testing WebSocket connection
 */
async function checkAIServerRunning() {
  return new Promise((resolve) => {
    try {
      const WebSocket = require('ws');
      const ws = new WebSocket('ws://localhost:8765');
      
      const timeout = setTimeout(() => {
        ws.terminate();
        resolve(false);
      }, 2000);

      ws.on('open', () => {
        clearTimeout(timeout);
        ws.close();
        resolve(true);
      });

      ws.on('error', () => {
        clearTimeout(timeout);
        resolve(false);
      });
    } catch (error) {
      resolve(false);
    }
  });
}

/**
 * Start the Python AI server
 */
async function startAIServer() {
  if (aiServerProcess && !aiServerProcess.killed) {
    console.log('🤖 AI server already running');
    return { success: true, message: 'AI server already running' };
  }

  return new Promise((resolve) => {
    console.log('🚀 Starting AI server...');
    aiServerStatus.attempts++;

    try {
      // Start the AI server Python script
      aiServerProcess = spawn('python', ['ai_bridge_server.py'], {
        cwd: __dirname,
        stdio: ['pipe', 'pipe', 'pipe']
      });

      aiServerProcess.on('error', (error) => {
        console.error('❌ Failed to start AI server:', error);
        aiServerStatus.isRunning = false;
        resolve({ success: false, message: 'Failed to start AI server: ' + error.message });
      });

      aiServerProcess.on('exit', (code) => {
        console.log(`🛑 AI server exited with code ${code}`);
        aiServerStatus.isRunning = false;
        aiServerStatus.processId = null;
        aiServerProcess = null;
      });

      // Give it a moment to start
      setTimeout(async () => {
        const isRunning = await checkAIServerRunning();
        if (isRunning) {
          aiServerStatus.isRunning = true;
          aiServerStatus.processId = aiServerProcess.pid;
          aiServerStatus.startTime = new Date().toISOString();
          console.log('✅ AI server started successfully');
          resolve({ success: true, message: 'AI server started successfully' });
        } else {
          console.error('❌ AI server failed to start properly');
          if (aiServerProcess) {
            aiServerProcess.kill();
          }
          resolve({ success: false, message: 'AI server failed to start properly' });
        }
      }, 3000);

    } catch (error) {
      console.error('❌ Error starting AI server:', error);
      resolve({ success: false, message: 'Error starting AI server: ' + error.message });
    }
  });
}

/**
 * Stop the AI server
 */
function stopAIServer() {
  if (aiServerProcess && !aiServerProcess.killed) {
    console.log('🛑 Stopping AI server...');
    aiServerProcess.kill('SIGTERM');
    
    // Force kill if it doesn't stop gracefully
    setTimeout(() => {
      if (aiServerProcess && !aiServerProcess.killed) {
        aiServerProcess.kill('SIGKILL');
      }
    }, 5000);
  }
  
  aiServerStatus.isRunning = false;
  aiServerStatus.processId = null;
  aiServerProcess = null;
  
  return { success: true, message: 'AI server stopped' };
}

// API Routes
app.get('/api/ai-server/status', async (req, res) => {
  const isActuallyRunning = await checkAIServerRunning();
  aiServerStatus.isRunning = isActuallyRunning;
  
  res.json({
    ...aiServerStatus,
    isRunning: isActuallyRunning
  });
});

app.post('/api/ai-server/start', async (req, res) => {
  try {
    const result = await startAIServer();
    res.json(result);
  } catch (error) {
    res.status(500).json({ 
      success: false, 
      message: 'Failed to start AI server: ' + error.message 
    });
  }
});

app.post('/api/ai-server/stop', (req, res) => {
  try {
    const result = stopAIServer();
    res.json(result);
  } catch (error) {
    res.status(500).json({ 
      success: false, 
      message: 'Failed to stop AI server: ' + error.message 
    });
  }
});

app.post('/api/ai-server/restart', async (req, res) => {
  try {
    stopAIServer();
    // Wait a moment before restarting
    await new Promise(resolve => setTimeout(resolve, 2000));
    const result = await startAIServer();
    res.json(result);
  } catch (error) {
    res.status(500).json({ 
      success: false, 
      message: 'Failed to restart AI server: ' + error.message 
    });
  }
});

// Health check endpoint
app.get('/health', (req, res) => {
  res.json({ status: 'ok', timestamp: new Date().toISOString() });
});

// Cleanup on exit
process.on('SIGINT', () => {
  console.log('🛑 Shutting down AI server API...');
  stopAIServer();
  process.exit(0);
});

process.on('SIGTERM', () => {
  stopAIServer();
  process.exit(0);
});

// Start the API server
app.listen(port, () => {
  console.log(`🌐 AI Server API running on http://localhost:${port}`);
  console.log(`📊 API Status: http://localhost:${port}/api/ai-server/status`);
  console.log(`🚀 Start AI: POST http://localhost:${port}/api/ai-server/start`);
  console.log(`🛑 Stop AI: POST http://localhost:${port}/api/ai-server/stop`);
});

module.exports = app;
