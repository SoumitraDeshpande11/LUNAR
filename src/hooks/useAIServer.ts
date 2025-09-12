/**
 * 🤖 useAIServer Hook - React hook for managing AI server lifecycle
 * Automatically starts AI server when needed by simulation buttons
 */

import { useState, useEffect, useCallback } from 'react';
import { createLogger } from '../utils/logger';

const log = createLogger('hooks:useAIServer');

interface AIServerStatus {
  isRunning: boolean;
  isStarting: boolean;
  hasError: boolean;
  errorMessage?: string;
  lastChecked?: number;
}

export const useAIServer = () => {
  const [status, setStatus] = useState<AIServerStatus>({
    isRunning: false,
    isStarting: false,
    hasError: false
  });

  /**
   * Check if AI server is running by testing WebSocket connection
   */
  const checkAIServerStatus = useCallback(async (): Promise<boolean> => {
    return new Promise((resolve) => {
      try {
        const ws = new WebSocket('ws://localhost:8765');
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
  }, []);

  /**
   * Start AI server with user-friendly approach
   */
  const startAIServer = useCallback(async (): Promise<boolean> => {
    setStatus(prev => ({ ...prev, isStarting: true, hasError: false }));
    log.info('🚀 Starting AI server...');

    try {
      // First check if already running
      const isAlreadyRunning = await checkAIServerStatus();
      if (isAlreadyRunning) {
        setStatus(prev => ({
          ...prev,
          isRunning: true,
          isStarting: false,
          hasError: false,
          lastChecked: Date.now()
        }));
        log.info('✅ AI server is already running');
        return true;
      }

      // Try to start via API (if available)
      try {
        const response = await fetch('http://localhost:3001/api/ai-server/start', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' }
        });

        if (response.ok) {
          const result = await response.json();
          if (result.success) {
            // Wait for server to be ready
            let retries = 10;
            while (retries > 0) {
              await new Promise(resolve => setTimeout(resolve, 1000));
              const isRunning = await checkAIServerStatus();
              if (isRunning) {
                setStatus(prev => ({
                  ...prev,
                  isRunning: true,
                  isStarting: false,
                  hasError: false,
                  lastChecked: Date.now()
                }));
                log.info('✅ AI server started successfully');
                return true;
              }
              retries--;
            }
          }
        }
      } catch (apiError) {
        log.warn('⚠️ Could not start AI server via API, showing manual instructions');
      }

      // If API method failed, guide user to start manually
      setStatus(prev => ({
        ...prev,
        isStarting: false,
        hasError: true,
        errorMessage: 'Please start AI server manually'
      }));

      showStartInstructions();
      return false;

    } catch (error) {
      log.error('❌ Failed to start AI server:', error);
      setStatus(prev => ({
        ...prev,
        isStarting: false,
        hasError: true,
        errorMessage: error instanceof Error ? error.message : 'Unknown error'
      }));
      return false;
    }
  }, [checkAIServerStatus]);

  /**
   * Show user-friendly instructions for starting AI server manually
   */
  const showStartInstructions = useCallback(() => {
    const message = `🤖 AI Server Required

To use AI-powered simulations, please start the AI server:

✅ EASY: Double-click "start.ps1" in the project folder
   (This starts both AI server and frontend together)

🔧 MANUAL: Open terminal and run:
   • python ai_bridge_server.py

📦 NPM: Run "npm run start:full"

The AI server runs on ws://localhost:8765`;

    console.warn(message);

    // Show browser notification if possible
    if ('Notification' in window) {
      if (Notification.permission === 'granted') {
        new Notification('🤖 AI Server Required', {
          body: 'Please start the AI server to use AI features. Check console for instructions.',
          icon: '/favicon.ico'
        });
      } else if (Notification.permission !== 'denied') {
        Notification.requestPermission().then(permission => {
          if (permission === 'granted') {
            new Notification('🤖 AI Server Required', {
              body: 'Please start the AI server to use AI features. Check console for instructions.',
              icon: '/favicon.ico'
            });
          }
        });
      }
    }

    // Also show a modal-style alert as fallback
    alert(`🤖 AI Server Required

To use AI-powered simulations, please start the AI server.

EASY: Double-click "start.ps1" in the project folder

Check the browser console for detailed instructions.`);
  }, []);

  /**
   * Request AI server to be started (main function for components to use)
   */
  const requestAIServer = useCallback(async (): Promise<boolean> => {
    log.info('🎯 AI server requested by component');
    
    // First do a quick check
    const isRunning = await checkAIServerStatus();
    if (isRunning) {
      setStatus(prev => ({
        ...prev,
        isRunning: true,
        hasError: false,
        lastChecked: Date.now()
      }));
      return true;
    }

    // If not running, try to start it
    return await startAIServer();
  }, [checkAIServerStatus, startAIServer]);

  /**
   * Refresh server status
   */
  const refreshStatus = useCallback(async () => {
    const isRunning = await checkAIServerStatus();
    setStatus(prev => ({
      ...prev,
      isRunning,
      lastChecked: Date.now(),
      hasError: prev.hasError && !isRunning // Clear error if server is now running
    }));
  }, [checkAIServerStatus]);

  // Check status on mount and periodically
  useEffect(() => {
    // Initial check
    refreshStatus();

    // Set up periodic checking (every 10 seconds)
    const interval = setInterval(refreshStatus, 10000);

    return () => clearInterval(interval);
  }, [refreshStatus]);

  return {
    status,
    requestAIServer,
    refreshStatus,
    checkStatus: checkAIServerStatus,
    isRunning: status.isRunning,
    isStarting: status.isStarting,
    hasError: status.hasError,
    errorMessage: status.errorMessage
  };
};
