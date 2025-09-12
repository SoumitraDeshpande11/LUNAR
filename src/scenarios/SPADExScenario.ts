import * as THREE from 'three';
import { BasicWorld } from '../core/BasicWorld';
import { Spacecraft } from '../core/spacecraft';
import { DockingController } from '../controllers/docking/DockingController';
import { createLogger } from '../utils/logger';
import { DockingAI } from '../ai/DockingAI';
import { PythonAIBridge } from '../ai/PythonAIBridge';
import { MutualDockingAlignment } from './MutualDockingAlignment';

export interface SPADExScenarioConfig {
    failureDistance: number; // Distance at which failure occurs (meters)
    driftVelocity: number; // Velocity of drift after failure (m/s)
    driftDirection?: THREE.Vector3; // Optional custom drift direction
    // New sophisticated failure parameters
    enableSophisticatedFailure: boolean; // Use meeting-point failure like SPADEX
    targetSpeed: number; // Speed target moves to meeting point (m/s)
    failureDriftStrength: number; // Strength of target's late drift (m/s)
    failureTriggerDistance: number; // Distance from meeting point to trigger drift
    // Mutual docking parameters
    enableMutualDocking: boolean; // Both satellites move toward each other
    chaserSpeed: number; // Speed of chaser satellite (m/s)
    mutualMeetingDistance: number; // Distance from origin where they meet (m)
}

export class SPADExScenario {
    private log = createLogger('scenario:SPADEx');
    private world: BasicWorld;
    private config: SPADExScenarioConfig;
    private chaser: Spacecraft | null = null;
    private target: Spacecraft | null = null;
    private originalDockingController: DockingController | null = null;
    private failureTriggered: boolean = false;
    private scenarioActive: boolean = false;
    private failureTimer: number = 0;
    private dockingAI: DockingAI | null = null;
    private aiControlActive: boolean = false;
    private pythonAI: PythonAIBridge | null = null;
    private pythonAIActive: boolean = false;
    private lastAICommandTime: number = 0;
    private aiCommandInterval: number = 50; // 50ms = 20Hz AI commands
    // Sophisticated failure scenario state
    private meetingPoint: THREE.Vector3 = new THREE.Vector3();
    private sophisticatedFailureTriggered: boolean = false;
    private targetDriftVelocity: THREE.Vector3 = new THREE.Vector3();
    private targetOriginalVelocity: THREE.Vector3 = new THREE.Vector3();
    // Mutual docking state
    private mutualMeetingPoint: THREE.Vector3 = new THREE.Vector3();
    private chaserOriginalVelocity: THREE.Vector3 = new THREE.Vector3();
    private dockingSuccessful: boolean = false;
    private dockingSuccessTime: number = 0;
    private successMessageShown: boolean = false;
    // Rescue docking scenario state
    private rescueDockingActive: boolean = false;
    private driftPhaseComplete: boolean = false;
    private driftStartTime: number = 0;
    private driftDuration: number = 8.0; // 8 seconds of drifting
    private viableDockingDistance: number = 25.0; // Start AI recovery at 25m
    private initialDriftVelocity: THREE.Vector3 = new THREE.Vector3();
    private cinematicCamera: {
        mode: 'chase' | 'overview' | 'close';
        transitionTime: number;
        currentTime: number;
    } = {
        mode: 'chase',
        transitionTime: 10000, // 10 seconds per view
        currentTime: 0
    };

    constructor(world: BasicWorld, config: SPADExScenarioConfig = {
        failureDistance: 2.0, // Trigger failure when 2m apart (old mode)
        driftVelocity: 0.5, // Drift at 0.5 m/s (old mode)
        // New sophisticated failure defaults
        enableSophisticatedFailure: true, // Enable SPADEX-like meeting point failure
        targetSpeed: 0.15, // Target moves at 0.15 m/s to meeting point
        failureDriftStrength: 0.4, // Target drifts away at 0.4 m/s
        failureTriggerDistance: 2.5, // Trigger when target within 2.5m of meeting point
        // Mutual docking defaults
        enableMutualDocking: true, // Both satellites move toward each other by default
        chaserSpeed: 0.12, // Chaser moves at 0.12 m/s toward meeting point
        mutualMeetingDistance: 0.5, // They meet 0.5m from origin
    }) {
        this.world = world;
        this.config = config;
    }

    /**
     * Start the SPADEx failure simulation
     * This sets up two spacecraft in a docking scenario that will fail
     */
    public async simulate_failure(): Promise<void> {
        this.log.info('Starting SPADEx failure simulation');
        this.scenarioActive = true;
        this.failureTriggered = false;
        this.failureTimer = 0;

        // Clear existing spacecraft
        const existingSpacecraft = this.world.getSpacecraftList();
        existingSpacecraft.forEach(sc => {
            if (sc !== this.world.getActiveSpacecraft()) {
                this.world.deleteSpacecraft(sc);
            }
        });

        // Check if using sophisticated failure scenario
        if (this.config.enableSophisticatedFailure) {
            this.setupSophisticatedFailureScenario();
        } else {
            // Original simple failure scenario
            // Create target spacecraft (representing the space station/target satellite)
            this.target = this.world.addSpacecraft(
                new THREE.Vector3(0, 0, 0), // Stationary at origin
                1.5, 1.5, 2.5, // Larger target
                false,
                'SPADEx Target'
            );

            // Create chaser spacecraft (representing the approaching satellite)
            this.chaser = this.world.addSpacecraft(
                new THREE.Vector3(0, 0, -50), // Start 50m away
                1, 1, 2,
                true, // Show RCS cones for dramatic effect
                'SPADEx Chaser'
            );
        }

        // Set chaser as active spacecraft
        this.world.setActiveSpacecraft(this.chaser);

        // Give the target a slight rotation to make it more realistic
        if (this.target.objects.rigid) {
            this.target.objects.rigid.setAngularVelocity({ x: 0, y: 0.02, z: 0 });
        }

        // Start the docking sequence (only for simple failure mode)
        if (!this.config.enableSophisticatedFailure) {
            await this.startDockingSequence();
        } else {
            // For sophisticated failure, both spacecraft move to meeting point
            this.log.info('🎯 Sophisticated SPADEX failure scenario initialized');
            this.log.info(`   Meeting point: ${this.meetingPoint.toArray()}`);
            this.log.info(`   Both spacecraft moving to rendezvous point`);
            this.log.info(`   Target will drift away when close to meeting point`);
        }
    }

    /**
     * AI-controlled success scenario - FULLY IMPLEMENTED!
     * This uses the DockingAI to successfully dock the spacecraft
     */
    public async simulate_success(): Promise<void> {
        this.log.info('🤖 AI-controlled success simulation - ACTIVE!');
        
        // Initialize the AI
        this.dockingAI = new DockingAI();
        this.aiControlActive = true;
        
        // Set up the same scenario as failure mode
        this.scenarioActive = true;
        this.failureTriggered = false;
        this.failureTimer = 0;

        // Clear existing spacecraft
        const existingSpacecraft = this.world.getSpacecraftList();
        existingSpacecraft.forEach(sc => {
            if (sc !== this.world.getActiveSpacecraft()) {
                this.world.deleteSpacecraft(sc);
            }
        });

        // Create target spacecraft (representing the space station/target satellite)
        this.target = this.world.addSpacecraft(
            new THREE.Vector3(0, 0, 0), // Stationary at origin
            1.5, 1.5, 2.5, // Larger target
            false,
            'SPADEx Target (AI Success)'
        );

        // Create chaser spacecraft (representing the approaching satellite)
        this.chaser = this.world.addSpacecraft(
            new THREE.Vector3(0, 0, -15), // Start 15m away (closer for quicker demo)
            1, 1, 2,
            true, // Show RCS cones 
            'SPADEx Chaser (AI Controlled)'
        );

        // Set chaser as active spacecraft
        this.world.setActiveSpacecraft(this.chaser);

        // Give the target a slight rotation to make it more realistic
        if (this.target.objects.rigid) {
            this.target.objects.rigid.setAngularVelocity({ x: 0, y: 0.02, z: 0 });
        }
        
        // Give the chaser an initial approach velocity
        if (this.chaser.objects.rigid) {
            this.chaser.objects.rigid.setLinearVelocity({ x: 0, y: 0, z: 0.1 });
        }

        // Activate the AI with initial state
        const initialState = {
            position: new THREE.Vector3(0, 0, -15),
            velocity: new THREE.Vector3(0, 0, 0.1),
            distance: 15.0,
            fuel: 1.0,
            timeProgress: 0.0,
            connectionStatus: false
        };
        
        const aiResult = this.dockingAI.activateAI(initialState);
        this.log.info(`🚀 ${aiResult.message}`);
        
        // Don't start normal docking controller - AI will handle everything
        this.log.info('🤖 AI has taken full control of the spacecraft');
        this.log.info('   No failure will occur - AI will successfully dock!');
    }

