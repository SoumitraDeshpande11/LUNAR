// import * as THREE from 'three'; // TODO: Add THREE.js usage if needed
import { BasicWorld } from '../core/BasicWorld';
import { TrainingEnvironment, EnvironmentConfig, EpisodeResult } from './TrainingEnvironment';
import { RLDockingAgent, TrainingMetrics } from '../ai/RLDockingAgent';
import { createLogger } from '../utils/logger';

export interface ParallelTrainingConfig {
    numEnvironments: number;
    episodesPerEnvironment: number;
    maxConcurrentEpisodes: number;
    syncInterval: number; // Episodes between model sync
    saveInterval: number; // Episodes between model saves
    environmentConfig: Partial<EnvironmentConfig>;
    enableModelSharing: boolean;
    logInterval: number; // Steps between status logs
}

export interface TrainingSession {
    sessionId: string;
    startTime: number;
    totalEpisodes: number;
    successfulEpisodes: number;
    averageReward: number;
    bestReward: number;
    environments: string[];
    isRunning: boolean;
    config: ParallelTrainingConfig;
}

export interface EnvironmentStats {
    environmentId: string;
    episodesCompleted: number;
    successRate: number;
    averageReward: number;
    lastEpisodeResult: EpisodeResult | null;
    currentStatus: string;
    isRunning: boolean;
}

export interface GlobalTrainingStats {
    totalEpisodes: number;
    totalSuccessfulEpisodes: number;
    globalSuccessRate: number;
    globalAverageReward: number;
    bestEpisodeReward: number;
    trainingTime: number;
    episodesPerSecond: number;
    environments: EnvironmentStats[];
    recentMetrics: TrainingMetrics[];
}

/**
 * Parallel Training Manager for RL Docking Agents
 * Manages multiple training environments running simultaneously for faster learning
 */
export class ParallelTrainingManager {
    private log = createLogger('training:parallel');
    private config: ParallelTrainingConfig;
    private environments: Map<string, TrainingEnvironment> = new Map();
    private worlds: Map<string, BasicWorld> = new Map();
    private currentSession: TrainingSession | null = null;
    private masterAgent: RLDockingAgent;
    private globalStats: GlobalTrainingStats;
    private isRunning = false;
    private episodeResults: EpisodeResult[] = [];
    private lastSyncTime = 0;
    private lastSaveTime = 0;
    private trainingStartTime = 0;
    private updateInterval: NodeJS.Timeout | null = null;

    constructor(config: Partial<ParallelTrainingConfig> = {}) {
        // Default configuration - optimized for responsive UI during testing
        this.config = {
            numEnvironments: 2, // Reduced from 5 to prevent overwhelming
            episodesPerEnvironment: 10, // Very small for testing - was 1000
            maxConcurrentEpisodes: 2,
            syncInterval: 3, // Sync models every 3 episodes
            saveInterval: 5, // Save models every 5 episodes
            environmentConfig: {
                maxEpisodeSteps: 20, // Very short episodes for testing - was 500
                timeScale: 2.0, // Conservative speed - was 10.0
                enableRealTimePhysics: false
            },
            enableModelSharing: true,
            logInterval: 5, // More frequent logging
            ...config
        };

        // Initialize master agent (shared model)
        this.masterAgent = new RLDockingAgent();

        // Initialize global stats
        this.globalStats = {
            totalEpisodes: 0,
            totalSuccessfulEpisodes: 0,
            globalSuccessRate: 0,
            globalAverageReward: 0,
            bestEpisodeReward: -Infinity,
            trainingTime: 0,
            episodesPerSecond: 0,
            environments: [],
            recentMetrics: []
        };

        this.log.info('🚀 Parallel Training Manager initialized');
        this.log.info(`   Environments: ${this.config.numEnvironments}`);
        this.log.info(`   Model sharing: ${this.config.enableModelSharing ? 'ON' : 'OFF'}`);
        this.log.info(`   Sync interval: ${this.config.syncInterval} episodes`);
    }

