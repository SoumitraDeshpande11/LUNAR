import * as THREE from 'three';
import { BasicWorld } from '../core/BasicWorld';
import { Spacecraft } from '../core/spacecraft';
import { RLDockingAgent, RLState, RLAction, TrainingMetrics } from '../ai/RLDockingAgent';
import { createLogger } from '../utils/logger';

export interface EnvironmentConfig {
    maxEpisodeSteps: number;
    targetDistance: number;
    initialDistance: number;
    randomizeInitialPosition: boolean;
    enableRealTimePhysics: boolean;
    timeScale: number;
    rewardShaping: {
        successReward: number;
        crashPenalty: number;
        fuelEfficiencyWeight: number;
        distanceRewardWeight: number;
    };
}

export interface EpisodeResult {
    success: boolean;
    steps: number;
    totalReward: number;
    finalDistance: number;
    fuelUsed: number;
    reason: 'success' | 'crash' | 'timeout' | 'fuel_depleted';
    trajectory: {
        position: THREE.Vector3;
        velocity: THREE.Vector3;
        distance: number;
        timestamp: number;
    }[];
}

export interface EnvironmentState {
    episodeCount: number;
    currentStep: number;
    isRunning: boolean;
    chaser: Spacecraft | null;
    target: Spacecraft | null;
    agent: RLDockingAgent;
    lastReward: number;
    cumulativeReward: number;
}

/**
 * Training Environment for RL Docking Agent
 * Provides a controlled physics environment for training spacecraft docking AI
 */
export class TrainingEnvironment {
    private log = createLogger('training:env');
    private world: BasicWorld;
    private config: EnvironmentConfig;
    private state: EnvironmentState;
    private isInitialized = false;
    private trajectory: { position: THREE.Vector3; velocity: THREE.Vector3; distance: number; timestamp: number }[] = [];
    private startTime = 0;
    private initialFuel = 1.0;
    private currentFuel = 1.0;
    private environmentId: string;

    constructor(world: BasicWorld, config: Partial<EnvironmentConfig> = {}, envId = 'main') {
        this.world = world;
        this.environmentId = envId;
        
        // Default configuration
        this.config = {
            maxEpisodeSteps: 1000,
            targetDistance: 1.2, // Connection distance
            initialDistance: 20.0, // Starting distance
            randomizeInitialPosition: true,
            enableRealTimePhysics: false,
            timeScale: 5.0, // Speed up training
            rewardShaping: {
                successReward: 1000,
                crashPenalty: -500,
                fuelEfficiencyWeight: 0.1,
                distanceRewardWeight: 10
            },
            ...config
        };

        // Initialize state
        this.state = {
            episodeCount: 0,
            currentStep: 0,
            isRunning: false,
            chaser: null,
            target: null,
            agent: new RLDockingAgent(),
            lastReward: 0,
            cumulativeReward: 0
        };

        this.log.info(`🏟️ Training Environment [${this.environmentId}] initialized`);
        this.log.info(`   Max steps: ${this.config.maxEpisodeSteps}`);
        this.log.info(`   Time scale: ${this.config.timeScale}x`);
        this.log.info(`   Target distance: ${this.config.targetDistance}m`);
    }

    /**
     * Initialize the training environment
     */
    public async initialize(): Promise<void> {
        if (this.isInitialized) {
            this.log.warn('Environment already initialized');
            return;
        }

        try {
            await this.setupSpacecraft();
            this.isInitialized = true;
            this.log.info('✅ Environment initialized successfully');
        } catch (error) {
            this.log.error('❌ Failed to initialize environment:', error);
            throw error;
        }
    }

    /**
     * Start a new training episode
     */
    public async startEpisode(): Promise<void> {
        if (!this.isInitialized) {
            await this.initialize();
        }

        this.state.episodeCount++;
        this.state.currentStep = 0;
        this.state.isRunning = true;
        this.state.cumulativeReward = 0;
        this.trajectory = [];
        this.startTime = Date.now();
        this.currentFuel = this.initialFuel;

        // Reset spacecraft positions
        await this.resetSpacecraft();
        
        // Start agent episode
        this.state.agent.startEpisode();

        this.log.info(`🚀 Episode ${this.state.episodeCount} started [${this.environmentId}]`);
    }