    /**
     * Python AI-controlled success scenario - YOUR TRAINED AI!
     * This connects to your Python AI agent via WebSocket for real-time control
     */
    public async simulate_python_ai_success(): Promise<void> {
        this.log.info('🐍 Python AI-controlled success simulation - CONNECTING!');
        
        try {
            // Initialize Python AI bridge
            this.pythonAI = new PythonAIBridge();
            await this.pythonAI.connect();
            
            this.pythonAIActive = true;
            this.aiControlActive = false; // Disable JS AI
            
            this.log.info('✅ Connected to Python AI agent!');
            
        } catch (error) {
            this.log.error('❌ Failed to connect to Python AI:', error);
            throw new Error(`Python AI connection failed: ${error}`);
        }
        
        // Set up the same scenario as other modes
        this.scenarioActive = true;
        this.failureTriggered = false;
        this.failureTimer = 0;
        this.lastAICommandTime = 0;

        // Clear existing spacecraft
        const existingSpacecraft = this.world.getSpacecraftList();
        existingSpacecraft.forEach(sc => {
            if (sc !== this.world.getActiveSpacecraft()) {
                this.world.deleteSpacecraft(sc);
            }
        });

        // Create target spacecraft
        this.target = this.world.addSpacecraft(
            new THREE.Vector3(0, 0, 0),
            1.5, 1.5, 2.5,
            false,
            'SPADEx Target (Python AI)'
        );

        // Create chaser spacecraft  
        this.chaser = this.world.addSpacecraft(
            new THREE.Vector3(0, 0, -20), // Start 20m away
            1, 1, 2,
            true,
            'SPADEx Chaser (Python AI)'
        );

        // Set chaser as active spacecraft
        this.world.setActiveSpacecraft(this.chaser);

        // Add slight target rotation and initial approach velocity
        if (this.target.objects.rigid) {
            this.target.objects.rigid.setAngularVelocity({ x: 0, y: 0.02, z: 0 });
        }
        
        if (this.chaser.objects.rigid) {
            this.chaser.objects.rigid.setLinearVelocity({ x: 0, y: 0, z: 0.05 });
        }
        
        // Reset Python AI for new mission
        try {
            await this.pythonAI.resetAI();
        } catch (error) {
            this.log.warn('Failed to reset Python AI (continuing anyway):', error);
        }
        
        this.log.info('🐍 Python AI has taken control - No failure will occur!');
        this.log.info('   Your trained AI will successfully dock the spacecraft!');
    }

    /**
     * Mutual docking success scenario - BOTH SATELLITES MOVE TOWARD EACH OTHER
     * This simulates a realistic dual-satellite rendezvous where both spacecraft 
     * contribute to the docking maneuver, similar to real missions like SpaceX Dragon
     * docking with ISS or Progress/Soyuz docking maneuvers.
     */
    public async simulate_mutual_docking_success(): Promise<void> {
        this.log.info('🤝 MUTUAL DOCKING SUCCESS SIMULATION - BOTH SATELLITES ACTIVE!');
        
        // Check if we should use Python AI or built-in AI
        const usePythonAI = this.config.enableMutualDocking;
        
        if (usePythonAI) {
            try {
                // Initialize Python AI bridge
                this.pythonAI = new PythonAIBridge();
                await this.pythonAI.connect();
                this.pythonAIActive = true;
                this.aiControlActive = false;
                this.log.info('✅ Connected to Python AI for mutual docking!');
            } catch (error) {
                this.log.warn('⚠️ Python AI connection failed, falling back to built-in AI:', error);
                // Fall back to built-in AI
                this.dockingAI = new DockingAI();
                this.aiControlActive = true;
                this.pythonAIActive = false;
            }
        } else {
            // Use built-in AI
            this.dockingAI = new DockingAI();
            this.aiControlActive = true;
            this.pythonAIActive = false;
        }
        
        // Set up mutual docking scenario
        this.scenarioActive = true;
        this.failureTriggered = false;
        this.dockingSuccessful = false;
        this.successMessageShown = false;
        this.failureTimer = 0;
        this.lastAICommandTime = 0;

        // Clear existing spacecraft
        const existingSpacecraft = this.world.getSpacecraftList();
        existingSpacecraft.forEach(sc => {
            if (sc !== this.world.getActiveSpacecraft()) {
                this.world.deleteSpacecraft(sc);
            }
        });

        // Set mutual meeting point (slightly offset from origin for realism)
        this.mutualMeetingPoint.set(
            (Math.random() - 0.5) * this.config.mutualMeetingDistance * 2,
            (Math.random() - 0.5) * this.config.mutualMeetingDistance * 2,
            (Math.random() - 0.5) * this.config.mutualMeetingDistance * 0.5
        );

        // Create target spacecraft on one side of meeting point
        const targetStartDistance = 15 + Math.random() * 10; // 15-25m from meeting point
        const targetDirection = new THREE.Vector3(
            Math.random() - 0.5,
            Math.random() - 0.5,
            Math.random() - 0.5
        ).normalize();
        
        const targetStartPos = this.mutualMeetingPoint.clone().add(
            targetDirection.clone().multiplyScalar(targetStartDistance)
        );
        
        this.target = this.world.addSpacecraft(
            targetStartPos,
            1.5, 1.5, 2.5,
            false,
            'Target Satellite (Moving)'
        );

        // Create chaser spacecraft on opposite side
        const chaserStartDistance = 15 + Math.random() * 10; // 15-25m from meeting point
        const chaserStartPos = this.mutualMeetingPoint.clone().sub(
            targetDirection.clone().multiplyScalar(chaserStartDistance)
        );
        
        this.chaser = this.world.addSpacecraft(
            chaserStartPos,
            1, 1, 2,
            true, // Show RCS cones
            'Chaser Satellite (AI Controlled)'
        );

        // Set chaser as active spacecraft
        this.world.setActiveSpacecraft(this.chaser);

        // Set up initial velocities toward meeting point
        const targetVelocityDirection = this.mutualMeetingPoint.clone().sub(targetStartPos).normalize();
        const chaserVelocityDirection = this.mutualMeetingPoint.clone().sub(chaserStartPos).normalize();
        
        this.targetOriginalVelocity.copy(targetVelocityDirection.multiplyScalar(this.config.targetSpeed));
        this.chaserOriginalVelocity.copy(chaserVelocityDirection.multiplyScalar(this.config.chaserSpeed));

        // Apply initial velocities
        if (this.target.objects.rigid) {
            this.target.objects.rigid.setLinearVelocity({
                x: this.targetOriginalVelocity.x,
                y: this.targetOriginalVelocity.y,
                z: this.targetOriginalVelocity.z
            });
            // Add slight rotation for realism
            this.target.objects.rigid.setAngularVelocity({ x: 0, y: 0.01, z: 0 });
        }
        
        if (this.chaser.objects.rigid) {
            this.chaser.objects.rigid.setLinearVelocity({
                x: this.chaserOriginalVelocity.x,
                y: this.chaserOriginalVelocity.y,
                z: this.chaserOriginalVelocity.z
            });
        }

        // Reset Python AI for new mission if using it
        if (this.pythonAI) {
            try {
                await this.pythonAI.resetAI();
            } catch (error) {
                this.log.warn('Failed to reset Python AI (continuing anyway):', error);
            }
        }

        this.log.info('🤝 MUTUAL DOCKING SCENARIO INITIALIZED:');
        this.log.info(`   Meeting point: [${this.mutualMeetingPoint.x.toFixed(2)}, ${this.mutualMeetingPoint.y.toFixed(2)}, ${this.mutualMeetingPoint.z.toFixed(2)}]`);
        this.log.info(`   Target starts: [${targetStartPos.x.toFixed(1)}, ${targetStartPos.y.toFixed(1)}, ${targetStartPos.z.toFixed(1)}] moving at ${this.config.targetSpeed} m/s`);
        this.log.info(`   Chaser starts: [${chaserStartPos.x.toFixed(1)}, ${chaserStartPos.y.toFixed(1)}, ${chaserStartPos.z.toFixed(1)}] (AI controlled)`);
        this.log.info('   🚀 BOTH SATELLITES WILL MOVE TOWARD EACH OTHER FOR MUTUAL DOCKING!');
    }

    /**
     * RESCUE DOCKING SCENARIO - DRIFT APART, THEN AI RECOVERS
     * This showcases AI capabilities by:
     * 1. Starting both satellites close together
     * 2. Making them drift apart for several seconds
     * 3. Activating AI when they reach viable docking distance
     * 4. AI takes control and brings them back together
     * 5. Successful docking with thruster shutdown and success popup
     */
    public async simulate_rescue_docking_showcase(): Promise<void> {
        this.log.info('🚁 RESCUE DOCKING SHOWCASE - AI RECOVERY DEMONSTRATION!');
        
        try {
            // Initialize Python AI bridge for AI control phase
            this.pythonAI = new PythonAIBridge();
            await this.pythonAI.connect();
            
            // Start in drift phase, AI will activate later
            this.pythonAIActive = false; // Will be enabled after drift
            this.aiControlActive = false;
            this.log.info('✅ Python AI bridge ready for rescue phase!');
        } catch (error) {
            this.log.warn('⚠️ Python AI connection failed, using built-in AI for rescue:', error);
            // Fall back to built-in AI
            this.dockingAI = new DockingAI();
            this.aiControlActive = false; // Will be enabled after drift
            this.pythonAIActive = false;
        }
        
        // Set up rescue docking scenario
        this.scenarioActive = true;
        this.rescueDockingActive = true;
        this.driftPhaseComplete = false;
        this.driftStartTime = 0;
        this.failureTriggered = false;
        this.dockingSuccessful = false;
        this.successMessageShown = false;
        this.failureTimer = 0;
        this.lastAICommandTime = 0;

        // Clear existing spacecraft
        const existingSpacecraft = this.world.getSpacecraftList();
        existingSpacecraft.forEach(sc => {
            if (sc !== this.world.getActiveSpacecraft()) {
                this.world.deleteSpacecraft(sc);
            }
        });

        // Start satellites close together (simulating failed initial docking)
        const startDistance = 3.0; // Start close, like a failed docking attempt
        const angle = Math.random() * Math.PI * 2;
        
        // Create chaser satellite
        const chaserStartPos = new THREE.Vector3(
            startDistance * Math.cos(angle),
            startDistance * Math.sin(angle) * 0.3,
            Math.random() - 0.5
        );
        
        this.chaser = this.world.addSpacecraft(
            chaserStartPos,
            1, 1, 2,
            true, // Show RCS cones
            'Chaser (AI Rescue Control)'
        );

        // Create target satellite on opposite side
        const targetStartPos = new THREE.Vector3(
            -startDistance * Math.cos(angle),
            -startDistance * Math.sin(angle) * 0.3,
            -(Math.random() - 0.5)
        );
        
        this.target = this.world.addSpacecraft(
            targetStartPos,
            1.5, 1.5, 2.5,
            true, // Show RCS cones so we can see it thrusting
            'Target (Actively Drifting)'
        );

        // Set chaser as active spacecraft
        this.world.setActiveSpacecraft(this.chaser);

        // Set initial drift velocities (both satellites drift apart)
        const driftSpeed = 0.8; // Moderate drift speed
        const separationDirection = new THREE.Vector3().subVectors(chaserStartPos, targetStartPos).normalize();
        
        // Add some randomness to drift directions
        const chaserDriftDir = separationDirection.clone().add(new THREE.Vector3(
            (Math.random() - 0.5) * 0.3,
            (Math.random() - 0.5) * 0.3,
            (Math.random() - 0.5) * 0.1
        )).normalize();
        
        const targetDriftDir = separationDirection.clone().multiplyScalar(-1).add(new THREE.Vector3(
            (Math.random() - 0.5) * 0.3,
            (Math.random() - 0.5) * 0.3,
            (Math.random() - 0.5) * 0.1
        )).normalize();
        
        this.initialDriftVelocity.copy(chaserDriftDir.multiplyScalar(driftSpeed));
        this.targetDriftVelocity.copy(targetDriftDir.multiplyScalar(driftSpeed));

        // Apply initial drift velocities
        if (this.chaser.objects.rigid) {
            this.chaser.objects.rigid.setLinearVelocity({
                x: this.initialDriftVelocity.x,
                y: this.initialDriftVelocity.y,
                z: this.initialDriftVelocity.z
            });
            // Add tumbling for realism
            this.chaser.objects.rigid.setAngularVelocity({ 
                x: (Math.random() - 0.5) * 0.1,
                y: (Math.random() - 0.5) * 0.1,
                z: (Math.random() - 0.5) * 0.05
            });
        }
        
        if (this.target.objects.rigid) {
            this.target.objects.rigid.setLinearVelocity({
                x: this.targetDriftVelocity.x,
                y: this.targetDriftVelocity.y,
                z: this.targetDriftVelocity.z
            });
            // Add tumbling for realism
            this.target.objects.rigid.setAngularVelocity({ 
                x: (Math.random() - 0.5) * 0.08,
                y: (Math.random() - 0.5) * 0.08,
                z: (Math.random() - 0.5) * 0.04
            });
        }

        this.log.info('🚁 RESCUE DOCKING SCENARIO INITIALIZED:');
        this.log.info(`   Phase 1: Both satellites drifting apart for ${this.driftDuration} seconds`);
        this.log.info(`   Phase 2: AI takes control when distance reaches ${this.viableDockingDistance}m`);
        this.log.info(`   Phase 3: AI-controlled rescue docking with automatic thruster shutdown`);
        this.log.info('   🚀 WATCH THE AI DEMONSTRATE RESCUE DOCKING CAPABILITIES!');
    }

