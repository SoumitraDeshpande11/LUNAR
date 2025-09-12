import { useState, useEffect, useRef } from 'react';
import { ParallelTrainingManager, ParallelTrainingConfig, GlobalTrainingStats, TrainingSession } from '../../training/ParallelTrainingManager';
import { BasicWorld } from '../../core/BasicWorld';

interface TrainingWindowProps {
    world: BasicWorld;
    onClose: () => void;
}

export function TrainingWindow({ onClose }: TrainingWindowProps) {
    const [trainingManager, setTrainingManager] = useState<ParallelTrainingManager | null>(null);
    const [isInitialized, setIsInitialized] = useState(false);
    const [isInitializing, setIsInitializing] = useState(false);
    const [currentSession, setCurrentSession] = useState<TrainingSession | null>(null);
    const [stats, setStats] = useState<GlobalTrainingStats | null>(null);
    const [config, setConfig] = useState<ParallelTrainingConfig>({
        numEnvironments: 5,
        episodesPerEnvironment: 500,
        maxConcurrentEpisodes: 5,
        syncInterval: 10,
        saveInterval: 100,
        environmentConfig: {
            maxEpisodeSteps: 300,
            timeScale: 8.0,
            enableRealTimePhysics: false
        },
        enableModelSharing: true,
        logInterval: 25
    });
    const [logs, setLogs] = useState<string[]>([]);
    const [selectedTab, setSelectedTab] = useState<'overview' | 'config' | 'environments' | 'logs'>('overview');
    const updateIntervalRef = useRef<NodeJS.Timeout | null>(null);

    // Update stats periodically
    useEffect(() => {
        if (trainingManager && currentSession?.isRunning) {
            updateIntervalRef.current = setInterval(() => {
                const newStats = trainingManager.getTrainingStats();
                const newSession = trainingManager.getCurrentSession();
                setStats(newStats);
                setCurrentSession(newSession);
            }, 2000); // Update every 2 seconds
        }

        return () => {
            if (updateIntervalRef.current) {
                clearInterval(updateIntervalRef.current);
                updateIntervalRef.current = null;
            }
        };
    }, [trainingManager, currentSession?.isRunning]);

    // Cleanup on unmount
    useEffect(() => {
        return () => {
            if (trainingManager) {
                trainingManager.dispose();
            }
        };
    }, [trainingManager]);

    const handleInitialize = async () => {
        if (isInitializing || isInitialized) return;

        setIsInitializing(true);
        addLog('🔧 Initializing training system...');

        try {
            addLog(`🔧 Creating ParallelTrainingManager with ${config.numEnvironments} environments`);
            addLog(`🎯 Target: ${config.episodesPerEnvironment} episodes per environment`);
            const manager = new ParallelTrainingManager(config);
            await manager.initialize();
            
            setTrainingManager(manager);
            setIsInitialized(true);
            addLog('✅ Training system initialized successfully');
            addLog(`📊 ${config.numEnvironments} parallel environments ready`);
            addLog(`⏱️ Expected total episodes: ${config.numEnvironments * config.episodesPerEnvironment}`);
        } catch (error) {
            addLog(`❌ Failed to initialize: ${(error as Error).message}`);
        } finally {
            setIsInitializing(false);
        }
    };

    const handleStartTraining = async () => {
        if (!trainingManager || currentSession?.isRunning) return;

        try {
            addLog('🚀 Starting parallel training session...');
            const sessionId = await trainingManager.startTraining();
            const newSession = trainingManager.getCurrentSession();
            
            setCurrentSession(newSession);
            addLog(`✅ Training session ${sessionId} started`);
            addLog(`🎯 Target: ${config.numEnvironments * config.episodesPerEnvironment} total episodes`);
            
        } catch (error) {
            addLog(`❌ Failed to start training: ${(error as Error).message}`);
        }
    };

    const handleStopTraining = () => {
        if (!trainingManager || !currentSession?.isRunning) return;

        trainingManager.stopTraining();
        setCurrentSession(null);
        addLog('🛑 Training session stopped');
        
        if (updateIntervalRef.current) {
            clearInterval(updateIntervalRef.current);
            updateIntervalRef.current = null;
        }
    };

    const handlePauseEnvironment = (envId: string) => {
        if (!trainingManager) return;
        trainingManager.pauseEnvironment(envId);
        addLog(`⏸️ Environment ${envId} paused`);
    };

    const handleResumeEnvironment = (envId: string) => {
        if (!trainingManager) return;
        trainingManager.resumeEnvironment(envId);
        addLog(`▶️ Environment ${envId} resumed`);
    };

    const addLog = (message: string) => {
        const timestamp = new Date().toLocaleTimeString();
        setLogs(prev => [...prev.slice(-49), `[${timestamp}] ${message}`]); // Keep last 50 logs
    };

    const formatTime = (milliseconds: number) => {
        const seconds = Math.floor(milliseconds / 1000);
        const minutes = Math.floor(seconds / 60);
        const hours = Math.floor(minutes / 60);
        
        if (hours > 0) {
            return `${hours}h ${minutes % 60}m ${seconds % 60}s`;
        } else if (minutes > 0) {
            return `${minutes}m ${seconds % 60}s`;
        } else {
            return `${seconds}s`;
        }
    };

    const formatNumber = (num: number) => {
        return num.toLocaleString();
    };

    return (
        <div className="bg-black/90 backdrop-blur-sm border border-purple-500/30 rounded-lg p-4 text-white font-mono text-sm min-w-[800px] max-w-[1200px] max-h-[80vh] overflow-hidden flex flex-col">
            <div className="flex justify-between items-center mb-4">
                <h3 className="text-purple-300 font-bold text-lg">🧠 AI Training Center</h3>
                <button
                    onClick={onClose}
                    className="text-gray-400 hover:text-white transition-colors"
                >
                    ✕
                </button>
            </div>

            {/* Tab Navigation */}
            <div className="flex space-x-2 mb-4 border-b border-gray-700">
                {[
                    { key: 'overview', label: '📊 Overview', icon: '📊' },
                    { key: 'config', label: '⚙️ Config', icon: '⚙️' },
                    { key: 'environments', label: '🏟️ Environments', icon: '🏟️' },
                    { key: 'logs', label: '📝 Logs', icon: '📝' }
                ].map(tab => (
                    <button
                        key={tab.key}
                        onClick={() => setSelectedTab(tab.key as any)}
                        className={`px-3 py-2 rounded-t text-xs font-bold transition-colors ${
                            selectedTab === tab.key
                                ? 'bg-purple-600 text-white border-b-2 border-purple-400'
                                : 'text-gray-400 hover:text-white hover:bg-gray-800'
                        }`}
                    >
                        {tab.label}
                    </button>
                ))}
            </div>

            {/* Tab Content */}
            <div className="flex-1 overflow-auto">
                {selectedTab === 'overview' && (
                    <div className="space-y-4">
                        {/* Control Panel */}
                        <div className="bg-gray-900/50 border border-gray-600/30 rounded p-3">
                            <h4 className="text-yellow-300 mb-3 font-bold">🎮 Control Panel</h4>
                            <div className="grid grid-cols-3 gap-2">
                                <button
                                    onClick={handleInitialize}
                                    disabled={isInitializing || isInitialized}
                                    className={`px-3 py-2 rounded font-bold text-xs transition-colors ${
                                        isInitialized
                                            ? 'bg-green-600 text-white'
                                            : isInitializing
                                            ? 'bg-yellow-600 text-black'
                                            : 'bg-blue-600 hover:bg-blue-700 text-white'
                                    }`}
                                >
                                    {isInitializing ? '⏳ Initializing...' : isInitialized ? '✅ Initialized' : '🔧 Initialize'}
                                </button>
                                
                                <button
                                    onClick={handleStartTraining}
                                    disabled={!isInitialized || currentSession?.isRunning || false}
                                    className={`px-3 py-2 rounded font-bold text-xs transition-colors ${
                                        !isInitialized || currentSession?.isRunning
                                            ? 'bg-gray-600 text-gray-400 cursor-not-allowed'
                                            : 'bg-green-600 hover:bg-green-700 text-white'
                                    }`}
                                >
                                    🚀 Start Training
                                </button>
                                
                                <button
                                    onClick={handleStopTraining}
                                    disabled={!currentSession?.isRunning}
                                    className={`px-3 py-2 rounded font-bold text-xs transition-colors ${
                                        !currentSession?.isRunning
                                            ? 'bg-gray-600 text-gray-400 cursor-not-allowed'
                                            : 'bg-red-600 hover:bg-red-700 text-white'
                                    }`}
                                >
                                    🛑 Stop Training
                                </button>
                            </div>
                        </div>

                        {/* Training Status */}
                        {currentSession && (
                            <div className="bg-blue-900/20 border border-blue-500/30 rounded p-3">
                                <h4 className="text-blue-300 mb-3 font-bold">📊 Training Status</h4>
                                <div className="grid grid-cols-2 gap-4 text-xs">
                                    <div className="space-y-1">
                                        <div className="flex justify-between">
                                            <span className="text-gray-300">Session ID:</span>
                                            <span className="text-white font-mono">{currentSession.sessionId.split('-')[1]}</span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-gray-300">Status:</span>
                                            <span className={`font-bold ${currentSession.isRunning ? 'text-green-400' : 'text-red-400'}`}>
                                                {currentSession.isRunning ? '🟢 RUNNING' : '🔴 STOPPED'}
                                            </span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-gray-300">Runtime:</span>
                                            <span className="text-white">{formatTime(Date.now() - currentSession.startTime)}</span>
                                        </div>
                                    </div>
                                    <div className="space-y-1">
                                        <div className="flex justify-between">
                                            <span className="text-gray-300">Episodes:</span>
                                            <span className="text-white">{formatNumber(currentSession.totalEpisodes)}</span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-gray-300">Successful:</span>
                                            <span className="text-green-400">{formatNumber(currentSession.successfulEpisodes)}</span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-gray-300">Success Rate:</span>
                                            <span className={`font-bold ${
                                                (currentSession.successfulEpisodes / Math.max(currentSession.totalEpisodes, 1)) > 0.5 
                                                    ? 'text-green-400' : 'text-yellow-400'
                                            }`}>
                                                {((currentSession.successfulEpisodes / Math.max(currentSession.totalEpisodes, 1)) * 100).toFixed(1)}%
                                            </span>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        )}

                        {/* Global Statistics */}
                        {stats && (
                            <div className="bg-green-900/20 border border-green-500/30 rounded p-3">
                                <h4 className="text-green-300 mb-3 font-bold">📈 Global Statistics</h4>
                                <div className="grid grid-cols-3 gap-4 text-xs">
                                    <div className="space-y-1">
                                        <div className="flex justify-between">
                                            <span className="text-gray-300">Total Episodes:</span>
                                            <span className="text-white font-bold">{formatNumber(stats.totalEpisodes)}</span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-gray-300">Success Rate:</span>
                                            <span className="text-green-400 font-bold">{(stats.globalSuccessRate * 100).toFixed(1)}%</span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-gray-300">Episodes/sec:</span>
                                            <span className="text-yellow-400">{stats.episodesPerSecond.toFixed(2)}</span>
                                        </div>
                                    </div>
                                    <div className="space-y-1">
                                        <div className="flex justify-between">
                                            <span className="text-gray-300">Avg Reward:</span>
                                            <span className="text-white">{stats.globalAverageReward.toFixed(1)}</span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-gray-300">Best Reward:</span>
                                            <span className="text-purple-400 font-bold">{stats.bestEpisodeReward.toFixed(1)}</span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-gray-300">Training Time:</span>
                                            <span className="text-blue-400">{formatTime(stats.trainingTime)}</span>
                                        </div>
                                    </div>
                                    <div className="space-y-1">
                                        <div className="flex justify-between">
                                            <span className="text-gray-300">Environments:</span>
                                            <span className="text-white">{stats.environments.length}</span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-gray-300">Active:</span>
                                            <span className="text-green-400">{stats.environments.filter(e => e.isRunning).length}</span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-gray-300">Model Sync:</span>
                                            <span className="text-cyan-400">{config.enableModelSharing ? 'ON' : 'OFF'}</span>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        )}
                    </div>
                )}

                {selectedTab === 'config' && (
                    <div className="space-y-4">
                        <div className="bg-orange-900/20 border border-orange-500/30 rounded p-3">
                            <h4 className="text-orange-300 mb-3 font-bold">⚙️ Training Configuration</h4>
                            <div className="grid grid-cols-2 gap-4">
                                <div className="space-y-3">
                                    <div>
                                        <label className="block text-gray-300 text-xs mb-1">Environments:</label>
                                        <input
                                            type="number"
                                            value={config.numEnvironments}
                                            onChange={(e) => setConfig(prev => ({ ...prev, numEnvironments: parseInt(e.target.value) || 5 }))}
                                            className="w-full bg-gray-800 border border-gray-600 rounded px-2 py-1 text-white text-xs"
                                            min="1"
                                            max="10"
                                            disabled={isInitialized}
                                        />
                                    </div>
                                    <div>
                                        <label className="block text-gray-300 text-xs mb-1">Episodes per Environment:</label>
                                        <input
                                            type="number"
                                            value={config.episodesPerEnvironment}
                                            onChange={(e) => setConfig(prev => ({ ...prev, episodesPerEnvironment: parseInt(e.target.value) || 500 }))}
                                            className="w-full bg-gray-800 border border-gray-600 rounded px-2 py-1 text-white text-xs"
                                            min="10"
                                            max="5000"
                                            disabled={currentSession?.isRunning}
                                        />
                                    </div>
                                    <div>
                                        <label className="block text-gray-300 text-xs mb-1">Sync Interval:</label>
                                        <input
                                            type="number"
                                            value={config.syncInterval}
                                            onChange={(e) => setConfig(prev => ({ ...prev, syncInterval: parseInt(e.target.value) || 10 }))}
                                            className="w-full bg-gray-800 border border-gray-600 rounded px-2 py-1 text-white text-xs"
                                            min="1"
                                            max="100"
                                            disabled={currentSession?.isRunning}
                                        />
                                    </div>
                                </div>
                                <div className="space-y-3">
                                    <div>
                                        <label className="block text-gray-300 text-xs mb-1">Max Episode Steps:</label>
                                        <input
                                            type="number"
                                            value={config.environmentConfig.maxEpisodeSteps}
                                            onChange={(e) => setConfig(prev => ({ 
                                                ...prev, 
                                                environmentConfig: { 
                                                    ...prev.environmentConfig, 
                                                    maxEpisodeSteps: parseInt(e.target.value) || 300 
                                                }
                                            }))}
                                            className="w-full bg-gray-800 border border-gray-600 rounded px-2 py-1 text-white text-xs"
                                            min="100"
                                            max="2000"
                                            disabled={currentSession?.isRunning}
                                        />
                                    </div>
                                    <div>
                                        <label className="block text-gray-300 text-xs mb-1">Time Scale:</label>
                                        <input
                                            type="number"
                                            value={config.environmentConfig.timeScale}
                                            step="0.5"
                                            onChange={(e) => setConfig(prev => ({ 
                                                ...prev, 
                                                environmentConfig: { 
                                                    ...prev.environmentConfig, 
                                                    timeScale: parseFloat(e.target.value) || 8.0 
                                                }
                                            }))}
                                            className="w-full bg-gray-800 border border-gray-600 rounded px-2 py-1 text-white text-xs"
                                            min="1"
                                            max="20"
                                            disabled={currentSession?.isRunning}
                                        />
                                    </div>
                                    <div>
                                        <label className="flex items-center text-gray-300 text-xs">
                                            <input
                                                type="checkbox"
                                                checked={config.enableModelSharing}
                                                onChange={(e) => setConfig(prev => ({ ...prev, enableModelSharing: e.target.checked }))}
                                                className="mr-2"
                                                disabled={currentSession?.isRunning}
                                            />
                                            Enable Model Sharing
                                        </label>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                )}

                {selectedTab === 'environments' && stats && (
                    <div className="space-y-3">
                        <div className="bg-cyan-900/20 border border-cyan-500/30 rounded p-3">
                            <h4 className="text-cyan-300 mb-3 font-bold">🏟️ Training Environments</h4>
                            <div className="grid grid-cols-1 gap-2">
                                {stats.environments.map((env) => (
                                    <div key={env.environmentId} className="bg-gray-800/50 border border-gray-600/30 rounded p-2">
                                        <div className="flex justify-between items-center mb-2">
                                            <span className="text-white font-bold text-xs">{env.environmentId}</span>
                                            <div className="flex space-x-2">
                                                <span className={`px-2 py-1 rounded text-xs font-bold ${
                                                    env.isRunning ? 'bg-green-600 text-white' : 'bg-gray-600 text-gray-300'
                                                }`}>
                                                    {env.currentStatus}
                                                </span>
                                                <button
                                                    onClick={() => env.isRunning ? handlePauseEnvironment(env.environmentId) : handleResumeEnvironment(env.environmentId)}
                                                    className="px-2 py-1 rounded text-xs font-bold bg-blue-600 hover:bg-blue-700 text-white"
                                                    disabled={!currentSession?.isRunning}
                                                >
                                                    {env.isRunning ? '⏸️' : '▶️'}
                                                </button>
                                            </div>
                                        </div>
                                        <div className="grid grid-cols-4 gap-2 text-xs">
                                            <div className="flex justify-between">
                                                <span className="text-gray-400">Episodes:</span>
                                                <span className="text-white">{env.episodesCompleted}</span>
                                            </div>
                                            <div className="flex justify-between">
                                                <span className="text-gray-400">Success:</span>
                                                <span className="text-green-400">{(env.successRate * 100).toFixed(1)}%</span>
                                            </div>
                                            <div className="flex justify-between">
                                                <span className="text-gray-400">Avg Reward:</span>
                                                <span className="text-yellow-400">{env.averageReward.toFixed(1)}</span>
                                            </div>
                                            <div className="flex justify-between">
                                                <span className="text-gray-400">Last Result:</span>
                                                <span className={env.lastEpisodeResult?.success ? 'text-green-400' : 'text-red-400'}>
                                                    {env.lastEpisodeResult ? (env.lastEpisodeResult.success ? '✅' : '❌') : '-'}
                                                </span>
                                            </div>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>
                )}

                {selectedTab === 'logs' && (
                    <div className="bg-gray-900/50 border border-gray-600/30 rounded p-3">
                        <h4 className="text-white mb-3 font-bold">📝 Training Logs</h4>
                        <div className="bg-black/50 rounded p-2 h-64 overflow-y-auto font-mono text-xs">
                            {logs.length === 0 ? (
                                <div className="text-gray-500 italic">No logs yet...</div>
                            ) : (
                                logs.map((log, index) => (
                                    <div key={index} className="text-gray-300 leading-relaxed">
                                        {log}
                                    </div>
                                ))
                            )}
                        </div>
                        <div className="mt-2 flex justify-end">
                            <button
                                onClick={() => setLogs([])}
                                className="px-3 py-1 rounded text-xs font-bold bg-gray-600 hover:bg-gray-700 text-white"
                            >
                                Clear Logs
                            </button>
                        </div>
                    </div>
                )}
            </div>

            {/* Footer */}
            <div className="mt-4 pt-3 border-t border-gray-700 text-xs text-gray-400 text-center">
                🧠 Advanced RL Training System - Deep Q-Network with Experience Replay
            </div>
        </div>
    );
}
