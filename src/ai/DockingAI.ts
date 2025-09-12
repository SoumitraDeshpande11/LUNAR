/**
 * 🤖 SPACECRAFT DOCKING AI - JavaScript/TypeScript Implementation
 * 
 * This is the browser-compatible version of the Python AI from final_ai_solution.py
 * It provides intelligent spacecraft docking control with success detection and 
 * stable connection maintenance.
 */

import * as THREE from 'three';
import { createLogger } from '../utils/logger';

interface SpacecraftState {
    position: THREE.Vector3;
    velocity: THREE.Vector3;
    distance: number;
    fuel: number;
    timeProgress: number;
    connectionStatus: boolean;
}

interface AICommand {
    thrust: THREE.Vector3;
    success: boolean;
    statusMessage: string;
    missionComplete: boolean;
    connectionStable?: boolean;
    error?: boolean;
}

export class DockingAI {
    private log = createLogger('ai:DockingAI');
    
    // AI state
    private aiActive: boolean = false;
    private dockedSuccessfully: boolean = false;
    private connectionConfirmed: boolean = false;
    private framesSinceDocking: number = 0;
    
    // Docking criteria
    private readonly SUCCESS_DISTANCE = 1.5; // meters
    private readonly SUCCESS_VELOCITY = 0.12; // m/s
    // private readonly MIN_CONNECTION_FRAMES = 10; // frames to confirm stable docking (reserved for future use)
    
    // AI control gains (tuned for stability)
    private readonly LONG_RANGE_DISTANCE = 8.0;
    private readonly MID_RANGE_DISTANCE = 2.5;
    
    constructor() {
        this.log.info('🤖 Docking AI initialized');
        this.log.info(`   Success criteria: distance < ${this.SUCCESS_DISTANCE}m, speed < ${this.SUCCESS_VELOCITY}m/s`);
    }

    /**
     * Activate the AI when "AI Success" button is clicked
     */
    public activateAI(initialState: SpacecraftState): { aiStatus: string; message: string; thrustActive: boolean } {
        this.log.info('🚀 AI SUCCESS BUTTON ACTIVATED!');
        this.log.info(`   Starting distance: ${initialState.distance.toFixed(2)}m`);
        this.log.info('   AI will dock and maintain stable connection');
        
        // Reset AI state
        this.aiActive = true;
        this.dockedSuccessfully = false;
        this.connectionConfirmed = false;
        this.framesSinceDocking = 0;
        
        return {
            aiStatus: 'ACTIVE',
            message: '🤖 AI taking control - Will dock successfully',
            thrustActive: true
        };
    }