    private setupSophisticatedFailureScenario(): void {
        // Choose a meeting point near origin but not at origin
        this.meetingPoint.set(
            (Math.random() - 0.5) * 2.0, // -1 to 1 meters
            (Math.random() - 0.5) * 2.0,
            (Math.random() - 0.5) * 1.0  // -0.5 to 0.5 meters
        );
        
        // Create chaser spacecraft on one side
        const chaserStartPos = new THREE.Vector3(
            15 + Math.random() * 10,  // 15-25m away from origin
            (Math.random() - 0.5) * 10, // Random Y spread
            (Math.random() - 0.5) * 5   // Small Z variation
        );
        
        this.chaser = this.world.addSpacecraft(
            chaserStartPos,
            1, 1, 2,
            true,
            'SPADEx Chaser (Sophisticated)'
        );
        
        // Create target spacecraft on opposite side
        const targetDirection = this.meetingPoint.clone().sub(chaserStartPos).normalize();
        const targetDistance = 15 + Math.random() * 10; // 15-25m from meeting point
        const targetStartPos = this.meetingPoint.clone().sub(
            targetDirection.multiplyScalar(targetDistance)
        );
        
        this.target = this.world.addSpacecraft(
            targetStartPos,
            1.5, 1.5, 2.5,
            false,
            'SPADEx Target (Moving to Meeting Point)'
        );
        
        // Set target velocity toward meeting point
        const directionToMeetingPoint = this.meetingPoint.clone().sub(targetStartPos).normalize();
        this.targetOriginalVelocity.copy(directionToMeetingPoint.multiplyScalar(this.config.targetSpeed));
        
        if (this.target.objects.rigid) {
            this.target.objects.rigid.setLinearVelocity({
                x: this.targetOriginalVelocity.x,
                y: this.targetOriginalVelocity.y,
                z: this.targetOriginalVelocity.z
            });
            this.target.objects.rigid.setAngularVelocity({ x: 0, y: 0.02, z: 0 });
        }
    }

    private async startDockingSequence(): Promise<void> {
        if (!this.chaser || !this.target) return;

        // Get the docking controller from the chaser
        this.originalDockingController = this.chaser.dockingController || null;
        
        if (!this.originalDockingController) {
            this.log.error('No docking controller found on chaser spacecraft');
            return;
        }

        // Start automatic docking sequence
        this.originalDockingController.startDocking(this.target, 'front', 'front');
        
        this.log.info('Docking sequence initiated - monitoring for failure trigger');
    }

    /**
     * Update method to be called in the main render loop
     * Monitors docking progress and triggers failure OR handles AI control
     */
    public async update(deltaTime: number): Promise<void> {
        if (!this.scenarioActive || !this.chaser || !this.target) {
            return;
        }

        // Update cinematic camera
        this.updateCinematicCamera(deltaTime);

        // *** RESCUE DOCKING SCENARIO HANDLING (Priority 0) ***
        if (this.rescueDockingActive) {
            this.updateRescueDockingScenario(deltaTime);
            return; // Rescue docking handles everything
        }
        
        // *** CHECK FOR DOCKING SUCCESS FIRST ***
        const dockingSuccess = this.checkDockingSuccess();
        if (dockingSuccess) {
            // Docking successful - no further AI control needed
            this.failureTimer += deltaTime;
            return;
        }
        
        // *** PYTHON AI CONTROL MODE (Priority 1) ***
        if (this.pythonAIActive && this.pythonAI) {
            this.updatePythonAIControl(deltaTime);
            return; // Python AI handles everything
        }
        
        // *** JS AI CONTROL MODE (Priority 2) ***
        if (this.aiControlActive && this.dockingAI) {
            this.updateAIControl(deltaTime);
            return; // JS AI handles everything, skip failure logic
        }

        // *** FAILURE MODE (original or sophisticated) ***
        if (this.config.enableSophisticatedFailure) {
            // Use sophisticated failure scenario logic
            this.updateSophisticatedFailure(deltaTime);
        } else {
            // Original simple failure logic
            if (!this.originalDockingController) {
                return;
            }

            // Check if we should trigger the failure
            if (!this.failureTriggered && this.shouldTriggerFailure()) {
                this.triggerSPADExFailure();
            }

            // If failure has been triggered, apply continuous drift
            if (this.failureTriggered) {
                this.applyFailureDrift(deltaTime);
            }
        }
    }

    /**
     * Update AI control - applies AI thrust commands to spacecraft
     */
    private updateAIControl(deltaTime: number): void {
        if (!this.dockingAI || !this.chaser || !this.target) return;

        // Get current spacecraft state
        const chaserPos = this.chaser.getWorldPosition();
        const targetPos = this.target.getWorldPosition();
        const chaserVel = this.chaser.getWorldVelocity();
        const distance = chaserPos.distanceTo(targetPos);
        
        // Calculate relative position and velocity
        const relativePosition = new THREE.Vector3().subVectors(chaserPos, targetPos);
        const relativeVelocity = chaserVel.clone(); // Assuming target is stationary
        
        // Check for connection (simple distance-based detection)
        const connectionStatus = distance < 1.2 && relativeVelocity.length() < 0.15;
        
        // Get fuel level (assuming full fuel for now)
        const fuel = 1.0;
        const timeProgress = this.failureTimer / 60.0; // Rough time estimate
        
        const spacecraftState = {
            position: relativePosition,
            velocity: relativeVelocity,
            distance,
            fuel,
            timeProgress,
            connectionStatus
        };
        
        // Get AI command
        const aiCommand = this.dockingAI.getControlCommand(spacecraftState);
        
        // Apply thrust to spacecraft
        if (this.chaser.spacecraftController && !aiCommand.missionComplete) {
            // Convert AI thrust to spacecraft control commands
            const thrustForce = aiCommand.thrust.multiplyScalar(0.5); // Scale for spacecraft
            
            // Apply thrust using the spacecraft's thruster system
            if (this.chaser.objects.rigid) {
                const currentVel = this.chaser.objects.rigid.getLinearVelocity();
                this.chaser.objects.rigid.setLinearVelocity({
                    x: currentVel.x + thrustForce.x * deltaTime * 10,
                    y: currentVel.y + thrustForce.y * deltaTime * 10,
                    z: currentVel.z + thrustForce.z * deltaTime * 10
                });
            }
        }
        
        // Log status occasionally
        if (Math.floor(this.failureTimer * 10) % 50 === 0) { // Every 5 seconds
            this.log.info(`🤖 AI Status: ${aiCommand.statusMessage}`);
        }
        
        // Check for mission completion
        if (aiCommand.missionComplete) {
            this.log.info('🎉 AI MISSION COMPLETED SUCCESSFULLY!');
            this.log.info('   ✅ Spacecraft safely docked');
            this.log.info('   ✅ Connection maintained by AI');
            // Keep AI active to maintain position
        }
        
        this.failureTimer += deltaTime;
    }