    /**
     * Step the environment forward one timestep
     */
    public async step(deltaTime: number): Promise<{ 
        state: RLState; 
        reward: number; 
        done: boolean; 
        info: any 
    }> {
        if (!this.state.isRunning || !this.state.chaser || !this.state.target) {
            throw new Error('Environment not running or not properly initialized');
        }

        this.state.currentStep++;
        
        // Get current state
        const currentState = this.getCurrentState();
        
        // Record trajectory
        this.trajectory.push({
            position: currentState.position.clone(),
            velocity: currentState.velocity.clone(),
            distance: currentState.distance,
            timestamp: Date.now() - this.startTime
        });

        // Get action from agent
        const action = this.state.agent.getAction(currentState);
        
        // Apply action to spacecraft
        this.applyAction(action, deltaTime);
        
        // Update physics manually for training
        // Since BasicWorld doesn't expose a public update method,
        // we'll use the physics step directly
        try {
            if (this.config.enableRealTimePhysics) {
                // Use normal physics timestep
                (this.world as any).physics?.step(deltaTime);
            } else {
                // Accelerated training timestep
                const acceleratedDt = deltaTime * this.config.timeScale;
                (this.world as any).physics?.step(acceleratedDt);
            }
            
            // Update spacecraft manually
            const spacecraft = this.world.getSpacecraftList();
            spacecraft.forEach(sc => {
                try {
                    sc.update();
                } catch (error) {
                    this.log.warn(`Error updating spacecraft ${sc.name}:`, error);
                }
            });
            
            // Apply spacecraft controller forces
            spacecraft.forEach(sc => {
                try {
                    sc.spacecraftController?.applyForces(deltaTime);
                } catch (error) {
                    this.log.warn(`Error applying forces to spacecraft ${sc.name}:`, error);
                }
            });
        } catch (error) {
            this.log.error('Error during physics update:', error);
            throw error;
        }

        // Calculate reward
        const reward = this.calculateReward(currentState, action);
        this.state.lastReward = reward;
        this.state.cumulativeReward += reward;

        // Check if episode is done
        const done = this.isEpisodeDone(currentState);
        
        if (done) {
            this.log.debug(`[${this.environmentId}] Episode ending at step ${this.state.currentStep}: distance=${currentState.distance.toFixed(2)}, connected=${currentState.connectionStatus}, fuel=${this.currentFuel.toFixed(2)}`);
        }

        // Get updated state after action
        const nextState = this.getCurrentState();

        return {
            state: nextState,
            reward,
            done,
            info: {
                step: this.state.currentStep,
                fuel: this.currentFuel,
                distance: nextState.distance,
                trajectory_length: this.trajectory.length
            }
        };
    }

    /**
     * End the current episode and return results
     */
    public endEpisode(): EpisodeResult {
        const currentState = this.getCurrentState();
        const success = currentState.connectionStatus;
        const fuelUsed = this.initialFuel - this.currentFuel;
        
        let reason: 'success' | 'crash' | 'timeout' | 'fuel_depleted';
        if (success) {
            reason = 'success';
        } else if (this.currentFuel <= 0) {
            reason = 'fuel_depleted';
        } else if (currentState.distance < 0.1) {
            reason = 'crash';
        } else {
            reason = 'timeout';
        }

        const result: EpisodeResult = {
            success,
            steps: this.state.currentStep,
            totalReward: this.state.cumulativeReward,
            finalDistance: currentState.distance,
            fuelUsed,
            reason,
            trajectory: [...this.trajectory]
        };

        // End agent episode
        this.state.agent.endEpisode(success, currentState.distance, fuelUsed);

        this.state.isRunning = false;

        this.log.info(`📊 Episode ${this.state.episodeCount} ended [${this.environmentId}]:`);
        this.log.info(`   Result: ${reason} (${success ? 'SUCCESS' : 'FAILURE'})`);
        this.log.info(`   Steps: ${result.steps}, Reward: ${result.totalReward.toFixed(2)}`);
        this.log.info(`   Final distance: ${result.finalDistance.toFixed(2)}m, Fuel used: ${(fuelUsed * 100).toFixed(1)}%`);

        return result;
    }