    /**
     * Get AI control command (called every frame)
     */
    public getControlCommand(state: SpacecraftState): AICommand {
        if (!this.aiActive) {
            return {
                thrust: new THREE.Vector3(0, 0, 0),
                success: false,
                statusMessage: 'AI inactive',
                missionComplete: false
            };
        }

        const distance = state.distance;
        const speed = state.velocity.length();
        
        // *** CRITICAL: DOCKING SUCCESS DETECTION ***
        const dockingCriteria = {
            closeEnough: distance < this.SUCCESS_DISTANCE,
            slowEnough: speed < this.SUCCESS_VELOCITY,
            connected: state.connectionStatus
        };
        
        // Check if we should transition to DOCKED state
        if (dockingCriteria.closeEnough && dockingCriteria.slowEnough && dockingCriteria.connected && !this.dockedSuccessfully) {
            this.connectionConfirmed = true;
            this.dockedSuccessfully = true;
            this.framesSinceDocking = 0;
            
            this.log.info('\n🎉 DOCKING SUCCESS DETECTED!');
            this.log.info('   ✅ Distance OK');
            this.log.info('   ✅ Speed OK'); 
            this.log.info('   ✅ Connection established');
            this.log.info('   🔒 THRUST STOPPED - Maintaining connection');
        }
        
        // *** IF ALREADY DOCKED: STOP THRUST AND MAINTAIN CONNECTION ***
        if (this.dockedSuccessfully) {
            this.framesSinceDocking++;
            
            return {
                thrust: new THREE.Vector3(0, 0, 0), // NO THRUST
                success: true,
                statusMessage: `🎉 DOCKING COMPLETE! Connection stable (${this.framesSinceDocking} frames)`,
                missionComplete: true,
                connectionStable: true
            };
        }
        
        // *** STILL APPROACHING: CALCULATE THRUST ***
        try {
            // Enhanced physics control for stability
            const positionControl = state.position.clone().multiplyScalar(-0.04); // Gentle position correction
            const velocityDamping = state.velocity.clone().multiplyScalar(-0.7);  // Strong velocity damping
            const physicsThrust = positionControl.add(velocityDamping);
            
            let thrust: THREE.Vector3;
            let message: string;
            
            // Adaptive control based on distance
            if (distance > this.LONG_RANGE_DISTANCE) {
                // Long range: balanced approach
                thrust = physicsThrust.clone().multiplyScalar(0.6);
                message = `🚀 AI long-range approach: ${distance.toFixed(1)}m`;
            } else if (distance > this.MID_RANGE_DISTANCE) {
                // Medium range: more cautious
                thrust = physicsThrust.clone().multiplyScalar(0.8);
                message = `🎯 AI precision approach: ${distance.toFixed(1)}m`;
            } else {
                // Close range: very gentle
                thrust = physicsThrust.clone().multiplyScalar(0.9 * 0.3); // Extra gentle for final approach
                message = `🔧 AI final docking: ${distance.toFixed(2)}m, ${speed.toFixed(3)}m/s`;
            }
            
            // Safety limits
            const maxThrust = distance > 3.0 ? 0.15 : 0.05;
            thrust.clampLength(0, maxThrust);
            
            // Emergency braking if approaching too fast
            if (distance < 3.0 && speed > 0.3) {
                const brakeThrust = state.velocity.clone().normalize().multiplyScalar(-0.1);
                thrust = brakeThrust;
                message = `⚠️ AI emergency braking: ${speed.toFixed(3)}m/s`;
            }
            
            // Fuel conservation
            if (state.fuel < 0.3) {
                thrust.multiplyScalar(0.5);
                message += ' [Fuel saving]';
            }
            
            // Connection detection feedback
            if (state.connectionStatus && distance < 2.0) {
                message += ' [Connection detected - preparing to dock]';
            }
            
            return {
                thrust,
                success: false,
                statusMessage: message,
                missionComplete: false
            };
            
        } catch (error) {
            this.log.error('AI Control Error:', error);
            return {
                thrust: new THREE.Vector3(0, 0, 0),
                success: false,
                statusMessage: `AI Error: ${error}`,
                missionComplete: false,
                error: true
            };
        }
    }

    /**
     * Reset the AI mission (for new attempt)
     */
    public resetMission(): { status: string } {
        this.aiActive = false;
        this.dockedSuccessfully = false;
        this.connectionConfirmed = false;
        this.framesSinceDocking = 0;
        
        this.log.info('🔄 AI Mission Reset');
        return { status: 'RESET' };
    }

    /**
     * Get current mission status
     */
    public getMissionStatus(): {
        aiActive: boolean;
        docked: boolean;
        connectionConfirmed: boolean;
        framesDocked: number;
    } {
        return {
            aiActive: this.aiActive,
            docked: this.dockedSuccessfully,
            connectionConfirmed: this.connectionConfirmed,
            framesDocked: this.framesSinceDocking
        };
    }

    /**
     * Check if AI is active
     */
    public isActive(): boolean {
        return this.aiActive;
    }

    /**
     * Check if mission is complete
     */
    public isMissionComplete(): boolean {
        return this.dockedSuccessfully;
    }
}