    /**
     * Check for successful docking and handle success state
     */
    private checkDockingSuccess(): boolean {
        if (!this.chaser || !this.target || this.dockingSuccessful) {
            return this.dockingSuccessful;
        }

        const chaserPos = this.chaser.getWorldPosition();
        const targetPos = this.target.getWorldPosition();
        const chaserVel = this.chaser.getWorldVelocity();
        const targetVel = this.target.getWorldVelocity();
        const relativeVel = new THREE.Vector3().subVectors(chaserVel, targetVel);
        
        const distance = chaserPos.distanceTo(targetPos);
        const relativeSpeed = relativeVel.length();
        
        // Docking success criteria: close proximity + low relative velocity
        const distanceOk = distance < 1.5; // Within 1.5 meters
        const speedOk = relativeSpeed < 0.2; // Relative speed < 0.2 m/s
        const connectionDetected = distance < 1.2; // Physical connection at 1.2m
        
        if (distanceOk && speedOk && connectionDetected) {
            if (!this.dockingSuccessful) {
                this.dockingSuccessful = true;
                this.dockingSuccessTime = this.failureTimer;
                
                // Stop both spacecraft to simulate successful docking lock
                if (this.chaser.objects.rigid) {
                    this.chaser.objects.rigid.setLinearVelocity({ x: 0, y: 0, z: 0 });
                    this.chaser.objects.rigid.setAngularVelocity({ x: 0, y: 0, z: 0 });
                }
                if (this.target.objects.rigid) {
                    this.target.objects.rigid.setLinearVelocity({ x: 0, y: 0, z: 0 });
                    this.target.objects.rigid.setAngularVelocity({ x: 0, y: 0, z: 0 });
                }
                
                // Clear external control
                this.chaser.spacecraftController?.clearExternalControl();
                
                this.log.info('🎉 SUCCESSFUL DOCKING ACHIEVED!');
                this.log.info('   ✅ Both satellites successfully connected');
                this.log.info('   ✅ Thrusters turned off automatically');
                this.log.info(`   ✅ Final distance: ${distance.toFixed(3)}m`);
                this.log.info(`   ✅ Final relative speed: ${relativeSpeed.toFixed(3)}m/s`);
                this.log.info(`   ⏱️ Docking completed in ${this.failureTimer.toFixed(1)} seconds`);
                
                // Show success message
                this.showSuccessMessage();
            }
            return true;
        }
        
        return false;
    }
    
    /**
     * Display success message (can be enhanced with UI integration)
     */
    private showSuccessMessage(): void {
        if (this.successMessageShown) return;
        
        this.successMessageShown = true;
        
        // This could trigger UI notifications, sound effects, etc.
        this.log.info('🌟 MISSION SUCCESS: MUTUAL DOCKING COMPLETE! 🌟');
        this.log.info('   Both spacecraft are now safely connected');
        this.log.info('   All thrusters have been automatically shut down');
        this.log.info('   Orbital mechanics maintain stable relative position');
        
        // Could integrate with UI to show success popup here
        this.updateStatus('🎉 SUCCESSFUL DOCKING - MISSION COMPLETE!', 'info');
    }

    /**
     * Update rescue docking scenario - handles drift phase then AI recovery
     */
    private async updateRescueDockingScenario(deltaTime: number): Promise<void> {
        if (!this.chaser || !this.target) return;
        
        this.failureTimer += deltaTime;
        
        // Check for successful docking first
        const dockingSuccess = this.checkDockingSuccess();
        if (dockingSuccess) {
            this.rescueDockingActive = false;
            return;
        }
        
        const chaserPos = this.chaser.getWorldPosition();
        const targetPos = this.target.getWorldPosition();
        const distance = chaserPos.distanceTo(targetPos);
        
        // Phase 1: Drift phase - satellites drift apart
        if (!this.driftPhaseComplete) {
            if (this.driftStartTime === 0) {
                this.driftStartTime = this.failureTimer;
                this.log.info('🌊 DRIFT PHASE STARTED - Satellites drifting apart...');
            }
            
            const driftElapsed = this.failureTimer - this.driftStartTime;
            
            // Check if drift phase should end (time or distance criteria)
            const timeCondition = driftElapsed >= this.driftDuration;
            const distanceCondition = distance >= this.viableDockingDistance;
            
            if (timeCondition || distanceCondition) {
                this.driftPhaseComplete = true;
                
                // Stop drift motion for both satellites
                if (this.chaser.objects.rigid) {
                    this.chaser.objects.rigid.setLinearVelocity({ x: 0, y: 0, z: 0 });
                    this.chaser.objects.rigid.setAngularVelocity({ x: 0, y: 0, z: 0 });
                }
                if (this.target.objects.rigid) {
                    this.target.objects.rigid.setLinearVelocity({ x: 0, y: 0, z: 0 });
                    this.target.objects.rigid.setAngularVelocity({ x: 0, y: 0, z: 0 });
                }
                
                // Activate AI control
                if (this.pythonAI) {
                    this.pythonAIActive = true;
                    this.log.info('🤖 PYTHON AI RESCUE PHASE ACTIVATED!');
                    this.log.info(`   Distance: ${distance.toFixed(1)}m - Starting AI-controlled recovery`);
                    this.log.info('   🚀 Python AI will control chaser satellite');
                    
                    // Reset AI for new mission
                    try {
                        await this.pythonAI.resetAI();
                        this.log.info('   ✓ Python AI reset successful');
                    } catch (error) {
                        this.log.warn('   ⚠️ Failed to reset Python AI (continuing anyway):', error);
                    }
                } else if (this.dockingAI) {
                    this.aiControlActive = true;
                    this.log.info('🤖 BUILT-IN AI RESCUE PHASE ACTIVATED!');
                    this.log.info('   🚀 Built-in AI will control chaser satellite');
                } else {
                    this.log.warn('⚠️ NO AI FOUND - Using fallback control for chaser');
                    this.log.info('   🔧 Simple control system will move chaser toward target');
                }
                
                // Set target satellite to move toward chaser for mutual approach
                this.startTargetRecoveryMovement();
            } else {
                // Continue drift phase - log periodic updates
                if (Math.floor(driftElapsed * 2) % 10 === 0) { // Every 5 seconds
                    const remaining = this.driftDuration - driftElapsed;
                    this.log.info(`🌊 Drifting... Distance: ${distance.toFixed(1)}m, Time remaining: ${remaining.toFixed(1)}s`);
                }
            }
            return;
        }
        
        // Phase 2: AI Recovery phase - both satellites move toward each other
        if (this.pythonAIActive && this.pythonAI) {
            await this.updatePythonAIControl(deltaTime);
        } else if (this.aiControlActive && this.dockingAI) {
            this.updateAIControl(deltaTime);
        } else {
            // Fallback: Simple chaser control if no AI is active
            this.updateSimpleChaserControl(deltaTime);
        }
        
        // Update target satellite movement during recovery
        this.updateTargetRecoveryMovement(deltaTime);
    }
    
    /**
     * Start target satellite moving back toward chaser for rescue recovery
     * Now includes proper orientation setup for front-to-front rescue docking
     */
    private startTargetRecoveryMovement(): void {
        if (!this.target || !this.chaser) return;
        
        const targetPos = this.target.getWorldPosition();
        const chaserPos = this.chaser.getWorldPosition();
        const distance = targetPos.distanceTo(chaserPos);
        
        // Calculate direction from target to chaser for initial movement
        const recoveryDirection = new THREE.Vector3().subVectors(chaserPos, targetPos).normalize();
        
        // Start with gentle initial velocity - alignment system will take over
        const initialRecoverySpeed = 0.08; // Slower initial speed for rescue
        const initialVelocity = recoveryDirection.multiplyScalar(initialRecoverySpeed);
        
        if (this.target.objects.rigid) {
            this.target.objects.rigid.setLinearVelocity({
                x: initialVelocity.x,
                y: initialVelocity.y,
                z: initialVelocity.z
            });
            
            // Stop any residual rotation from drift phase
            this.target.objects.rigid.setAngularVelocity({ x: 0, y: 0, z: 0 });
        }
        
        this.log.info('🚁 AI RESCUE RECOVERY INITIATED:');
        this.log.info(`   Target satellite starting controlled recovery approach`);
        this.log.info(`   Distance: ${distance.toFixed(1)}m - Enhanced alignment system active`);
        this.log.info('   Both satellites will now align for proper front-to-front rescue docking');
    }
    
    /**
     * Simple chaser control for when AI is not active - WITH ORIENTATION CONTROL
     */
    private updateSimpleChaserControl(deltaTime: number): void {
        if (!this.chaser || !this.target) return;
        
        const chaserPos = this.chaser.getWorldPosition();
        const targetPos = this.target.getWorldPosition();
        const distance = chaserPos.distanceTo(targetPos);
        
        // CRITICAL: Calculate direction from chaser to target
        const approachDirection = new THREE.Vector3().subVectors(targetPos, chaserPos);
        if (approachDirection.lengthSq() > 0.001) {
            approachDirection.normalize();
            
        // PHASE 1: ALIGNMENT FIRST - Check if chaser is properly aligned
        const chaserPortDir = this.chaser.getDockingPortWorldDirection('front');
        let chaserAligned = false;
        let chaserAlignmentAngle = 180;
        
        if (chaserPortDir) {
            const alignmentDot = chaserPortDir.dot(approachDirection);
            chaserAlignmentAngle = Math.acos(Math.max(-1, Math.min(1, alignmentDot))) * 180 / Math.PI;
            chaserAligned = chaserAlignmentAngle < 5.0; // Within 5 degrees
        }
        
        // ALWAYS apply orientation control
        this.alignSpacecraftToDirection(this.chaser, approachDirection, 'front');
        
        // PHASE 2: MOVEMENT - Only move if properly aligned
        if (chaserAligned || distance > 15.0) { // Allow movement if far away OR if aligned
            // Distance-based speed for chaser
            let chaserSpeed = 0.08;
            if (distance < 10.0) chaserSpeed = 0.05;
            if (distance < 5.0) chaserSpeed = 0.03;
            if (distance < 3.0) chaserSpeed = 0.015;
            if (distance < 1.5) chaserSpeed = 0.008; // Very slow final approach
            
            // Reduce speed if not perfectly aligned
            if (!chaserAligned && chaserAlignmentAngle > 15) {
                chaserSpeed *= 0.3; // Much slower if misaligned
            }
            
            const chaserVelocity = approachDirection.multiplyScalar(chaserSpeed);
            
            if (this.chaser.objects.rigid) {
                this.chaser.objects.rigid.setLinearVelocity({
                    x: chaserVelocity.x,
                    y: chaserVelocity.y,
                    z: chaserVelocity.z
                });
            }
            
            // Apply thruster effects for chaser
            if (this.chaser.spacecraftController) {
                const thrusterForce = chaserVelocity.clone().multiplyScalar(0.5);
                this.chaser.spacecraftController.applyExternalControlVector(thrusterForce);
            }
        } else {
            // ALIGNMENT PHASE: Stop movement, focus on rotation
            if (this.chaser.objects.rigid) {
                this.chaser.objects.rigid.setLinearVelocity({ x: 0, y: 0, z: 0 });
            }
            this.chaser.spacecraftController?.clearExternalControl();
        }
            
            if (Math.floor(this.failureTimer * 2) % 10 === 0) {
                this.log.info(`🔧 FALLBACK CONTROL: Chaser oriented and moving at ${chaserSpeed.toFixed(3)}m/s`);
            }
        }
    }