    /**
     * Get current state of the environment for the RL agent
     */
    private getCurrentState(): RLState {
        if (!this.state.chaser || !this.state.target) {
            throw new Error('Spacecraft not initialized');
        }

        const chaserPos = this.state.chaser.getWorldPosition();
        const targetPos = this.state.target.getWorldPosition();
        const chaserVel = this.state.chaser.getWorldVelocity();
        
        const relativePosition = new THREE.Vector3().subVectors(chaserPos, targetPos);
        const distance = relativePosition.length();
        const relativeVelocity = chaserVel.clone(); // Assuming target is stationary
        const relativeVelocityMagnitude = relativeVelocity.length();
        
        // Calculate approach angle (0 = straight approach)
        const approachVector = relativePosition.clone().normalize();
        const velocityVector = relativeVelocity.clone().normalize();
        const approachAngle = Math.acos(Math.max(-1, Math.min(1, -approachVector.dot(velocityVector))));
        
        // Connection status (simple distance check)
        const connectionStatus = distance < this.config.targetDistance && relativeVelocityMagnitude < 0.15;

        return {
            position: relativePosition,
            velocity: relativeVelocity,
            distance,
            fuel: this.currentFuel,
            timeProgress: this.state.currentStep / this.config.maxEpisodeSteps,
            connectionStatus,
            relativeVelocityMagnitude,
            approachAngle,
            lastAction: new THREE.Vector3(0, 0, 0) // Will be set by agent
        };
    }

    /**
     * Apply RL action to the spacecraft
     */
    private applyAction(action: RLAction, deltaTime: number): void {
        if (!this.state.chaser?.spacecraftController) return;

        // Scale thrust based on time acceleration
        const scaledThrust = action.thrust.clone();
        if (!this.config.enableRealTimePhysics) {
            scaledThrust.multiplyScalar(this.config.timeScale);
        }

        // Apply thrust using spacecraft controller
        this.state.chaser.spacecraftController.applyExternalControlVector(scaledThrust);

        // Update fuel consumption
        const fuelConsumption = action.thrust.length() * 0.001 * deltaTime;
        this.currentFuel = Math.max(0, this.currentFuel - fuelConsumption);
    }

    /**
     * Calculate reward for the current state and action
     */
    private calculateReward(state: RLState, action: RLAction): number {
        let reward = 0;
        const config = this.config.rewardShaping;

        // Success reward
        if (state.connectionStatus) {
            reward += config.successReward;
            this.log.debug('🎉 DOCKING SUCCESS - Large reward!');
        }

        // Distance reward (shaped)
        const normalizedDistance = Math.min(state.distance / this.config.initialDistance, 1.0);
        reward += (1.0 - normalizedDistance) * config.distanceRewardWeight;

        // Velocity penalty for dangerous approach
        if (state.distance < 2.0 && state.relativeVelocityMagnitude > 0.3) {
            reward -= 50; // Penalty for fast close approach
        }

        // Fuel efficiency
        const thrustMagnitude = action.thrust.length();
        reward -= thrustMagnitude * config.fuelEfficiencyWeight;

        // Approach angle reward
        if (state.distance < 5.0 && state.approachAngle < 0.3) {
            reward += 5; // Good approach angle
        }

        // Crash penalty
        if (state.distance < 0.1 && !state.connectionStatus) {
            reward += config.crashPenalty;
        }

        // Fuel depletion penalty
        if (this.currentFuel <= 0) {
            reward -= 200;
        }

        // Time penalty (encourage faster completion)
        reward -= 0.5;

        return reward;
    }

    /**
     * Check if the episode should end
     */
    private isEpisodeDone(state: RLState): boolean {
        // Success condition
        if (state.connectionStatus) {
            return true;
        }

        // Failure conditions
        if (this.state.currentStep >= this.config.maxEpisodeSteps) {
            return true; // Timeout
        }

        if (this.currentFuel <= 0) {
            return true; // Fuel depleted
        }

        if (state.distance < 0.1 && !state.connectionStatus) {
            return true; // Crash
        }

        if (state.distance > this.config.initialDistance * 2) {
            return true; // Drifted too far away
        }

        return false;
    }

