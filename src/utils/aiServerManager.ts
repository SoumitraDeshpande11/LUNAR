/**
 * 🤖 AI Server Manager - Automatically start/stop Python AI server when needed
 * This utility manages the Python AI bridge server lifecycle
 */

import { createLogger } from './logger';

const log = createLogger('ai:ServerManager');

interface AIServerStatus {
  isRunning: boolean;
  isStarting: boolean;
  processId?: number;
  lastStartTime?: number;
  startAttempts: number;
}

class AIServerManager {
  private status: AIServerStatus = {
    isRunning: false,
    isStarting: false,
    startAttempts: 0
  };
  
  private statusCheckInterval: ReturnType<typeof setInterval> | null = null;
  private maxStartAttempts = 3;
  private aiServerPort = 8765;
  private apiBaseUrl = 'http://localhost:3001/api/ai-server';

  constructor() {
    this.setupCleanup();
  }

  /**
   * Check if AI server is running by testing WebSocket connection
   */
  async isAIServerRunning(): Promise<boolean> {
    return new Promise((resolve) => {
      try {
        const ws = new WebSocket(`ws://localhost:${this.aiServerPort}`);
        const timeout = setTimeout(() => {
          ws.close();
          resolve(false);
        }, 2000);

        ws.onopen = () => {
          clearTimeout(timeout);
          ws.close();
          resolve(true);
        };

        ws.onerror = () => {
          clearTimeout(timeout);
          resolve(false);
        };

        ws.onclose = () => {
          clearTimeout(timeout);
          resolve(false);
        };
      } catch (error) {
        resolve(false);
      }
    });
  }

  /**
   * Start AI server automatically when needed
   */
  async startAIServer(): Promise<boolean> {
    if (this.status.isRunning || this.status.isStarting) {
      log.info('🤖 AI server already running or starting');
      return true;
    }

    if (this.status.startAttempts >= this.maxStartAttempts) {
      log.error('❌ Maximum AI server start attempts reached');
      return false;
    }

    this.status.isStarting = true;
    this.status.startAttempts++;
    log.info(`🚀 Starting AI server (attempt ${this.status.startAttempts}/${this.maxStartAttempts})`);

    try {
      // For browser environment, we'll use a different approach
      if (typeof window !== 'undefined') {
        return await this.startAIServerInBrowser();
      } else {
        // Node.js environment (not applicable for frontend)
        return await this.startAIServerInNode();
      }
    } catch (error) {
      log.error('❌ Failed to start AI server:', error);
      this.status.isStarting = false;
      return false;
    }
  }