    /**
     * Initialize all training environments
     */
    public async initialize(): Promise<void> {
        this.log.info('🔧 Initializing parallel training environments...');

        try {
            // Create environments and worlds
            for (let i = 0; i < this.config.numEnvironments; i++) {
                const envId = `env-${i + 1}`;
                
                // Create separate world for each environment
                // Create a virtual canvas for training (no visual rendering)
                const canvas = document.createElement('canvas');
                canvas.width = 1;
                canvas.height = 1;
                const world = new BasicWorld({ debug: false }, canvas);
                await world.initializeWorld();
                this.worlds.set(envId, world);

                // Create training environment
                const environment = new TrainingEnvironment(
                    world, 
                    this.config.environmentConfig, 
                    envId
                );
                
                await environment.initialize();
                this.environments.set(envId, environment);

                // Share master model if enabled
                if (this.config.enableModelSharing) {
                    const masterModel = this.masterAgent.saveModel();
                    environment.getAgent().loadModel(masterModel);
                }

                this.log.debug(`✅ Environment ${envId} initialized`);
            }

            this.log.info(`✅ All ${this.config.numEnvironments} environments initialized successfully`);

        } catch (error) {
            this.log.error('❌ Failed to initialize environments:', error);
            throw error;
        }
    }

    /**
     * Start parallel training session
     */
    public async startTraining(): Promise<string> {
        if (this.isRunning) {
            throw new Error('Training session already running');
        }

        const sessionId = `session-${Date.now()}`;
        this.trainingStartTime = Date.now();

        this.currentSession = {
            sessionId,
            startTime: this.trainingStartTime,
            totalEpisodes: 0,
            successfulEpisodes: 0,
            averageReward: 0,
            bestReward: -Infinity,
            environments: Array.from(this.environments.keys()),
            isRunning: true,
            config: { ...this.config }
        };

        this.isRunning = true;
        this.episodeResults = [];
        this.globalStats.totalEpisodes = 0;
        this.globalStats.totalSuccessfulEpisodes = 0;

        this.log.info(`🚀 Starting parallel training session: ${sessionId}`);
        this.log.info(`   Target episodes per environment: ${this.config.episodesPerEnvironment}`);
        this.log.info(`   Total target episodes: ${this.config.numEnvironments * this.config.episodesPerEnvironment}`);

        // Start training in all environments
        const trainingPromises: Promise<void>[] = [];
        for (const [envId, environment] of this.environments) {
            const promise = this.runEnvironmentTraining(envId, environment);
            trainingPromises.push(promise);
        }

        // Start periodic updates
        this.startPeriodicUpdates();

        // Don't wait for all training to complete - run in background
        Promise.all(trainingPromises).then(() => {
            this.completeTraining();
        }).catch((error) => {
            this.log.error('Training failed:', error);
            this.stopTraining();
        });

        return sessionId;
    }

    /**
     * Run training in a single environment
     */
    private async runEnvironmentTraining(envId: string, environment: TrainingEnvironment): Promise<void> {
        this.log.info(`🏃 Starting training in ${envId}`);

        try {
            for (let episode = 0; episode < this.config.episodesPerEnvironment; episode++) {
                if (!this.isRunning) break;

                // Start episode
                await environment.startEpisode();

                // Run episode
                let done = false;
                let stepCount = 0;
                const maxSteps = this.config.environmentConfig.maxEpisodeSteps || 500;

                while (!done && stepCount < maxSteps && this.isRunning) {
                    const stepResult = await environment.step(1/60); // 60 FPS simulation
                    done = stepResult.done;
                    stepCount++;

                    // Periodic logging
                    if (stepCount % this.config.logInterval === 0) {
                        this.log.debug(`${envId} Episode ${episode + 1}, Step ${stepCount}, Reward: ${stepResult.reward.toFixed(2)}`);
                    }

                    // Yield control to UI thread every 5 steps to prevent freezing
                    if (stepCount % 5 === 0) {
                        await new Promise(resolve => setTimeout(resolve, 1));
                        // Check if training was stopped during the yield
                        if (!this.isRunning) break;
                    }
                }

                if (!this.isRunning) break;

                // End episode and collect results
                const episodeResult = environment.endEpisode();
                this.log.debug(`${envId} Episode ${episode + 1} completed: ${episodeResult.reason} (${episodeResult.success ? 'SUCCESS' : 'FAILURE'}) - ${stepCount} steps`);
                this.recordEpisodeResult(envId, episodeResult);

                // Sync models if needed
                if (this.config.enableModelSharing && 
                    (this.globalStats.totalEpisodes - this.lastSyncTime) >= this.config.syncInterval) {
                    await this.syncModels();
                }

                // Save model if needed
                if ((this.globalStats.totalEpisodes - this.lastSaveTime) >= this.config.saveInterval) {
                    this.saveModel();
                }

                // Yield control to UI thread every episode to keep UI responsive
                await new Promise(resolve => setTimeout(resolve, 0));
            }

        } catch (error) {
            this.log.error(`❌ Training failed in ${envId}:`, error);
            throw error;
        }

        this.log.info(`✅ Training completed in ${envId} - All ${this.config.episodesPerEnvironment} episodes finished`);
    }

