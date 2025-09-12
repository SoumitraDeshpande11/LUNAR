import * as THREE from 'three';
import { Spacecraft } from '../core/spacecraft';

/**
 * Enhanced Mutual Docking Alignment System
 * Ensures both satellites approach front-to-front instead of getting tangled sideways
 */
export class MutualDockingAlignment {
    
    /**
     * Calculate proper approach vectors for both satellites to ensure front-to-front docking
     */
    public static calculateAlignedApproach(
        chaser: Spacecraft, 
        target: Spacecraft, 
        meetingPoint: THREE.Vector3,
        config: {
            approachDistance: number; // Distance to maintain during approach
            alignmentTolerance: number; // Angular tolerance for alignment (radians)
        }
    ): {
        chaserApproach: {
            position: THREE.Vector3;
            velocity: THREE.Vector3;
            orientation: THREE.Quaternion;
        };
        targetApproach: {
            position: THREE.Vector3;
            velocity: THREE.Vector3;
            orientation: THREE.Quaternion;
        };
        aligned: boolean;
    } {
        
        // Get current positions and docking port information
        const chaserPos = chaser.getWorldPosition();
        const targetPos = target.getWorldPosition();
        
        // Get docking port directions (assuming 'front' ports)
        const chaserPortDir = chaser.getDockingPortWorldDirection('front') || new THREE.Vector3(0, 0, 1);
        const targetPortDir = target.getDockingPortWorldDirection('front') || new THREE.Vector3(0, 0, -1);
        
        // Calculate the axis between the two satellites
        const separationVector = new THREE.Vector3().subVectors(chaserPos, targetPos);
        const distance = separationVector.length();
        const approachAxis = separationVector.normalize();
        
        // CRITICAL FIX: Ensure both satellites align their docking ports along the separation axis
        // Chaser should point its docking port toward target
        const chaserTargetOrientation = this.calculateDockingOrientation(chaser, approachAxis.clone().negate());
        
        // Target should point its docking port toward chaser  
        const targetTargetOrientation = this.calculateDockingOrientation(target, approachAxis.clone());
        
        // Calculate approach positions - both satellites stop at safe distance from meeting point
        const safeDistance = Math.max(config.approachDistance, distance * 0.3); // At least 30% of current separation
        
        const chaserApproachPos = meetingPoint.clone().add(approachAxis.clone().multiplyScalar(safeDistance * 0.5));
        const targetApproachPos = meetingPoint.clone().sub(approachAxis.clone().multiplyScalar(safeDistance * 0.5));
        
        // Calculate approach velocities - gentle convergence
        const chaserApproachVel = new THREE.Vector3().subVectors(chaserApproachPos, chaserPos).normalize().multiplyScalar(0.1);
        const targetApproachVel = new THREE.Vector3().subVectors(targetApproachPos, targetPos).normalize().multiplyScalar(0.1);
        
        // Check if satellites are properly aligned
        const chaserAlignment = Math.abs(chaserPortDir.dot(approachAxis.clone().negate()));
        const targetAlignment = Math.abs(targetPortDir.dot(approachAxis));
        const aligned = chaserAlignment > Math.cos(config.alignmentTolerance) && 
                       targetAlignment > Math.cos(config.alignmentTolerance);
        
        return {
            chaserApproach: {
                position: chaserApproachPos,
                velocity: chaserApproachVel,
                orientation: chaserTargetOrientation
            },
            targetApproach: {
                position: targetApproachPos,
                velocity: targetApproachVel,
                orientation: targetTargetOrientation
            },
            aligned
        };
    }
    
    /**
     * Calculate the proper orientation quaternion to align a spacecraft's docking port with a target direction
     */
    private static calculateDockingOrientation(spacecraft: Spacecraft, targetDirection: THREE.Vector3): THREE.Quaternion {
        // Get current spacecraft orientation
        const currentOrientation = spacecraft.getWorldOrientation();
        
        // Get current docking port direction in world space
        const currentPortDir = spacecraft.getDockingPortWorldDirection('front') || new THREE.Vector3(0, 0, 1);
        
        // Calculate rotation needed to align port with target direction
        const rotationQuat = new THREE.Quaternion().setFromUnitVectors(
            currentPortDir.normalize(), 
            targetDirection.normalize()
        );
        
        // Apply rotation to current orientation
        return new THREE.Quaternion().multiplyQuaternions(rotationQuat, currentOrientation);
    }
    