    /**
     * Align spacecraft to point its docking port in a specific direction
     * ENHANCED for PRECISE docking port alignment
     */
    private alignSpacecraftToDirection(spacecraft: Spacecraft, targetDirection: THREE.Vector3, portId: 'front' | 'back'): void {
        if (!spacecraft.objects.rigid) return;
        
        // Get current docking port direction
        const currentPortDir = spacecraft.getDockingPortWorldDirection(portId);
        if (!currentPortDir) return;
        
        // Calculate how much we need to rotate
        const targetDir = targetDirection.clone().normalize();
        const currentDir = currentPortDir.clone().normalize();
        
        // Calculate the rotation needed using cross product and dot product
        const rotationAxis = new THREE.Vector3().crossVectors(currentDir, targetDir);
        const rotationAngle = Math.acos(Math.max(-1, Math.min(1, currentDir.dot(targetDir))));
        const angleInDegrees = rotationAngle * 180 / Math.PI;
        
        // MUCH MORE AGGRESSIVE ALIGNMENT - tighter threshold and stronger control
        if (angleInDegrees > 2.0) { // Much tighter: 2 degrees threshold
            
            if (rotationAxis.lengthSq() > 0.001) {
                rotationAxis.normalize();
                
                // STRONGER proportional control for precise alignment
                const maxAngularSpeed = 1.5; // Increased from 0.8 rad/s
                let angularSpeed;
                
                if (angleInDegrees > 45) {
                    // Large misalignment: fast correction
                    angularSpeed = maxAngularSpeed;
                } else if (angleInDegrees > 15) {
                    // Medium misalignment: moderate correction
                    angularSpeed = rotationAngle * 3.0; // Increased gain
                } else {
                    // Fine alignment: precise correction
                    angularSpeed = rotationAngle * 5.0; // High precision gain
                }
                
                angularSpeed = Math.min(angularSpeed, maxAngularSpeed);
                const angularVelocity = rotationAxis.multiplyScalar(angularSpeed);
                
                spacecraft.objects.rigid.setAngularVelocity({
                    x: angularVelocity.x,
                    y: angularVelocity.y,
                    z: angularVelocity.z
                });
                
                // Log alignment status for debugging
                if (Math.floor(Date.now() / 2000) % 3 === 0) { // Every 6 seconds
                    this.log.info(`   🎯 ALIGNING ${spacecraft.name || 'Satellite'}: ${angleInDegrees.toFixed(1)}° off target`);
                }
            }
        } else {
            // Perfect alignment achieved - stop rotation
            spacecraft.objects.rigid.setAngularVelocity({ x: 0, y: 0, z: 0 });
        }
    }

    /**
     * Update target satellite movement during AI rescue recovery phase
     * Simple direct control that works with existing AI system
     */
    private updateTargetRecoveryMovement(deltaTime: number): void {
        if (!this.target || !this.chaser) return;
        
        const targetPos = this.target.getWorldPosition();
        const chaserPos = this.chaser.getWorldPosition();
        const distance = targetPos.distanceTo(chaserPos);
        
        // FRONT-TO-FRONT APPROACH: Target should point toward chaser, then move to meeting point
        const meetingPoint = new THREE.Vector3().addVectors(targetPos, chaserPos).multiplyScalar(0.5);
        
        // PHASE 1: TARGET ALIGNMENT FIRST - Check if target is properly aligned
        const targetToChaser = new THREE.Vector3().subVectors(chaserPos, targetPos);
        let targetAligned = false;
        let targetAlignmentAngle = 180;
        
        if (targetToChaser.lengthSq() > 0.001) {
            targetToChaser.normalize();
            
            // Check target back port alignment
            const targetPortDir = this.target.getDockingPortWorldDirection('back');
            if (targetPortDir) {
                const alignmentDot = targetPortDir.dot(targetToChaser);
                targetAlignmentAngle = Math.acos(Math.max(-1, Math.min(1, alignmentDot))) * 180 / Math.PI;
                targetAligned = targetAlignmentAngle < 5.0; // Within 5 degrees
            }
            
            // ALWAYS apply orientation control for target
            // Point target's BACK docking port toward chaser
            this.alignSpacecraftToDirection(this.target, targetToChaser, 'back');
        }
        
        // Calculate direction from target to meeting point for movement
        const recoveryDirection = new THREE.Vector3().subVectors(meetingPoint, targetPos);
        if (recoveryDirection.lengthSq() > 0.001) {
            recoveryDirection.normalize();
        } else {
            return; // Too close to calculate direction
        }
        
        // PHASE 2: TARGET MOVEMENT - Only move if properly aligned
        if (targetAligned || distance > 12.0) { // Allow movement if far away OR if aligned
            // Distance-based speed control for target satellite
            let targetSpeed = 0.08; // Reduced base speed
            if (distance < 12.0) targetSpeed = 0.06;
            if (distance < 8.0) targetSpeed = 0.04;
            if (distance < 5.0) targetSpeed = 0.025;
            if (distance < 3.0) targetSpeed = 0.015;
            if (distance < 2.0) targetSpeed = 0.008; // Minimal movement for final docking
            
            // Reduce speed if not perfectly aligned
            if (!targetAligned && targetAlignmentAngle > 15) {
                targetSpeed *= 0.2; // Much slower if misaligned
            }
            
            // Apply velocity directly to target satellite
            const targetVelocity = recoveryDirection.multiplyScalar(targetSpeed);
            
            if (this.target.objects.rigid) {
                this.target.objects.rigid.setLinearVelocity({
                    x: targetVelocity.x,
                    y: targetVelocity.y,
                    z: targetVelocity.z
                });
                
                // Apply thruster effects for visual feedback
                if (this.target.spacecraftController) {
                    const thrusterForce = targetVelocity.clone().multiplyScalar(0.1);
                    this.target.spacecraftController.applyExternalControlVector(
                        new THREE.Vector3(thrusterForce.x, thrusterForce.y, thrusterForce.z)
                    );
                }
            }
        } else {
            // TARGET ALIGNMENT PHASE: Stop movement, focus on rotation
            if (this.target.objects.rigid) {
                this.target.objects.rigid.setLinearVelocity({ x: 0, y: 0, z: 0 });
            }
            this.target.spacecraftController?.clearExternalControl();
        }
        
        // PRECISE PORT-TO-PORT DOCKING DETECTION
        const chaserVel = this.chaser.getWorldVelocity();
        const targetVel = this.target.getWorldVelocity();
        const relativeVel = new THREE.Vector3().subVectors(chaserVel, targetVel);
        const relativeSpeed = relativeVel.length();
        
        // Get docking port positions for precise distance measurement
        const chaserPortPos = this.chaser.getDockingPortWorldPosition('front');
        const targetPortPos = this.target.getDockingPortWorldPosition('back');
        
        let portToPortDistance = distance; // Fallback
        if (chaserPortPos && targetPortPos) {
            portToPortDistance = chaserPortPos.distanceTo(targetPortPos);
        }
        
        // Check port alignment for precise docking
        const chaserPortDir = this.chaser.getDockingPortWorldDirection('front');
        const targetPortDir = this.target.getDockingPortWorldDirection('back');
        let portsAligned = false;
        
        if (chaserPortDir && targetPortDir) {
            // Check if ports are pointing toward each other (opposite directions)
            const alignmentDot = chaserPortDir.dot(targetPortDir.clone().negate());
            const alignmentAngle = Math.acos(Math.max(-1, Math.min(1, alignmentDot))) * 180 / Math.PI;
            portsAligned = alignmentAngle < 15; // Within 15 degrees
        }
        
        // PRECISE DOCKING SUCCESS CRITERIA
        const distanceOk = portToPortDistance < 1.2; // Closer tolerance for port-to-port
        const speedOk = relativeSpeed < 0.1; // Slower relative speed
        const alignmentOk = portsAligned;
        
        if (distanceOk && speedOk && alignmentOk) {
            this.log.info('🎉 AI RESCUE DOCKING SUCCESS - PRECISE PORT-TO-PORT ALIGNMENT!');
            this.log.info('   ✓ Both satellites successfully recovered from drift');
            this.log.info(`   ✓ Port-to-port distance: ${portToPortDistance.toFixed(3)}m`);
            this.log.info(`   ✓ Relative speed: ${relativeSpeed.toFixed(3)}m/s`);
            this.log.info(`   ✓ Docking ports properly aligned: ${portsAligned ? 'YES' : 'NO'}`);
            this.log.info('   🚀 THRUSTERS AUTOMATICALLY SHUT DOWN');
            
            // COMPLETE THRUSTER SHUTDOWN
            if (this.chaser.objects.rigid) {
                this.chaser.objects.rigid.setLinearVelocity({ x: 0, y: 0, z: 0 });
                this.chaser.objects.rigid.setAngularVelocity({ x: 0, y: 0, z: 0 });
            }
            if (this.target.objects.rigid) {
                this.target.objects.rigid.setLinearVelocity({ x: 0, y: 0, z: 0 });
                this.target.objects.rigid.setAngularVelocity({ x: 0, y: 0, z: 0 });
            }
            
            // Clear ALL external control and AI control
            this.chaser.spacecraftController?.clearExternalControl();
            this.target.spacecraftController?.clearExternalControl();
            this.pythonAIActive = false;
            this.aiControlActive = false;
            
            // Mark rescue docking as complete
            this.rescueDockingActive = false;
            this.dockingSuccessful = true;
            
            // Show prominent success message
            this.showRescueDockingSuccess(portToPortDistance, relativeSpeed);
        }
        
        // Log status updates for debugging
        if (Math.floor(this.failureTimer * 2) % 10 === 0) { // Every 5 seconds
            // Check FRONT-TO-BACK port alignment status
            const chaserPortDir = this.chaser.getDockingPortWorldDirection('front');
            const targetPortDir = this.target.getDockingPortWorldDirection('back');
            let alignmentStatus = 'Unknown';
            let portDistance = distance;
            
            // Get precise port-to-port distance
            const chaserPortPos = this.chaser.getDockingPortWorldPosition('front');
            const targetPortPos = this.target.getDockingPortWorldPosition('back');
            if (chaserPortPos && targetPortPos) {
                portDistance = chaserPortPos.distanceTo(targetPortPos);
            }
            
            if (chaserPortDir && targetPortDir) {
                // Check front-to-back alignment (chaser front to target back)
                const alignmentDot = chaserPortDir.dot(targetPortDir.clone().negate());
                const alignmentAngle = Math.acos(Math.max(-1, Math.min(1, alignmentDot))) * 180 / Math.PI;
                alignmentStatus = alignmentAngle < 15 ? 'ALIGNED' : `${alignmentAngle.toFixed(1)}° off`;
            }
            
            this.log.info(`🚁 AI RESCUE DOCKING: Port-to-Port ${portDistance.toFixed(2)}m, Target Speed: ${targetSpeed.toFixed(3)}m/s`);
            this.log.info(`   Relative Speed: ${relativeSpeed.toFixed(3)}m/s, FRONT-TO-BACK Alignment: ${alignmentStatus}`);
            this.log.info('   Chaser FRONT port approaching Target BACK port');
        }
    }