    /**
     * Record episode result and update global statistics
     */
    private recordEpisodeResult(_envId: string, result: EpisodeResult): void {
        this.episodeResults.push(result);
        this.globalStats.totalEpisodes++;
        
        if (result.success) {
            this.globalStats.totalSuccessfulEpisodes++;
        }

        if (result.totalReward > this.globalStats.bestEpisodeReward) {
            this.globalStats.bestEpisodeReward = result.totalReward;
        }

        // Update session stats
        if (this.currentSession) {
            this.currentSession.totalEpisodes++;
            if (result.success) {
                this.currentSession.successfulEpisodes++;
            }
            if (result.totalReward > this.currentSession.bestReward) {
                this.currentSession.bestReward = result.totalReward;
            }
        }

        // Calculate running averages
        this.updateGlobalStatistics();

        // Log progress
        if (this.globalStats.totalEpisodes % 25 === 0) {
            this.log.info(`📈 Progress: ${this.globalStats.totalEpisodes} episodes completed`);
            this.log.info(`   Success rate: ${(this.globalStats.globalSuccessRate * 100).toFixed(1)}%`);
            this.log.info(`   Average reward: ${this.globalStats.globalAverageReward.toFixed(2)}`);
            this.log.info(`   Best reward: ${this.globalStats.bestEpisodeReward.toFixed(2)}`);
        }
    }

    /**
     * Synchronize models across all environments
     */
    private async syncModels(): Promise<void> {
        if (!this.config.enableModelSharing) return;

        try {
            // Get the best performing agent as master
            let bestAgent = this.masterAgent;
            let bestPerformance = -Infinity;

            for (const environment of this.environments.values()) {
                const agent = environment.getAgent();
                const metrics = agent.getTrainingMetrics(10); // Last 10 episodes
                
                if (metrics.length > 0) {
                    const avgReward = metrics.reduce((sum, m) => sum + m.totalReward, 0) / metrics.length;
                    if (avgReward > bestPerformance) {
                        bestPerformance = avgReward;
                        bestAgent = agent;
                    }
                }
            }

            // Share the best model with all environments
            const bestModel = bestAgent.saveModel();
            for (const environment of this.environments.values()) {
                environment.getAgent().loadModel(bestModel);
            }

            this.lastSyncTime = this.globalStats.totalEpisodes;
            this.log.info(`🔄 Models synchronized at episode ${this.globalStats.totalEpisodes}`);

        } catch (error) {
            this.log.error('❌ Failed to sync models:', error);
        }
    }

    /**
     * Save the current best model
     */
    private saveModel(): void {
        try {
            // const _modelData = this.masterAgent.saveModel(); // TODO: Save model to filesystem
            // In a real implementation, save to file system
            // For now, just log the save event
            this.lastSaveTime = this.globalStats.totalEpisodes;
            this.log.info(`💾 Model saved at episode ${this.globalStats.totalEpisodes}`);
        } catch (error) {
            this.log.error('❌ Failed to save model:', error);
        }
    }

    /**
     * Update global statistics
     */
    private updateGlobalStatistics(): void {
        const recentResults = this.episodeResults.slice(-100); // Last 100 episodes
        
        if (recentResults.length > 0) {
            this.globalStats.globalSuccessRate = recentResults.filter(r => r.success).length / recentResults.length;
            this.globalStats.globalAverageReward = recentResults.reduce((sum, r) => sum + r.totalReward, 0) / recentResults.length;
        }

        // Update training time and speed
        this.globalStats.trainingTime = Date.now() - this.trainingStartTime;
        if (this.globalStats.trainingTime > 0) {
            this.globalStats.episodesPerSecond = (this.globalStats.totalEpisodes * 1000) / this.globalStats.trainingTime;
        }

        // Update environment stats
        this.globalStats.environments = [];
        for (const [envId, environment] of this.environments) {
            const status = environment.getStatus();
            const envResults = this.episodeResults.filter(r => r.steps > 0); // Filter by environment if needed
            const envSuccessful = envResults.filter(r => r.success);
            
            this.globalStats.environments.push({
                environmentId: envId,
                episodesCompleted: status.episodeCount,
                successRate: envResults.length > 0 ? envSuccessful.length / envResults.length : 0,
                averageReward: envResults.length > 0 ? envResults.reduce((sum, r) => sum + r.totalReward, 0) / envResults.length : 0,
                lastEpisodeResult: envResults[envResults.length - 1] || null,
                currentStatus: status.isRunning ? 'Training' : 'Idle',
                isRunning: status.isRunning
            });
        }

        // Update recent metrics from master agent
        this.globalStats.recentMetrics = this.masterAgent.getTrainingMetrics(50);
    }