  /**
   * Start AI server from browser by calling the management API
   */
  private async startAIServerInBrowser(): Promise<boolean> {
    try {
      // First check if server is already running
      const isRunning = await this.isAIServerRunning();
      if (isRunning) {
        this.status.isRunning = true;
        this.status.isStarting = false;
        log.info('✅ AI server is already running');
        return true;
      }

      // Try to start server via our management API
      const response = await fetch(`${this.apiBaseUrl}/start`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      }).catch(() => null);

      if (response && response.ok) {
        const result = await response.json();
        if (result.success) {
          // Wait for server to be ready
          let retries = 10;
          while (retries > 0 && !await this.isAIServerRunning()) {
            await new Promise(resolve => setTimeout(resolve, 1000));
            retries--;
          }

          if (retries > 0) {
            this.status.isRunning = true;
            this.status.isStarting = false;
            this.status.lastStartTime = Date.now();
            this.startStatusMonitoring();
            log.info('✅ AI server started successfully');
            return true;
          }
        }
      }
      
      // Fallback: Show user instructions
      this.showStartInstructions();
      return false;
    } catch (error) {
      log.error('❌ Failed to start AI server via API:', error);
      this.showStartInstructions();
      return false;
    }
  }

  /**
   * Start AI server in Node.js environment
   */
  private async startAIServerInNode(): Promise<boolean> {
    const { spawn } = await import('child_process');
    const path = await import('path');

    try {
      // Start Python AI server
      const serverScript = path.join(process.cwd(), 'ai_bridge_server.py');
      this.serverProcess = spawn('python', [serverScript], {
        stdio: ['pipe', 'pipe', 'pipe'],
        cwd: process.cwd()
      });

      this.serverProcess.on('error', (error: any) => {
        log.error('❌ AI server process error:', error);
        this.status.isStarting = false;
        this.status.isRunning = false;
      });

      this.serverProcess.on('exit', (code: number) => {
        log.info(`🛑 AI server process exited with code ${code}`);
        this.status.isRunning = false;
        this.serverProcess = null;
      });

      // Wait for server to be ready
      let retries = 15;
      while (retries > 0 && !await this.isAIServerRunning()) {
        await new Promise(resolve => setTimeout(resolve, 1000));
        retries--;
      }

      if (retries > 0) {
        this.status.isRunning = true;
        this.status.isStarting = false;
        this.status.processId = this.serverProcess.pid;
        this.status.lastStartTime = Date.now();
        this.startStatusMonitoring();
        log.info('✅ AI server started successfully');
        return true;
      } else {
        log.error('❌ AI server failed to start within timeout');
        this.status.isStarting = false;
        return false;
      }
    } catch (error) {
      log.error('❌ Failed to spawn AI server process:', error);
      this.status.isStarting = false;
      return false;
    }
  }

  /**
   * Show instructions to user on how to start AI server manually
   */
  private showStartInstructions(): void {
    const message = `
🤖 AI Server Required

To use AI features, please start the AI server:

Option 1: Run the start script
  • Double-click: start.ps1 (PowerShell)
  • Or: start.bat (Command Prompt)

Option 2: Manual start
  • Open terminal in project folder
  • Run: python ai_bridge_server.py

Option 3: Use NPM script
  • Run: npm run start:full

The AI server will start on ws://localhost:8765
    `;

    // Show notification to user
    if (typeof window !== 'undefined') {
      // Browser environment
      console.warn(message);
      
      // Try to show a user-friendly notification
      if ('Notification' in window && Notification.permission === 'granted') {
        new Notification('AI Server Required', {
          body: 'Please start the AI server to use AI features. Check console for instructions.',
          icon: '/favicon.ico'
        });
      } else if ('Notification' in window) {
        Notification.requestPermission().then(permission => {
          if (permission === 'granted') {
            new Notification('AI Server Required', {
              body: 'Please start the AI server to use AI features. Check console for instructions.',
              icon: '/favicon.ico'
            });
          }
        });
      }
      
      // Also try to show an alert (fallback)
      alert('🤖 AI Server Required\n\nTo use AI features, please start the AI server.\nCheck the browser console for detailed instructions.');
    }
  }

  /**
   * Start monitoring AI server status
   */
  private startStatusMonitoring(): void {
    if (this.statusCheckInterval) {
      clearInterval(this.statusCheckInterval);
    }

    this.statusCheckInterval = setInterval(async () => {
      const isRunning = await this.isAIServerRunning();
      if (this.status.isRunning && !isRunning) {
        log.warn('⚠️ AI server appears to have stopped');
        this.status.isRunning = false;
        if (this.statusCheckInterval) {
          clearInterval(this.statusCheckInterval);
          this.statusCheckInterval = null;
        }
      }
    }, 5000); // Check every 5 seconds
  }

  /**
   * Stop AI server
   */
  stopAIServer(): void {
    if (this.serverProcess) {
      log.info('🛑 Stopping AI server...');
      this.serverProcess.kill();
      this.serverProcess = null;
    }
    
    if (this.statusCheckInterval) {
      clearInterval(this.statusCheckInterval);
      this.statusCheckInterval = null;
    }
    
    this.status.isRunning = false;
    this.status.isStarting = false;
  }

  /**
   * Get current AI server status
   */
  getStatus(): AIServerStatus {
    return { ...this.status };
  }

  /**
   * Setup cleanup handlers
   */
  private setupCleanup(): void {
    if (typeof window !== 'undefined') {
      // Browser environment
      window.addEventListener('beforeunload', () => {
        this.stopAIServer();
      });
    } else if (typeof process !== 'undefined') {
      // Node.js environment
      process.on('exit', () => this.stopAIServer());
      process.on('SIGINT', () => this.stopAIServer());
      process.on('SIGTERM', () => this.stopAIServer());
    }
  }

  /**
   * Request user to start AI server with helpful UI
   */
  async requestAIServerStart(): Promise<boolean> {
    // First check if it's already running
    if (await this.isAIServerRunning()) {
      this.status.isRunning = true;
      return true;
    }

    // Try to start automatically
    const started = await this.startAIServer();
    if (started) {
      return true;
    }

    // If automatic start failed, guide user
    this.showStartInstructions();
    return false;
  }
}

// Export singleton instance
export const aiServerManager = new AIServerManager();

// Export utility functions
export const startAIServerIfNeeded = async (): Promise<boolean> => {
  return await aiServerManager.requestAIServerStart();
};

export const checkAIServerStatus = async (): Promise<boolean> => {
  return await aiServerManager.isAIServerRunning();
};

export const getAIServerStatus = (): AIServerStatus => {
  return aiServerManager.getStatus();
};