    /**
     * Show prominent success message for rescue docking
     */
    private showRescueDockingSuccess(portDistance: number, relativeSpeed: number): void {
        this.log.info('');
        this.log.info('🎆='.repeat(25));
        this.log.info('      🎉 AI RESCUE DOCKING MISSION SUCCESS! 🎉');
        this.log.info('🎆='.repeat(25));
        this.log.info('');
        this.log.info('   🚁 RESCUE OPERATION COMPLETED SUCCESSFULLY');
        this.log.info('   ✓ Both satellites recovered from drift scenario');
        this.log.info('   ✓ AI demonstrated precise docking capabilities');
        this.log.info('   ✓ FRONT-TO-BACK port alignment achieved');
        this.log.info('');
        this.log.info('   📊 FINAL DOCKING METRICS:');
        this.log.info(`      Port-to-Port Distance: ${portDistance.toFixed(3)}m`);
        this.log.info(`      Final Relative Speed: ${relativeSpeed.toFixed(3)}m/s`);
        this.log.info(`      Mission Duration: ${this.failureTimer.toFixed(1)} seconds`);
        this.log.info('');
        this.log.info('   🚀 ALL THRUSTERS AUTOMATICALLY SHUT DOWN');
        this.log.info('   🔒 DOCKING CLAMPS ENGAGED - SATELLITES SECURED');
        this.log.info('   ✨ MISSION STATUS: COMPLETE');
        this.log.info('');
        this.log.info('🎆='.repeat(25));
        this.log.info('');
    }

    /**
     * Update Python AI control - communicates with Python AI server
     */
    private async updatePythonAIControl(deltaTime: number): Promise<void> {
        if (!this.pythonAI || !this.chaser || !this.target) return;
        
        // Throttle AI commands to reduce load (20Hz = 50ms intervals)
        this.lastAICommandTime += deltaTime * 1000; // Convert to ms
        if (this.lastAICommandTime < this.aiCommandInterval) {
            return;
        }
        this.lastAICommandTime = 0;

        try {
            // Get current spacecraft state
            const chaserPos = this.chaser.getWorldPosition();
            const targetPos = this.target.getWorldPosition();
            const chaserVel = this.chaser.getWorldVelocity();
            const distance = chaserPos.distanceTo(targetPos);
            
            // Calculate relative position and velocity
            const relativePosition = new THREE.Vector3().subVectors(chaserPos, targetPos);
            const relativeVelocity = chaserVel.clone(); // Assuming target is stationary
            
            // Check for connection (simple distance-based detection)
            const connectionStatus = distance < 1.2 && relativeVelocity.length() < 0.15;
            
            // Get fuel level (assuming full for demo)
            const fuel = 1.0;
            const timestamp = Date.now();
            
            // Calculate alignment information for Python AI
            const approachDirection = new THREE.Vector3().subVectors(targetPos, chaserPos).normalize();
            const chaserPortDir = this.chaser.getDockingPortWorldDirection('front');
            const targetPortDir = this.target.getDockingPortWorldDirection('back');
            
            let chaserAlignmentAngle = 180;
            let portToPortAlignment = 180;
            let portToPortDistance = distance;
            
            if (chaserPortDir) {
                const alignmentDot = chaserPortDir.dot(approachDirection);
                chaserAlignmentAngle = Math.acos(Math.max(-1, Math.min(1, alignmentDot))) * 180 / Math.PI;
            }
            
            if (chaserPortDir && targetPortDir) {
                const alignmentDot = chaserPortDir.dot(targetPortDir.clone().negate());
                portToPortAlignment = Math.acos(Math.max(-1, Math.min(1, alignmentDot))) * 180 / Math.PI;
            }
            
            // Get precise port-to-port distance
            const chaserPortPos = this.chaser.getDockingPortWorldPosition('front');
            const targetPortPos = this.target.getDockingPortWorldPosition('back');
            if (chaserPortPos && targetPortPos) {
                portToPortDistance = chaserPortPos.distanceTo(targetPortPos);
            }
            
            // Enhanced state object for Python AI with ALIGNMENT information
            const state = {
                position: PythonAIBridge.vectorToArray(relativePosition),
                velocity: PythonAIBridge.vectorToArray(relativeVelocity), 
                distance,
                fuel,
                connected: connectionStatus,
                timestamp,
                // Enhanced mutual docking information
                chaser: {
                    position: PythonAIBridge.vectorToArray(chaserPos),
                    velocity: PythonAIBridge.vectorToArray(chaserVel),
                    absolute_position: PythonAIBridge.vectorToArray(chaserPos)
                },
                target: {
                    position: PythonAIBridge.vectorToArray(targetPos),
                    velocity: PythonAIBridge.vectorToArray(this.target.getWorldVelocity()),
                    is_moving: this.target.getWorldVelocity().length() > 0.01
                },
                // NEW: ALIGNMENT INFORMATION for precise docking
                alignment: {
                    chaser_to_target_angle: chaserAlignmentAngle,        // How well chaser points at target
                    port_to_port_angle: portToPortAlignment,             // How well ports align
                    port_to_port_distance: portToPortDistance,           // Precise port distance
                    approach_direction: PythonAIBridge.vectorToArray(approachDirection),
                    alignment_required: 'front_to_back',                 // Chaser front to target back
                    alignment_status: chaserAlignmentAngle < 10 ? 'good' : chaserAlignmentAngle < 30 ? 'fair' : 'poor'
                },
                scenario: {
                    type: this.rescueDockingActive ? 'rescue_docking' : 'mutual_docking',
                    meeting_point: this.config.enableMutualDocking ? PythonAIBridge.vectorToArray(this.mutualMeetingPoint) : null,
                    both_moving: this.config.enableMutualDocking || this.rescueDockingActive
                }
            };
            
            // Get AI command from Python
            const aiResponse = await this.pythonAI.getControlCommand(state);
            
            // ENHANCED PYTHON AI + ALIGNMENT INTEGRATION
            if (this.chaser.spacecraftController && !aiResponse.mission_complete) {
                const thrustVector = new THREE.Vector3(
                    aiResponse.thrust[0],
                    aiResponse.thrust[1], 
                    aiResponse.thrust[2]
                );
                
                // CRITICAL: Add precise orientation control alongside Python AI control
                const approachDirection = new THREE.Vector3().subVectors(targetPos, chaserPos);
                if (approachDirection.lengthSq() > 0.001) {
                    approachDirection.normalize();
                    
                    // Check chaser alignment with target
                    const chaserPortDir = this.chaser.getDockingPortWorldDirection('front');
                    let chaserAligned = false;
                    let alignmentAngle = 180;
                    
                    if (chaserPortDir) {
                        const alignmentDot = chaserPortDir.dot(approachDirection);
                        alignmentAngle = Math.acos(Math.max(-1, Math.min(1, alignmentDot))) * 180 / Math.PI;
                        chaserAligned = alignmentAngle < 8.0; // Within 8 degrees for AI
                    }
                    
                    // Apply precise orientation control alongside AI thrust
                    if (!chaserAligned) {
                        this.alignSpacecraftToDirection(this.chaser, approachDirection, 'front');
                        // Reduce AI thrust when misaligned to prioritize orientation
                        if (alignmentAngle > 20) {
                            thrustVector.multiplyScalar(0.3); // Reduce AI thrust significantly
                        } else if (alignmentAngle > 10) {
                            thrustVector.multiplyScalar(0.6); // Reduce AI thrust moderately
                        }
                    }
                }
                
                // Apply the (possibly modified) Python AI thrust
                this.chaser.spacecraftController.applyExternalControlVector(thrustVector);
                
            } else if (aiResponse.mission_complete) {
                // Clear any external control when mission is complete
                this.chaser.spacecraftController?.clearExternalControl();
            }
            
            // Log status occasionally with alignment info
            if (Math.floor(this.failureTimer * 4) % 20 === 0) { // Every 5 seconds
                const alignmentStatus = chaserAlignmentAngle < 8 ? 'ALIGNED' : `${chaserAlignmentAngle.toFixed(1)}° off`;
                this.log.info(`🐍 Python AI + Alignment: ${aiResponse.status}`);
                this.log.info(`   Port-to-Port: ${portToPortDistance.toFixed(2)}m, Chaser Alignment: ${alignmentStatus}`);
                
                if (aiResponse.debug) {
                    const debug = aiResponse.debug;
                    this.log.debug(`   AI Distance: ${debug.distance.toFixed(2)}m, Speed: ${debug.speed.toFixed(3)}m/s`);
                    this.log.debug(`   Connected: ${debug.connected}, Enhanced Alignment: Active`);
                }
            }
            
            // Check for mission completion
            if (aiResponse.mission_complete) {
                this.log.info('🎉 PYTHON AI MISSION COMPLETED SUCCESSFULLY!');
                this.log.info('   ✅ Your trained AI successfully docked the spacecraft');
                this.log.info('   ✅ Connection maintained by Python AI');
                // Keep Python AI active to maintain position
            }
            
        } catch (error) {
            this.log.error('⚠️ Python AI command failed:', error);
            
            // Fallback to no thrust on error
            this.chaser.spacecraftController?.clearExternalControl();
            
            // If connection is lost, try to reconnect
            if ((error as Error).message.includes('not connected')) {
                this.log.warn('🔄 Python AI disconnected, attempting reconnect...');
                try {
                    await this.pythonAI.connect();
                } catch (reconnectError) {
                    this.log.error('❌ Python AI reconnection failed:', reconnectError);
                }
            }
        }
        
        this.failureTimer += deltaTime;
    }