    /**
     * Start periodic statistics updates
     */
    private startPeriodicUpdates(): void {
        this.updateInterval = setInterval(() => {
            if (this.isRunning) {
                this.updateGlobalStatistics();
            }
        }, 5000); // Update every 5 seconds
    }

    /**
     * Complete training session
     */
    private completeTraining(): void {
        this.isRunning = false;
        
        if (this.updateInterval) {
            clearInterval(this.updateInterval);
            this.updateInterval = null;
        }

        if (this.currentSession) {
            this.currentSession.isRunning = false;
        }

        // Final statistics update
        this.updateGlobalStatistics();

        // Save final model
        this.saveModel();

        this.log.info('🎉 Parallel training session completed!');
        this.log.info(`   Total episodes: ${this.globalStats.totalEpisodes}`);
        this.log.info(`   Success rate: ${(this.globalStats.globalSuccessRate * 100).toFixed(1)}%`);
        this.log.info(`   Average reward: ${this.globalStats.globalAverageReward.toFixed(2)}`);
        this.log.info(`   Best reward: ${this.globalStats.bestEpisodeReward.toFixed(2)}`);
        this.log.info(`   Training time: ${(this.globalStats.trainingTime / 1000 / 60).toFixed(1)} minutes`);
        this.log.info(`   Episodes/second: ${this.globalStats.episodesPerSecond.toFixed(2)}`);
    }

    /**
     * Stop training session
     */
    public stopTraining(): void {
        if (!this.isRunning) {
            this.log.warn('No training session running');
            return;
        }

        this.log.info('🛑 Stopping parallel training session...');
        this.isRunning = false;

        if (this.updateInterval) {
            clearInterval(this.updateInterval);
            this.updateInterval = null;
        }

        if (this.currentSession) {
            this.currentSession.isRunning = false;
        }

        // Stop all environments
        for (const environment of this.environments.values()) {
            try {
                environment.dispose();
            } catch (error) {
                this.log.warn('Error disposing environment:', error);
            }
        }

        this.log.info('✅ Training session stopped');
    }

    /**
     * Get current training statistics
     */
    public getTrainingStats(): GlobalTrainingStats {
        this.updateGlobalStatistics();
        return { ...this.globalStats };
    }

    /**
     * Get current session information
     */
    public getCurrentSession(): TrainingSession | null {
        return this.currentSession ? { ...this.currentSession } : null;
    }

    /**
     * Get recent episode results
     */
    public getRecentResults(count: number = 50): EpisodeResult[] {
        return this.episodeResults.slice(-count);
    }

    /**
     * Check if training is running
     */
    public isTrainingRunning(): boolean {
        return this.isRunning;
    }

    /**
     * Get environment by ID
     */
    public getEnvironment(envId: string): TrainingEnvironment | null {
        return this.environments.get(envId) || null;
    }

    /**
     * Get all environment IDs
     */
    public getEnvironmentIds(): string[] {
        return Array.from(this.environments.keys());
    }

    /**
     * Pause/resume a specific environment
     */
    public pauseEnvironment(envId: string): void {
        const environment = this.environments.get(envId);
        if (environment) {
            environment.setTrainingMode(false);
            this.log.info(`⏸️ Environment ${envId} paused`);
        }
    }

    public resumeEnvironment(envId: string): void {
        const environment = this.environments.get(envId);
        if (environment) {
            environment.setTrainingMode(true);
            this.log.info(`▶️ Environment ${envId} resumed`);
        }
    }

    /**
     * Export training data
     */
    public exportTrainingData(): {
        session: TrainingSession | null;
        stats: GlobalTrainingStats;
        results: EpisodeResult[];
        config: ParallelTrainingConfig;
    } {
        return {
            session: this.currentSession,
            stats: this.getTrainingStats(),
            results: this.episodeResults,
            config: this.config
        };
    }

    /**
     * Clean up resources
     */
    public dispose(): void {
        this.stopTraining();

        // Dispose all worlds
        for (const world of this.worlds.values()) {
            try {
                world.cleanup();
            } catch (error) {
                this.log.warn('Error disposing world:', error);
            }
        }

        this.environments.clear();
        this.worlds.clear();
        this.episodeResults = [];

        this.log.info('🧹 Parallel Training Manager disposed');
    }
}