    /**
     * Setup spacecraft for training
     */
    private async setupSpacecraft(): Promise<void> {
        // Clear existing spacecraft
        const existingSpacecraft = this.world.getSpacecraftList();
        existingSpacecraft.forEach(sc => {
            if (sc !== this.world.getActiveSpacecraft()) {
                this.world.deleteSpacecraft(sc);
            }
        });

        // Create target spacecraft (stationary)
        this.state.target = this.world.addSpacecraft(
            new THREE.Vector3(0, 0, 0),
            1.5, 1.5, 2.5,
            false,
            `Target-${this.environmentId}`
        );

        // Create chaser spacecraft
        const initialPosition = this.getRandomInitialPosition();
        this.state.chaser = this.world.addSpacecraft(
            initialPosition,
            1, 1, 2,
            true,
            `Chaser-${this.environmentId}`
        );

        // Set chaser as active spacecraft
        this.world.setActiveSpacecraft(this.state.chaser);

        this.log.debug(`Spacecraft created: Target at origin, Chaser at ${initialPosition.toArray()}`);
    }

    /**
     * Reset spacecraft positions for new episode
     */
    private async resetSpacecraft(): Promise<void> {
        if (!this.state.chaser || !this.state.target) return;

        // Reset target to origin
        if (this.state.target.objects.rigid) {
            this.state.target.objects.rigid.setPosition(0, 0, 0);
            this.state.target.objects.rigid.setLinearVelocity({ x: 0, y: 0, z: 0 });
            this.state.target.objects.rigid.setAngularVelocity({ x: 0, y: 0.02, z: 0 });
        }

        // Reset chaser to random or fixed position
        const initialPosition = this.getRandomInitialPosition();
        if (this.state.chaser.objects.rigid) {
            this.state.chaser.objects.rigid.setPosition(
                initialPosition.x,
                initialPosition.y,
                initialPosition.z
            );
            this.state.chaser.objects.rigid.setLinearVelocity({ x: 0, y: 0, z: 0 });
            this.state.chaser.objects.rigid.setAngularVelocity({ x: 0, y: 0, z: 0 });
        }

        // Clear any external control
        this.state.chaser.spacecraftController?.clearExternalControl();

        this.log.debug(`Spacecraft reset: Chaser at ${initialPosition.toArray()}`);
    }

    /**
     * Get random initial position for chaser spacecraft
     */
    private getRandomInitialPosition(): THREE.Vector3 {
        if (!this.config.randomizeInitialPosition) {
            return new THREE.Vector3(0, 0, -this.config.initialDistance);
        }

        // Random position on a sphere around the target
        const phi = Math.random() * Math.PI * 2; // Azimuth
        const theta = Math.acos(2 * Math.random() - 1); // Polar angle
        const distance = this.config.initialDistance + (Math.random() - 0.5) * 10;

        return new THREE.Vector3(
            distance * Math.sin(theta) * Math.cos(phi),
            distance * Math.sin(theta) * Math.sin(phi),
            distance * Math.cos(theta)
        );
    }

    /**
     * Get environment status and statistics
     */
    public getStatus(): {
        environmentId: string;
        episodeCount: number;
        currentStep: number;
        isRunning: boolean;
        cumulativeReward: number;
        lastReward: number;
        fuel: number;
        agent: any;
    } {
        return {
            environmentId: this.environmentId,
            episodeCount: this.state.episodeCount,
            currentStep: this.state.currentStep,
            isRunning: this.state.isRunning,
            cumulativeReward: this.state.cumulativeReward,
            lastReward: this.state.lastReward,
            fuel: this.currentFuel,
            agent: this.state.agent.getStatus()
        };
    }

    /**
     * Get the RL agent instance
     */
    public getAgent(): RLDockingAgent {
        return this.state.agent;
    }

    /**
     * Set training mode for the agent
     */
    public setTrainingMode(training: boolean): void {
        this.state.agent.setTrainingMode(training);
        this.log.info(`🎯 Environment [${this.environmentId}] training mode: ${training ? 'ON' : 'OFF'}`);
    }

    /**
     * Get recent training metrics
     */
    public getTrainingMetrics(lastN: number = 100): TrainingMetrics[] {
        return this.state.agent.getTrainingMetrics(lastN);
    }

    /**
     * Clean up environment resources
     */
    public dispose(): void {
        this.state.isRunning = false;
        
        // Clear spacecraft
        if (this.state.chaser) {
            this.state.chaser.spacecraftController?.clearExternalControl();
        }
        
        this.log.info(`🧹 Environment [${this.environmentId}] disposed`);
    }
}
