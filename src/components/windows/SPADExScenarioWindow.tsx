import { useState, useEffect } from 'react';
import { SPADExScenario } from '../../scenarios/SPADExScenario';
import { BasicWorld } from '../../core/BasicWorld';
import { useAIServer } from '../../hooks/useAIServer';

interface SPADExScenarioWindowProps {
    world: BasicWorld;
    onClose: () => void;
}

export function SPADExScenarioWindow({ world, onClose }: SPADExScenarioWindowProps) {
    const [scenario, setScenario] = useState<SPADExScenario | null>(null);
    const [status, setStatus] = useState({
        active: false,
        phase: 'idle',
        failureTriggered: false,
        distance: null as number | null,
        timeToFailure: null as number | null
    });
    const [config, setConfig] = useState({
        failureDistance: 2.0,
        driftVelocity: 0.5
    });
    
    // Hook for AI server management
    const { requestAIServer, isRunning: aiServerRunning, isStarting: aiServerStarting } = useAIServer();

    // Initialize scenario and hook into world's tick listeners
    useEffect(() => {
        const newScenario = new SPADExScenario(world, config);
        setScenario(newScenario);

        const tick = (dt: number) => newScenario.update(dt);
        world.addTickListener(tick);
        
        return () => {
            try { newScenario.stop(); } catch {}
            try { world.removeTickListener(tick); } catch {}
        };
    }, [world]);

    // Update status periodically
    useEffect(() => {
        if (!scenario) return;

        const interval = setInterval(() => {
            setStatus(scenario.getStatus());
        }, 100);

        return () => clearInterval(interval);
    }, [scenario]);

    const handleStartFailure = async () => {
        if (scenario) {
            await scenario.simulate_failure();
        }
    };

    const handleStartSuccess = async () => {
        if (scenario) {
            await scenario.simulate_success();
        }
    };
    
    const handleStartPythonAI = async () => {
        if (scenario) {
            // First try to start AI server if needed
            console.log('🤖 Requesting AI server for Python AI scenario...');
            const aiReady = await requestAIServer();
            
            if (!aiReady) {
                console.warn('⚠️ AI server not available, but proceeding with attempt...');
            }
            
            try {
                await scenario.simulate_python_ai_success();
            } catch (error) {
                console.error('Python AI connection failed:', error);
                // More helpful error message
                alert(`🤖 Python AI Connection Failed\n\nThe AI server may not be running.\n\nQuick fix:\n• Double-click "start.ps1" in project folder\n• Or run: python ai_bridge_server.py\n\nError: ${(error as Error).message}`);
            }
        }
    };
    
    const handleStartMutualDocking = async () => {
        if (scenario) {
            try {
                await (scenario as any).simulate_mutual_docking_success();
            } catch (error) {
                console.error('Mutual docking setup failed:', error);
                alert(`Failed to start mutual docking: ${(error as Error).message}`);
            }
        }
    };
    
    const handleStartRescueDocking = async () => {
        if (scenario) {
            // First try to start AI server if needed
            console.log('🚁 Requesting AI server for Rescue Docking scenario...');
            const aiReady = await requestAIServer();
            
            if (!aiReady) {
                console.warn('⚠️ AI server not available, but proceeding with attempt...');
            }
            
            try {
                await (scenario as any).simulate_rescue_docking_showcase();
            } catch (error) {
                console.error('Rescue docking setup failed:', error);
                alert(`🚁 AI Rescue Docking Failed\n\nThe AI server may not be running.\n\nQuick fix:\n• Double-click "start.ps1" in project folder\n• Or run: python ai_bridge_server.py\n\nError: ${(error as Error).message}`);
            }
        }
    };

    const handleStop = () => {
        if (scenario) {
            scenario.stop();
        }
    };

    const handleReset = () => {
        if (scenario) {
            scenario.reset();
        }
    };

    const formatDistance = (dist: number | null) => {
        if (dist === null) return 'N/A';
        return `${dist.toFixed(2)}m`;
    };

    const formatTime = (time: number | null) => {
        if (time === null) return 'N/A';
        return `${time.toFixed(1)}s`;
    };

    return (
        <div className="bg-black/80 backdrop-blur-sm border border-cyan-500/30 rounded-lg p-4 text-white font-mono text-sm min-w-80">
            <div className="flex justify-between items-center mb-4">
                <h3 className="text-cyan-300 font-bold">SPADEx Docking Scenario</h3>
                <button
                    onClick={onClose}
                    className="text-gray-400 hover:text-white transition-colors"
                >
                    ✕
                </button>
            </div>

            {/* Scenario Description */}
            <div className="mb-4 p-3 bg-blue-900/20 border border-blue-500/30 rounded">
                <p className="text-blue-300 text-xs leading-relaxed">
                    Recreates the ISRO SPADEx docking failure where spacecraft drift apart 
                    just before successful docking. Use this to demonstrate what happens 
                    WITHOUT AI control vs WITH AI control.
                </p>
            </div>

            {/* AI Server Status */}
            <div className={`mb-4 p-2 border rounded ${
                aiServerRunning 
                    ? 'bg-green-900/20 border-green-500/30' 
                    : aiServerStarting
                    ? 'bg-yellow-900/20 border-yellow-500/30'
                    : 'bg-red-900/20 border-red-500/30'
            }`}>
                <div className="flex items-center justify-between">
                    <span className="text-xs text-gray-300">AI Server Status:</span>
                    <span className={`text-xs font-bold ${
                        aiServerRunning 
                            ? 'text-green-400' 
                            : aiServerStarting
                            ? 'text-yellow-400 animate-pulse'
                            : 'text-red-400'
                    }`}>
                        {aiServerRunning ? '🟢 CONNECTED' : aiServerStarting ? '🟡 STARTING...' : '🔴 OFFLINE'}
                    </span>
                </div>
            </div>

            {/* Configuration */}
            <div className="mb-4">
                <h4 className="text-yellow-300 mb-2">Configuration</h4>
                <div className="space-y-2">
                    <div className="flex justify-between items-center">
                        <label className="text-gray-300">Failure Distance:</label>
                        <input
                            type="number"
                            value={config.failureDistance}
                            onChange={(e) => setConfig(prev => ({
                                ...prev,
                                failureDistance: parseFloat(e.target.value) || 2.0
                            }))}
                            className="w-20 bg-gray-800 border border-gray-600 rounded px-2 py-1 text-white"
                            step="0.1"
                            min="0.1"
                            max="10"
                            disabled={status.active}
                        />
                        <span className="text-gray-400 text-xs">m</span>
                    </div>
                    <div className="flex justify-between items-center">
                        <label className="text-gray-300">Drift Velocity:</label>
                        <input
                            type="number"
                            value={config.driftVelocity}
                            onChange={(e) => setConfig(prev => ({
                                ...prev,
                                driftVelocity: parseFloat(e.target.value) || 0.5
                            }))}
                            className="w-20 bg-gray-800 border border-gray-600 rounded px-2 py-1 text-white"
                            step="0.1"
                            min="0.1"
                            max="5"
                            disabled={status.active}
                        />
                        <span className="text-gray-400 text-xs">m/s</span>
                    </div>
                </div>
            </div>

            {/* Status Display */}
            <div className="mb-4 p-3 bg-gray-900/50 border border-gray-600/30 rounded">
                <h4 className="text-green-300 mb-2">Status</h4>
                <div className="space-y-1 text-xs">
                    <div className="flex justify-between">
                        <span className="text-gray-300">Phase:</span>
                        <span className={`font-bold ${
                            (status as any).success ? 'text-green-400 animate-pulse' :
                            status.failureTriggered ? 'text-red-400' : 
                            status.active ? 'text-yellow-400' : 'text-gray-400'
                        }`}>
                            {status.phase}
                        </span>
                    </div>
                    <div className="flex justify-between">
                        <span className="text-gray-300">Distance:</span>
                        <span className="text-white">{formatDistance(status.distance)}</span>
                    </div>
                    <div className="flex justify-between">
                        <span className="text-gray-300">Time to Failure:</span>
                        <span className={`${
                            (status as any).success ? 'text-green-400' :
                            status.timeToFailure !== null && status.timeToFailure < 5 ? 'text-red-400' : 'text-white'
                        }`}>
                            {(status as any).success ? 'N/A - Success!' : formatTime(status.timeToFailure)}
                        </span>
                    </div>
                    {(status as any).mutual_docking && (
                        <div className="flex justify-between">
                            <span className="text-gray-300">Target Satellite:</span>
                            <span className={`${
                                (status as any).target_moving ? 'text-blue-400' : 'text-gray-400'
                            }`}>
                                {(status as any).target_moving ? 'Moving 🚀' : 'Stationary'}
                            </span>
                        </div>
                    )}
                    {(status as any).completionTime && (
                        <div className="flex justify-between">
                            <span className="text-gray-300">Completion Time:</span>
                            <span className="text-green-400 font-bold">
                                {(status as any).completionTime.toFixed(1)}s
                            </span>
                        </div>
                    )}
                    {(status as any).rescue_scenario && (
                        <div className="flex justify-between">
                            <span className="text-gray-300">Scenario Type:</span>
                            <span className="text-orange-400 font-bold">
                                🚁 RESCUE DOCKING
                            </span>
                        </div>
                    )}
                    {(status as any).rescue_scenario && (status as any).drift_complete !== undefined && (
                        <div className="flex justify-between">
                            <span className="text-gray-300">Drift Phase:</span>
                            <span className={`${
                                (status as any).drift_complete ? 'text-green-400' : 'text-yellow-400'
                            }`}>
                                {(status as any).drift_complete ? '✅ Complete' : '🌊 In Progress'}
                            </span>
                        </div>
                    )}
                    {(status as any).rescue_scenario && (status as any).ai_active !== undefined && (
                        <div className="flex justify-between">
                            <span className="text-gray-300">AI Status:</span>
                            <span className={`${
                                (status as any).ai_active ? 'text-blue-400 animate-pulse' : 'text-gray-400'
                            }`}>
                                {(status as any).ai_active ? '🤖 ACTIVE' : 'Standby'}
                            </span>
                        </div>
                    )}
                    {(status as any).success && (
                        <div className="mt-2 p-2 bg-green-900/30 border border-green-500/50 rounded">
                            <div className="text-green-300 font-bold text-center animate-pulse">
                                {(status as any).rescue_scenario ? 
                                    '🚁 AI RESCUE DOCKING SUCCESSFUL! 🚁' : 
                                    '🎉 SUCCESSFUL DOCKING! 🎉'
                                }
                            </div>
                            <div className="text-green-200 text-center text-xs mt-1">
                                {(status as any).rescue_scenario ? 
                                    'AI successfully recovered from drift scenario' :
                                    'Both satellites successfully connected'
                                }
                            </div>
                            <div className="text-green-200 text-center text-xs">
                                Thrusters automatically shut down
                            </div>
                        </div>
                    )}
                    {status.failureTriggered && (
                        <div className="mt-2 p-2 bg-red-900/30 border border-red-500/50 rounded">
                            <div className="text-red-300 font-bold text-center animate-pulse">
                                ⚠️ DOCKING FAILURE ⚠️
                            </div>
                            <div className="text-red-200 text-center text-xs mt-1">
                                Spacecraft drifting apart
                            </div>
                        </div>
                    )}
                </div>
            </div>

            {/* Control Buttons */}
            <div className="space-y-2">
                <div className="grid grid-cols-1 gap-2">
                    <button
                        onClick={handleStartFailure}
                        disabled={status.active}
                        className={`px-3 py-2 rounded font-bold text-xs transition-colors ${
                            status.active
                                ? 'bg-gray-600 text-gray-400 cursor-not-allowed'
                                : 'bg-red-600 hover:bg-red-700 text-white'
                        }`}
                    >
                        🚫 Simulate Failure
                    </button>
                </div>
                <div className="grid grid-cols-2 gap-2">
                    <button
                        onClick={handleStartSuccess}
                        disabled={status.active}
                        className={`px-3 py-2 rounded font-bold text-xs transition-colors ${
                            status.active
                                ? 'bg-gray-600 text-gray-400 cursor-not-allowed'
                                : 'bg-green-600 hover:bg-green-700 text-white'
                        }`}
                    >
                        🤖 JS AI Success
                    </button>
                    <button
                        onClick={handleStartPythonAI}
                        disabled={status.active}
                        className={`px-3 py-2 rounded font-bold text-xs transition-colors ${
                            status.active
                                ? 'bg-gray-600 text-gray-400 cursor-not-allowed'
                                : aiServerRunning
                                ? 'bg-blue-600 hover:bg-blue-700 text-white'
                                : 'bg-blue-800 hover:bg-blue-600 text-blue-200'
                        }`}
                    >
                        🐍 Python AI {aiServerRunning ? '' : '(Auto-start)'}
                    </button>
                </div>
                
                {/* NEW: Enhanced Docking Scenarios */}
                <div className="grid grid-cols-1 gap-2">
                    <button
                        onClick={handleStartMutualDocking}
                        disabled={status.active}
                        className={`px-3 py-2 rounded font-bold text-xs transition-colors ${
                            status.active
                                ? 'bg-gray-600 text-gray-400 cursor-not-allowed'
                                : 'bg-purple-600 hover:bg-purple-700 text-white'
                        }`}
                    >
                        🤝 MUTUAL DOCKING - Both Satellites Move!
                    </button>
                    <button
                        onClick={handleStartRescueDocking}
                        disabled={status.active}
                        className={`px-3 py-2 rounded font-bold text-xs transition-colors ${
                            status.active
                                ? 'bg-gray-600 text-gray-400 cursor-not-allowed'
                                : aiServerRunning
                                ? 'bg-orange-600 hover:bg-orange-700 text-white'
                                : 'bg-orange-800 hover:bg-orange-600 text-orange-200'
                        }`}
                    >
                        🚁 AI RESCUE DOCKING {aiServerRunning ? '' : '(Auto-start AI)'}
                    </button>
                </div>
                
                <div className="grid grid-cols-2 gap-2">
                    <button
                        onClick={handleStop}
                        disabled={!status.active}
                        className={`px-3 py-2 rounded font-bold text-xs transition-colors ${
                            !status.active
                                ? 'bg-gray-600 text-gray-400 cursor-not-allowed'
                                : 'bg-orange-600 hover:bg-orange-700 text-white'
                        }`}
                    >
                        ⏹️ Stop
                    </button>
                    <button
                        onClick={handleReset}
                        className="px-3 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded font-bold text-xs transition-colors"
                    >
                        🔄 Reset
                    </button>
                </div>
            </div>

            {/* Instructions */}
            <div className="mt-4 p-2 bg-gray-800/50 border border-gray-500/30 rounded text-xs text-gray-300">
                <strong>Instructions:</strong>
                <ul className="mt-1 space-y-1 list-disc list-inside">
                    <li>"Simulate Failure" recreates SPADEx drift scenario</li>
                    <li>"JS AI Success" uses built-in JavaScript AI (single satellite)</li>
                    <li><strong>"Python AI"</strong> connects to your trained Python AI agent</li>
                    <li><strong>🎆 "MUTUAL DOCKING"</strong> - BOTH satellites move toward each other!</li>
                    <li><strong>🚁 "AI RESCUE DOCKING"</strong> - Drift apart, then AI recovers!</li>
                    <li>Rescue docking shows AI capabilities: drift → AI takes control → success</li>
                    <li>Make sure <code>ai_bridge_server.py</code> is running for Python AI modes</li>
                    <li>Success shows green status with completion time and "thrusters off"</li>
                    <li>Failure triggers at {config.failureDistance}m, drift at {config.driftVelocity}m/s</li>
                </ul>
            </div>
        </div>
    );
}