    /**
     * Enhanced mutual docking update that maintains proper alignment throughout approach
     */
    public static updateMutualDocking(
        chaser: Spacecraft,
        target: Spacecraft,
        meetingPoint: THREE.Vector3,
        deltaTime: number,
        config: {
            maxApproachSpeed: number;
            finalDockingDistance: number;
            alignmentTolerance: number;
            orientationGain: number;
        }
    ): {
        phase: 'align' | 'approach' | 'final_dock' | 'complete';
        status: string;
        shouldStopThrusters: boolean;
    } {
        
        const chaserPos = chaser.getWorldPosition();
        const targetPos = target.getWorldPosition();
        const distance = chaserPos.distanceTo(targetPos);
        
        // Get alignment information
        const alignment = this.calculateAlignedApproach(chaser, target, meetingPoint, {
            approachDistance: Math.max(5.0, distance * 0.4),
            alignmentTolerance: config.alignmentTolerance
        });
        
        // Phase determination
        if (distance < config.finalDockingDistance) {
            // Very close - complete docking
            if (chaser.objects.rigid) {
                chaser.objects.rigid.setLinearVelocity({ x: 0, y: 0, z: 0 });
                chaser.objects.rigid.setAngularVelocity({ x: 0, y: 0, z: 0 });
            }
            if (target.objects.rigid) {
                target.objects.rigid.setLinearVelocity({ x: 0, y: 0, z: 0 });
                target.objects.rigid.setAngularVelocity({ x: 0, y: 0, z: 0 });
            }
            
            return {
                phase: 'complete',
                status: 'Docking complete - thrusters stopped',
                shouldStopThrusters: true
            };
        }
        
        if (!alignment.aligned) {
            // Alignment phase - both satellites orient themselves properly
            this.applyOrientationControl(chaser, alignment.chaserApproach.orientation, config.orientationGain, deltaTime);
            this.applyOrientationControl(target, alignment.targetApproach.orientation, config.orientationGain, deltaTime);
            
            // Stop translational movement during alignment
            if (chaser.objects.rigid) {
                const currentVel = chaser.objects.rigid.getLinearVelocity();
                chaser.objects.rigid.setLinearVelocity({ 
                    x: currentVel.x * 0.9, 
                    y: currentVel.y * 0.9, 
                    z: currentVel.z * 0.9 
                });
            }
            if (target.objects.rigid) {
                const currentVel = target.objects.rigid.getLinearVelocity();
                target.objects.rigid.setLinearVelocity({ 
                    x: currentVel.x * 0.9, 
                    y: currentVel.y * 0.9, 
                    z: currentVel.z * 0.9 
                });
            }
            
            return {
                phase: 'align',
                status: 'Aligning docking ports for front-to-front approach',
                shouldStopThrusters: false
            };
        }
        
        if (distance > config.finalDockingDistance * 2) {
            // Approach phase - move toward each other while maintaining alignment
            this.applyAlignedApproach(chaser, target, alignment, config.maxApproachSpeed, deltaTime);
            
            return {
                phase: 'approach', 
                status: 'Approaching target with proper front-to-front alignment',
                shouldStopThrusters: false
            };
        }
        
        // Final docking phase - very gentle approach
        this.applyFinalDocking(chaser, target, meetingPoint, deltaTime);
        
        return {
            phase: 'final_dock',
            status: 'Final docking approach - gentle contact',
            shouldStopThrusters: false
        };
    }
    
    /**
     * Apply orientation control to align spacecraft with target orientation
     */
    private static applyOrientationControl(spacecraft: Spacecraft, targetOrientation: THREE.Quaternion, gain: number, deltaTime: number): void {
        if (!spacecraft.objects.rigid) return;
        
        const currentOrientation = spacecraft.getWorldOrientation();
        
        // Calculate angular difference
        const deltaQuat = new THREE.Quaternion().multiplyQuaternions(
            targetOrientation,
            currentOrientation.clone().invert()
        );
        
        // Convert to axis-angle for smooth rotation
        const axis = new THREE.Vector3();
        let angle = 0;
        deltaQuat.setFromAxisAngle(axis, angle);
        
        // Apply proportional control
        const angularVelocity = axis.multiplyScalar(angle * gain);
        
        // Limit angular velocity
        const maxAngVel = 0.5; // rad/s
        if (angularVelocity.length() > maxAngVel) {
            angularVelocity.normalize().multiplyScalar(maxAngVel);
        }
        
        spacecraft.objects.rigid.setAngularVelocity({
            x: angularVelocity.x,
            y: angularVelocity.y,
            z: angularVelocity.z
        });
    }
    
    /**
     * Apply aligned approach movement 
     */
    private static applyAlignedApproach(
        chaser: Spacecraft, 
        target: Spacecraft, 
        alignment: any,
        maxSpeed: number,
        deltaTime: number
    ): void {
        
        // Apply velocity control to chaser (AI controlled)
        if (chaser.spacecraftController) {
            const thrustVector = alignment.chaserApproach.velocity.clone().multiplyScalar(0.8);
            chaser.spacecraftController.applyExternalControlVector(thrustVector);
        }
        
        // Apply velocity control to target (controlled movement)
        if (target.objects.rigid) {
            const targetVel = alignment.targetApproach.velocity.clone();
            
            // Limit speed
            if (targetVel.length() > maxSpeed) {
                targetVel.normalize().multiplyScalar(maxSpeed);
            }
            
            target.objects.rigid.setLinearVelocity({
                x: targetVel.x,
                y: targetVel.y,
                z: targetVel.z
            });
        }
    }
    
    /**
     * Apply very gentle final docking approach
     */
    private static applyFinalDocking(chaser: Spacecraft, target: Spacecraft, meetingPoint: THREE.Vector3, deltaTime: number): void {
        const chaserPos = chaser.getWorldPosition();
        const targetPos = target.getWorldPosition();
        
        // Very gentle approach velocities
        const chaserToMeeting = new THREE.Vector3().subVectors(meetingPoint, chaserPos);
        const targetToMeeting = new THREE.Vector3().subVectors(meetingPoint, targetPos);
        
        const finalSpeed = 0.05; // Very slow final approach
        
        // Apply to chaser via AI control
        if (chaser.spacecraftController) {
            const chaserThrust = chaserToMeeting.normalize().multiplyScalar(finalSpeed);
            chaser.spacecraftController.applyExternalControlVector(chaserThrust);
        }
        
        // Apply to target via direct control
        if (target.objects.rigid) {
            const targetVel = targetToMeeting.normalize().multiplyScalar(finalSpeed);
            target.objects.rigid.setLinearVelocity({
                x: targetVel.x,
                y: targetVel.y,
                z: targetVel.z
            });
        }
    }
}