    /**
     * Update sophisticated failure scenario - handles meeting-point failure logic
     */
    private updateSophisticatedFailure(deltaTime: number): void {
        if (!this.target || !this.chaser) return;

        const targetPos = new THREE.Vector3()
            .setFromMatrixPosition(this.target.objects.container.matrixWorld);
        const chaserPos = new THREE.Vector3()
            .setFromMatrixPosition(this.chaser.objects.container.matrixWorld);

        // Calculate distances to meeting point
        const targetDistanceToMeeting = targetPos.distanceTo(this.meetingPoint);
        const chaserDistanceToMeeting = chaserPos.distanceTo(this.meetingPoint);

        // Check if target is within trigger distance and hasn't failed yet
        if (!this.sophisticatedFailureTriggered && 
            targetDistanceToMeeting <= this.config.triggerDistance) {
            
            this.sophisticatedFailureTriggered = true;
            this.log.warn('⚠️ SPADEX-style failure triggered!');
            this.log.warn(`   Target was ${targetDistanceToMeeting.toFixed(2)}m from meeting point`);
            
            // Create random drift velocity
            this.targetDriftVelocity.set(
                (Math.random() - 0.5) * this.config.driftStrength * 2,
                (Math.random() - 0.5) * this.config.driftStrength * 2,
                (Math.random() - 0.5) * this.config.driftStrength * 2
            );
            
            this.log.warn(`   Target now drifting at [${this.targetDriftVelocity.x.toFixed(2)}, ` +
                         `${this.targetDriftVelocity.y.toFixed(2)}, ` +
                         `${this.targetDriftVelocity.z.toFixed(2)}] m/s`);
            
            // Apply drift velocity to target
            if (this.target.objects.rigid) {
                this.target.objects.rigid.setLinearVelocity({
                    x: this.targetDriftVelocity.x,
                    y: this.targetDriftVelocity.y,
                    z: this.targetDriftVelocity.z
                });
                
                // Add some random angular velocity for realism
                const angularVel = {
                    x: (Math.random() - 0.5) * 0.1,
                    y: (Math.random() - 0.5) * 0.1,
                    z: (Math.random() - 0.5) * 0.1
                };
                this.target.objects.rigid.setAngularVelocity(angularVel);
            }
            
            // Mark scenario as failed for training purposes
            this.failureTriggered = true;
            
            // Update status display
            this.updateStatus(
                '⚠️ MISSION FAILURE: Target spacecraft drifted away from rendezvous point',
                'error'
            );
            
            // Notify observers
            this.notifyObservers('failure_triggered', {
                type: 'sophisticated_failure',
                targetDistance: targetDistanceToMeeting,
                chaserDistance: chaserDistanceToMeeting,
                driftVelocity: this.targetDriftVelocity.clone()
            });
        }
        
        // Log periodic updates for monitoring
        if (this.isActive() && Math.floor(Date.now() / 5000) !== Math.floor((Date.now() - deltaTime * 1000) / 5000)) {
            this.log.info(`📊 Sophisticated failure status:`);
            this.log.info(`   Target distance to meeting: ${targetDistanceToMeeting.toFixed(2)}m`);
            this.log.info(`   Chaser distance to meeting: ${chaserDistanceToMeeting.toFixed(2)}m`);
            this.log.info(`   Failure triggered: ${this.sophisticatedFailureTriggered}`);
        }
        
        this.failureTimer += deltaTime;
    }

    private shouldTriggerFailure(): boolean {
        if (!this.chaser || !this.target || !this.originalDockingController) return false;

        // Check if we're in the final docking phase
        const phase = this.originalDockingController.getDockingPhase();
        if (phase !== 'dock') return false;

        // Check distance between spacecraft
        const range = this.originalDockingController.getRange();
        if (range === null) return false;

        // Trigger failure when very close (simulating the SPADEx scenario)
        return range <= this.config.failureDistance;
    }

    private triggerSPADExFailure(): void {
        if (!this.chaser || !this.target || !this.originalDockingController) return;

        this.log.warn('SPADEx failure triggered! Spacecraft drifting apart...');
        this.failureTriggered = true;

        // Cancel the docking operation
        this.originalDockingController.cancelDocking();

        // Disable autopilot to prevent it from trying to correct
        const autopilot = this.chaser.spacecraftController?.autopilot;
        if (autopilot) {
            autopilot.resetAllModes();
            autopilot.setEnabled(false);
        }

        // Apply initial separation impulse
        this.applySeparationImpulse();

        // Switch to close-up camera for dramatic effect
        this.cinematicCamera.mode = 'close';
        this.cinematicCamera.currentTime = 0;
    }

    private applySeparationImpulse(): void {
        if (!this.chaser || !this.target) return;

        // Calculate separation direction (away from target)
        const chaserPos = this.chaser.getWorldPosition();
        const targetPos = this.target.getWorldPosition();
        const separationDir = new THREE.Vector3().subVectors(chaserPos, targetPos).normalize();

        // Apply custom drift direction if specified
        if (this.config.driftDirection) {
            separationDir.copy(this.config.driftDirection).normalize();
        }

        // Add some random component to make it look more realistic
        const randomOffset = new THREE.Vector3(
            (Math.random() - 0.5) * 0.3,
            (Math.random() - 0.5) * 0.3,
            (Math.random() - 0.5) * 0.3
        );
        separationDir.add(randomOffset).normalize();

        // Apply impulse to both spacecraft (Newton's third law)
        const impulseStrength = this.config.driftVelocity * 0.5; // Split between both craft
        
        if (this.chaser.objects.rigid) {
            const chaserImpulse = separationDir.clone().multiplyScalar(impulseStrength);
            this.chaser.objects.rigid.setLinearVelocity({ x: chaserImpulse.x, y: chaserImpulse.y, z: chaserImpulse.z });
            
            // Add slight rotation for realism
            const angularVel = {
                x: (Math.random() - 0.5) * 0.1,
                y: (Math.random() - 0.5) * 0.1,
                z: (Math.random() - 0.5) * 0.1
            };
            this.chaser.objects.rigid.setAngularVelocity(angularVel);
        }

        if (this.target.objects.rigid) {
            const targetImpulse = separationDir.clone().multiplyScalar(-impulseStrength);
            this.target.objects.rigid.setLinearVelocity({ x: targetImpulse.x, y: targetImpulse.y, z: targetImpulse.z });
        }
    }

    private applyFailureDrift(deltaTime: number): void {
        this.failureTimer += deltaTime;

        // Continue applying drift forces to simulate loss of control
        if (this.failureTimer < 30) { // Apply for 30 seconds
            const driftForce = this.config.driftVelocity * 0.1; // Gentle continuous force
            
            if (this.chaser?.objects.rigid) {
                const currentVel = this.chaser.getWorldVelocity();
                if (currentVel.length() < this.config.driftVelocity * 2) { // Don't let it get too fast
                    const chaserPos = this.chaser.getWorldPosition();
                    const targetPos = this.target?.getWorldPosition() || new THREE.Vector3();
                    const driftDir = new THREE.Vector3().subVectors(chaserPos, targetPos).normalize();
                    
                    const force = driftDir.multiplyScalar(driftForce);
                    // Apply force using physics engine interface
                    const currentLinVel = this.chaser.objects.rigid.getLinearVelocity();
                    this.chaser.objects.rigid.setLinearVelocity({
                        x: currentLinVel.x + force.x * 0.01,
                        y: currentLinVel.y + force.y * 0.01,
                        z: currentLinVel.z + force.z * 0.01
                    });
                }
            }
        }
    }

    private updateCinematicCamera(deltaTime: number): void {
        this.cinematicCamera.currentTime += deltaTime * 1000; // Convert to milliseconds

        // Switch camera modes for cinematic effect
        if (this.cinematicCamera.currentTime >= this.cinematicCamera.transitionTime) {
            this.cinematicCamera.currentTime = 0;
            
            switch (this.cinematicCamera.mode) {
                case 'chase':
                    this.cinematicCamera.mode = 'overview';
                    break;
                case 'overview':
                    this.cinematicCamera.mode = 'close';
                    break;
                case 'close':
                    this.cinematicCamera.mode = 'chase';
                    break;
            }
            
            this.applyCameraMode();
        }
    }

    private applyCameraMode(): void {
        if (!this.chaser || !this.world.camera) return;

        const camera = this.world.camera.camera;
        const chaserPos = this.chaser.getWorldPosition();
        const targetPos = this.target?.getWorldPosition() || new THREE.Vector3();

        switch (this.cinematicCamera.mode) {
            case 'chase':
                // Follow behind the chaser
                const chaseOffset = new THREE.Vector3(0, 2, 5);
                const chasePos = chaserPos.clone().add(chaseOffset);
                camera.position.copy(chasePos);
                camera.lookAt(chaserPos);
                break;

            case 'overview':
                // Wide shot showing both spacecraft
                const midpoint = new THREE.Vector3().addVectors(chaserPos, targetPos).multiplyScalar(0.5);
                const distance = chaserPos.distanceTo(targetPos);
                const overviewPos = midpoint.clone().add(new THREE.Vector3(0, distance * 0.8, distance * 0.8));
                camera.position.copy(overviewPos);
                camera.lookAt(midpoint);
                break;

            case 'close':
                // Close-up of the docking ports
                const closeOffset = new THREE.Vector3(0, 0.5, 1);
                const closePos = chaserPos.clone().add(closeOffset);
                camera.position.copy(closePos);
                camera.lookAt(targetPos);
                break;
        }
    }

    /**
     * Get current scenario status for UI display
     */
    public getStatus(): {
        active: boolean;
        phase: string;
        failureTriggered: boolean;
        distance: number | null;
        timeToFailure: number | null;
    } {
        // *** SUCCESS STATUS (Highest Priority) ***
        if (this.dockingSuccessful) {
            const chaserPos = this.chaser?.getWorldPosition() || new THREE.Vector3();
            const targetPos = this.target?.getWorldPosition() || new THREE.Vector3();
            const distance = chaserPos.distanceTo(targetPos);
            
            const successMessage = this.rescueDockingActive ? 
                '🌟 AI RESCUE DOCKING SUCCESSFUL!' : 
                '🌟 SUCCESSFUL DOCKING - MISSION COMPLETE!';
            
            return {
                active: this.scenarioActive,
                phase: successMessage,
                failureTriggered: false,
                distance,
                timeToFailure: null,
                success: true,
                completionTime: this.dockingSuccessTime,
                rescue_scenario: this.rescueDockingActive
            };
        }
        
        // *** RESCUE DOCKING STATUS (Priority 1) ***
        if (this.rescueDockingActive && this.chaser && this.target) {
            const chaserPos = this.chaser.getWorldPosition();
            const targetPos = this.target.getWorldPosition();
            const distance = chaserPos.distanceTo(targetPos);
            
            let phase: string;
            if (!this.driftPhaseComplete) {
                const driftElapsed = this.failureTimer - this.driftStartTime;
                const remaining = Math.max(0, this.driftDuration - driftElapsed);
                phase = `🌊 DRIFT PHASE - Separating (${remaining.toFixed(1)}s remaining)`;
            } else if (this.pythonAIActive || this.aiControlActive) {
                phase = '🚁 AI RESCUE PHASE - Bringing satellites together';
            } else {
                phase = '🚁 RESCUE DOCKING STANDBY';
            }
            
            return {
                active: this.scenarioActive,
                phase,
                failureTriggered: false,
                distance,
                timeToFailure: null,
                rescue_scenario: true,
                drift_complete: this.driftPhaseComplete,
                ai_active: this.pythonAIActive || this.aiControlActive
            };
        }
        
        // *** PYTHON AI CONTROL MODE STATUS (Priority 1) ***
        if (this.pythonAIActive && this.pythonAI && this.chaser && this.target) {
            const chaserPos = this.chaser.getWorldPosition();
            const targetPos = this.target.getWorldPosition();
            const distance = chaserPos.distanceTo(targetPos);
            const bridgeStatus = this.pythonAI.getConnectionStatus();
            const lastResponse = bridgeStatus.lastResponse;
            
            // Check if this is mutual docking scenario
            const isMutual = this.config.enableMutualDocking;
            const targetVelocity = this.target.getWorldVelocity().length();
            
            let phase: string;
            if (!bridgeStatus.connected) {
                phase = bridgeStatus.connecting ? '🔄 Connecting to Python AI...' : '❌ Python AI Disconnected';
            } else if (lastResponse?.mission_complete) {
                phase = '🎉 PYTHON AI DOCKING COMPLETE!';
            } else if (lastResponse?.docked) {
                phase = '🎉 PYTHON AI DOCKED!';
            } else {
                const mutualInfo = isMutual ? ` (Both Moving: Target ${targetVelocity.toFixed(2)}m/s)` : '';
                phase = `🐍 PYTHON AI CONTROLLING SPACECRAFT${mutualInfo}`;
            }
            
            return {
                active: this.scenarioActive,
                phase,
                failureTriggered: false, // Python AI prevents failure
                distance,
                timeToFailure: null, // Python AI doesn't fail
                mutual_docking: isMutual,
                target_moving: targetVelocity > 0.01
            };
        }
        
        // *** JS AI CONTROL MODE STATUS (Priority 2) ***
        if (this.aiControlActive && this.dockingAI && this.chaser && this.target) {
            const chaserPos = this.chaser.getWorldPosition();
            const targetPos = this.target.getWorldPosition();
            const distance = chaserPos.distanceTo(targetPos);
            const aiStatus = this.dockingAI.getMissionStatus();
            
            let phase: string;
            if (aiStatus.docked) {
                phase = '🎉 AI DOCKING COMPLETE!';
            } else if (aiStatus.aiActive) {
                phase = '🤖 AI CONTROLLING SPACECRAFT';
            } else {
                phase = 'AI INITIALIZING';
            }
            
            return {
                active: this.scenarioActive,
                phase,
                failureTriggered: false, // AI prevents failure
                distance,
                timeToFailure: null // AI doesn't fail
            };
        }
        
        // *** FAILURE MODE STATUS (original or sophisticated logic) ***
        if (this.config.enableSophisticatedFailure && this.chaser && this.target) {
            // Sophisticated failure scenario status
            const chaserPos = this.chaser.getWorldPosition();
            const targetPos = this.target.getWorldPosition();
            const distance = chaserPos.distanceTo(targetPos);
            const targetDistanceToMeeting = targetPos.distanceTo(this.meetingPoint);
            
            let phase: string;
            if (this.sophisticatedFailureTriggered) {
                phase = 'SOPHISTICATED FAILURE - TARGET DRIFTING';
            } else {
                phase = `RENDEZVOUS APPROACH - TARGET ${targetDistanceToMeeting.toFixed(1)}m FROM MEETING POINT`;
            }
            
            let timeToFailure: number | null = null;
            if (!this.sophisticatedFailureTriggered && targetDistanceToMeeting > this.config.triggerDistance) {
                // Estimate time until trigger based on target's approach speed
                const targetVel = this.target.getWorldVelocity();
                const approachSpeed = targetVel.length();
                if (approachSpeed > 0) {
                    timeToFailure = (targetDistanceToMeeting - this.config.triggerDistance) / approachSpeed;
                }
            }
            
            return {
                active: this.scenarioActive,
                phase,
                failureTriggered: this.failureTriggered,
                distance,
                timeToFailure
            };
        } else {
            // Original simple failure scenario status
            const range = this.originalDockingController?.getRange() || null;
            const phase = this.originalDockingController?.getDockingPhase() || 'idle';
            
            let timeToFailure: number | null = null;
            if (!this.failureTriggered && range !== null && range > this.config.failureDistance) {
                // Rough estimate based on closing speed
                const closingSpeed = this.originalDockingController?.getClosingSpeed() || 0;
                if (closingSpeed > 0) {
                    timeToFailure = (range - this.config.failureDistance) / closingSpeed;
                }
            }

            return {
                active: this.scenarioActive,
                phase: this.failureTriggered ? 'FAILURE - DRIFTING APART' : phase.toUpperCase(),
                failureTriggered: this.failureTriggered,
                distance: range,
                timeToFailure
            };
        }
    }

    /**
     * Check if scenario is currently active
     */
    private isActive(): boolean {
        return this.scenarioActive;
    }

    /**
     * Update status display (stub - should integrate with UI framework)
     */
    private updateStatus(message: string, type: 'info' | 'warn' | 'error'): void {
        // This would integrate with your UI framework to display status messages
        // For now, just log it
        switch (type) {
            case 'error':
                this.log.error(message);
                break;
            case 'warn':
                this.log.warn(message);
                break;
            default:
                this.log.info(message);
        }
    }

    /**
     * Notify observers of scenario events (stub - should integrate with event system)
     */
    private notifyObservers(eventType: string, data: any): void {
        // This would integrate with your event system to notify observers
        // For now, just log the event
        this.log.info(`📡 Event: ${eventType}`, data);
    }

    /**
     * Stop the scenario and clean up
     */
    public stop(): void {
        this.log.info('Stopping SPADEx scenario');
        this.scenarioActive = false;
        this.failureTriggered = false;
        this.failureTimer = 0;
        this.aiControlActive = false;
        this.pythonAIActive = false;
        
        // Reset sophisticated failure variables
        this.sophisticatedFailureTriggered = false;
        this.meetingPoint.set(0, 0, 0);
        this.targetDriftVelocity.set(0, 0, 0);
        this.targetOriginalVelocity.set(0, 0, 0);
        
        // Reset rescue docking variables
        this.rescueDockingActive = false;
        this.driftPhaseComplete = false;
        this.driftStartTime = 0;
        this.initialDriftVelocity.set(0, 0, 0);
        
        // Reset JS AI
        if (this.dockingAI) {
            this.dockingAI.resetMission();
            this.dockingAI = null;
        }
        
        // Disconnect Python AI
        if (this.pythonAI) {
            this.pythonAI.disconnect();
            this.pythonAI = null;
        }
        
        // Clear external control
        if (this.chaser?.spacecraftController) {
            this.chaser.spacecraftController.clearExternalControl();
        }
        
        // Re-enable autopilot if it was disabled
        if (this.chaser?.spacecraftController?.autopilot) {
            this.chaser.spacecraftController.autopilot.setEnabled(true);
        }
    }

    /**
     * Reset scenario to initial state
     */
    public reset(): void {
        this.stop();
        this.aiControlActive = false;
        this.pythonAIActive = false;
        this.dockingAI = null;
        this.pythonAI = null;
        // Could restart the scenario here if needed
    }
}
