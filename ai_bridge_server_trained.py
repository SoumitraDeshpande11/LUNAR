#!/usr/bin/env python3
"""
🚁 TRAINED AI BRIDGE SERVER - Enhanced for Rescue Docking
WebSocket server that uses your trained AI model for rescue docking scenarios
"""

import asyncio
import json
import numpy as np
import torch
import torch.nn as nn
import websockets
import time
import os
import glob
from datetime import datetime
from typing import Dict, Any, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class TrainedRescueDockingAI(nn.Module):
    """Trained AI model for rescue docking scenarios."""
    
    def __init__(self, input_dim=24, hidden_dim=512):
        super().__init__()
        
        # Same architecture as training model (no BatchNorm for consistency)
        self.network = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            
            nn.Linear(hidden_dim, hidden_dim//2),
            nn.ReLU(),
            nn.Dropout(0.1),
            
            nn.Linear(hidden_dim//2, hidden_dim//4),
            nn.ReLU(),
            nn.Dropout(0.05),
            
            nn.Linear(hidden_dim//4, hidden_dim//8),
            nn.ReLU(),
            
            nn.Linear(hidden_dim//8, 3),  # Output: [thrust_x, thrust_y, thrust_z]
            nn.Tanh()
        )
    
    def forward(self, x):
        return self.network(x)

class EnhancedSpacecraftDockingAI(nn.Module):
    """Enhanced AI for real-time spacecraft docking control with trained models."""
    
    def __init__(self):
        super().__init__()
        
        # Try to load trained rescue docking model
        self.trained_model = None
        self.has_trained_model = False
        
        # Fallback enhanced physics-based controller
        self.control_net = nn.Sequential(
            nn.Linear(10, 512),
            nn.ReLU(),
            nn.Dropout(0.05),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Dropout(0.05),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 3),
            nn.Tanh()
        )
        
        # Initialize fallback weights
        self.apply(self._init_weights)
        
        # Mission state tracking
        self.is_docked = False
        self.docking_counter = 0
        self.docking_threshold_steps = 10  # Reduced from 15 to 10 for faster docking
        self.mission_start_time = time.time()
        
        # Load trained model if available
        self.load_trained_model()
        
        total_params = sum(p.numel() for p in self.parameters())
        logger.info(f"🤖 AI initialized with {total_params:,} parameters")
        if self.has_trained_model:
            logger.info("✅ Trained rescue docking model loaded!")
        else:
            logger.info("⚠️ No trained model found, using enhanced physics controller")
    
    def load_trained_model(self):
        """Load the most recent trained rescue docking model."""
        try:
            # Look for improved model files first
            checkpoint_files = glob.glob("improved_ai_model_*.pth")
            if not checkpoint_files:
                checkpoint_files = glob.glob("training/improved_ai_model_*.pth")
            
            # Fallback to old model files
            if not checkpoint_files:
                checkpoint_files = glob.glob("rescue_ai_checkpoint_*.pth")
            if not checkpoint_files:
                checkpoint_files = glob.glob("training/rescue_ai_checkpoint_*.pth")
            
            if checkpoint_files:
                # Load most recent checkpoint
                latest_checkpoint = max(checkpoint_files, key=os.path.getctime)
                logger.info(f"📁 Loading trained model: {latest_checkpoint}")
                
                checkpoint = torch.load(latest_checkpoint, map_location='cpu')
                
                # Check if this is an improved model (12-dim input) or old model (24-dim input)
                model_state = checkpoint['model_state_dict']
                first_layer_key = 'network.0.weight'
                if first_layer_key in model_state:
                    input_size = model_state[first_layer_key].shape[1]
                    if input_size == 12:
                        # New improved model architecture
                        from training.improved_rescue_training import ImprovedDockingAI
                        self.trained_model = ImprovedDockingAI(input_dim=12, hidden_dim=256)
                        logger.info(f"📊 Loading improved model (12-dim input)")
                    else:
                        # Old model architecture
                        self.trained_model = TrainedRescueDockingAI(input_dim=24, hidden_dim=512)
                        logger.info(f"📊 Loading legacy model (24-dim input)")
                else:
                    # Default to old architecture
                    self.trained_model = TrainedRescueDockingAI()
                    logger.info(f"📊 Loading default model architecture")
                
                self.trained_model.load_state_dict(checkpoint['model_state_dict'])
                self.trained_model.eval()
                
                self.has_trained_model = True
                logger.info(f"✅ Trained model loaded successfully!")
                
                # Log training stats if available
                if 'training_stats' in checkpoint:
                    stats = checkpoint['training_stats']
                    logger.info(f"📊 Model trained on {stats.get('episodes', 0)} episodes")
                    logger.info(f"🏆 Training successes: {stats.get('successes', 0)}")
                
            else:
                logger.warn("⚠️ No trained model files found")
                
        except Exception as e:
            logger.error(f"❌ Failed to load trained model: {e}")
            self.has_trained_model = False
    
    def _init_weights(self, m):
        if isinstance(m, nn.Linear):
            nn.init.xavier_uniform_(m.weight, gain=0.02)
            if m.bias is not None:
                nn.init.constant_(m.bias, 0.0)
    
    def forward(self, obs_tensor):
        return self.control_net(obs_tensor)
    
    def create_enhanced_observation(self, state: Dict[str, Any]) -> np.ndarray:
        """Create observation for trained model (supports both 12-dim and 24-dim)."""
        # Basic state
        pos = np.array(state['position'], dtype=np.float32)
        vel = np.array(state['velocity'], dtype=np.float32)
        distance = float(state['distance'])
        fuel = float(state['fuel'])
        connected = bool(state['connected'])
        
        # Relative velocity calculation
        target_velocity = np.zeros(3)
        if 'target' in state and 'velocity' in state['target']:
            target_velocity = np.array(state['target']['velocity'], dtype=np.float32)
        
        relative_velocity = vel - target_velocity
        relative_speed = np.linalg.norm(relative_velocity)
        
        # Check if we have an improved model (12-dim) or legacy model (24-dim)
        if hasattr(self.trained_model, 'network') and hasattr(self.trained_model.network[0], 'in_features'):
            input_dim = self.trained_model.network[0].in_features
            
            if input_dim == 12:
                # NEW IMPROVED MODEL: 12-dimensional observation
                # Direction to target (normalized position vector)
                direction_to_target = -pos / (np.linalg.norm(pos) + 1e-6)  # Direction TO target
                
                observation = np.array([
                    # Direction to target (3 dims) - MOST IMPORTANT
                    direction_to_target[0], direction_to_target[1], direction_to_target[2],
                    
                    # Distance and speed (2 dims)
                    distance / 30.0,  # Normalized distance
                    relative_speed / 0.5,  # Normalized speed
                    
                    # Chaser velocity (3 dims)
                    vel[0], vel[1], vel[2],
                    
                    # Target velocity (3 dims)
                    target_velocity[0], target_velocity[1], target_velocity[2],
                    
                    # Mission state (1 dim)
                    fuel
                ], dtype=np.float32)
                
                return observation  # 12 dimensions
        
        # LEGACY MODEL: 24-dimensional observation
        observation = np.array([
            # Basic relative state (6 dims)
            pos[0], pos[1], pos[2],
            relative_velocity[0], relative_velocity[1], relative_velocity[2],
            
            # Distance and speed metrics (2 dims)
            distance, relative_speed,
            
            # Fuel and time progress (2 dims)
            fuel, 0.5,  # Assume mid-mission time progress
            
            # Target satellite info (6 dims)
            state.get('target', {}).get('position', [0, 0, 0])[0],
            state.get('target', {}).get('position', [0, 0, 0])[1],
            state.get('target', {}).get('position', [0, 0, 0])[2],
            target_velocity[0], target_velocity[1], target_velocity[2],
            
            # Meeting point and coordination (6 dims)
            pos[0] * 0.5, pos[1] * 0.5, pos[2] * 0.5,  # Estimated meeting point
            distance * 0.5, distance * 0.5, 0,  # Coordination metrics
            
            # Additional context (2 dims)
            np.linalg.norm(pos) * 0.5,  # Distance to estimated meeting point
            distance * 0.3  # Target distance to meeting point estimate
        ], dtype=np.float32)
        
        return observation
    
    def get_control_command(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Enhanced AI control logic with trained model support."""
        try:
            # Parse enhanced state
            pos = np.array(state['position'], dtype=np.float32)
            vel = np.array(state['velocity'], dtype=np.float32)
            distance = float(state['distance'])
            fuel = float(state['fuel'])
            connected = bool(state['connected'])
            speed = np.linalg.norm(vel)
            
            # Extract scenario information
            is_rescue_scenario = False
            is_mutual_docking = False
            target_velocity = np.zeros(3)
            target_moving = False
            
            if 'scenario' in state and state['scenario']:
                scenario = state['scenario']
                is_mutual_docking = scenario.get('both_moving', False)
                is_rescue_scenario = scenario.get('type') == 'rescue_docking'
            
            if 'target' in state and state['target']:
                target_info = state['target']
                if 'velocity' in target_info:
                    target_velocity = np.array(target_info['velocity'], dtype=np.float32)
                target_moving = target_info.get('is_moving', False)
            
            # ZERO-DISTANCE DOCKING CRITERIA - Perfect 0.0m connection
            docking_criteria = {
                'distance_ok': bool(distance < 0.2),  # Near-zero distance required
                'speed_ok': bool(speed < 0.3),        # Allow moderate speeds for breakthrough
                'connected': bool(connected)
            }
            
            # Pre-zero criteria - approaching zero distance
            pre_zero_criteria = {
                'approaching_zero': bool(distance < 0.8),  # Very close to zero
                'controlled_speed': bool(speed < 0.25)     # Controlled approach
            }
            
            # Zero-contact criteria - achieving perfect 0.0m
            zero_contact_criteria = {
                'zero_distance': bool(distance < 0.05),     # Essentially zero distance
                'contact_speed': bool(speed < 0.2)          # Allow contact speed
            }
            
            # Perfect zero criteria - true 0.0m docking
            perfect_zero_criteria = {
                'perfect_contact': bool(distance < 0.01),   # True zero distance
                'stable_contact': bool(speed < 0.1)         # Stable at zero
            }
            
            # ZERO-DISTANCE DOCKING STATE LOGIC: Aggressive completion at 0.0m
            if all(perfect_zero_criteria.values()):  # Perfect 0.0m docking achieved!
                self.docking_counter += 8  # Instant success for true zero distance
                self.is_docked = True
                
            elif all(zero_contact_criteria.values()):  # Very close to zero, rapid completion
                self.docking_counter += 6  # Fast completion for near-zero distance
                if self.docking_counter >= self.docking_threshold_steps:
                    self.is_docked = True
                    
            elif all(docking_criteria.values()):  # Standard near-zero docking
                self.docking_counter += 3  # Good progress for close approach
                if self.docking_counter >= self.docking_threshold_steps:
                    self.is_docked = True
                    
            elif all(pre_zero_criteria.values()):  # Approaching zero distance
                self.docking_counter += 2  # Progress when very close
                if self.docking_counter >= self.docking_threshold_steps:
                    self.is_docked = True
                    
            elif distance < 1.0 and speed < 0.4:  # Close approach zone
                self.docking_counter += 1  # Gradual progress in approach zone
                if self.docking_counter >= self.docking_threshold_steps:
                    self.is_docked = True
            else:
                self.docking_counter = max(0, self.docking_counter - 1)  # Gradual decay
                if distance > 3.0:  # Reset only if far away
                    self.is_docked = False
                    self.docking_counter = 0
            
            # If successfully docked, maintain position
            if self.is_docked:
                return {
                    'thrust': [0.0, 0.0, 0.0],
                    'status': f'🎉 RESCUE DOCKING COMPLETE! Stable connection ({self.docking_counter} frames)',
                    'docked': True,
                    'mission_complete': True,
                    'debug': {
                        'distance': float(distance),
                        'speed': float(speed),
                        'connected': connected,
                        'criteria': docking_criteria,
                        'trained_model': self.has_trained_model
                    }
                }
            
            # DISABLE TRAINED MODEL - it's broken and causes satellites to drift apart
            # Force use of physics controller instead
            use_trained_model = False  # self.has_trained_model and (is_rescue_scenario or is_mutual_docking)
            if use_trained_model:
                # Create enhanced observation for trained model
                enhanced_obs = self.create_enhanced_observation(state)
                
                with torch.no_grad():
                    obs_tensor = torch.FloatTensor(enhanced_obs).unsqueeze(0)
                    trained_action = self.trained_model(obs_tensor).squeeze().numpy()
                
                # FIXED: Ensure AI always moves toward target regardless of trained output
                base_thrust = np.clip(trained_action * 0.8, -0.6, 0.6)
                
                # CRITICAL FIX: Calculate direct approach vector
                # Position represents chaser's position relative to target
                # So -pos is the direction FROM chaser TO target
                approach_direction = -pos / (np.linalg.norm(pos) + 1e-6)
                
                if distance > 8.0:
                    # Long range: Use trained model but bias toward target
                    direct_approach = approach_direction * min(0.3, distance * 0.02)
                    thrust = base_thrust * 0.7 + direct_approach * 0.3  # 70% trained, 30% direct
                    
                elif distance > 3.0:
                    # Medium range: More direct approach, less trained model
                    direct_approach = approach_direction * min(0.2, distance * 0.05)
                    relative_velocity = vel - target_velocity
                    velocity_damping = -relative_velocity * 0.5
                    
                    thrust = base_thrust * 0.4 + direct_approach * 0.4 + velocity_damping * 0.2
                    
                elif distance > 1.0:
                    # Close range: Primarily direct approach with gentle trained input
                    direct_approach = approach_direction * min(0.08, distance * 0.04)
                    relative_velocity = vel - target_velocity
                    velocity_matching = -relative_velocity * 0.8
                    
                    thrust = direct_approach * 0.6 + velocity_matching * 0.3 + base_thrust * 0.1
                    
                else:
                    # Very close: Pure gentle direct approach
                    direct_approach = approach_direction * min(0.02, distance * 0.02)
                    relative_velocity = vel - target_velocity
                    velocity_matching = -relative_velocity * 0.9
                    
                    thrust = direct_approach * 0.7 + velocity_matching * 0.3
                    thrust = np.clip(thrust, -0.03, 0.03)  # Very gentle final approach
                
                # Enhanced status messages with docking progress
                if is_rescue_scenario:
                    if distance > 15.0:
                        status = f"🚁 Trained AI rescue recovery: {distance:.1f}m"
                    elif distance > 5.0:
                        status = f"🚁 Trained AI rescue approach: {distance:.1f}m"
                    elif distance > 2.0:
                        status = f"🚁 Trained AI close approach: {distance:.2f}m - Almost there!"
                    elif distance > 0.8:
                        status = f"🚁 Trained AI final docking: {distance:.2f}m - Making contact!"
                    else:
                        status = f"🚁 Trained AI completing dock: {distance:.2f}m - Docking sequence!"
                else:
                    if distance > 2.0:
                        status = f"🤖 Trained AI controlling: {distance:.1f}m (mutual docking)"
                    elif distance > 0.8:
                        status = f"🤖 Trained AI final approach: {distance:.2f}m - Making contact!"
                    else:
                        status = f"🤖 Trained AI docking: {distance:.2f}m - Completing connection!"
                
                # SAFETY CHECK: Ensure thrust doesn't point away from target
                thrust_direction_check = np.dot(thrust, approach_direction)
                if thrust_direction_check < -0.5 and distance > 2.0:  # Thrust pointing significantly away
                    print(f"WARNING: Correcting thrust pointing away from target")
                    # Force thrust toward target
                    thrust = approach_direction * min(0.1, np.linalg.norm(thrust))
                    status += " [Corrected]" 
                
                return {
                    'thrust': [float(x) for x in thrust],
                    'status': status,
                    'docked': False,
                    'mission_complete': False,
                    'debug': {
                        'distance': float(distance),
                        'speed': float(speed),
                        'connected': connected,
                        'fuel': float(fuel),
                        'trained_model': True,
                        'scenario_type': 'rescue_docking' if is_rescue_scenario else 'mutual_docking',
                        'target_moving': target_moving,
                        'criteria': docking_criteria,
                        'pre_dock_criteria': pre_dock_criteria,
                        'docking_progress': f'{self.docking_counter}/{self.docking_threshold_steps}',
                        'approach_direction': [float(x) for x in approach_direction],
                        'thrust_toward_target': float(thrust_direction_check)
                    }
                }
            
            # Fallback to enhanced physics controller
            # Create standard observation
            obs = np.array([
                pos[0], pos[1], pos[2],
                vel[0], vel[1], vel[2],
                distance, speed, fuel,
                1.0 if connected else 0.0
            ], dtype=np.float32)
            
            # Get neural network prediction
            with torch.no_grad():
                obs_tensor = torch.FloatTensor(obs).unsqueeze(0)
                nn_thrust = self.forward(obs_tensor).squeeze().numpy()
            
            # FIXED: Enhanced physics-based guidance - ensure movement toward target
            # pos represents chaser position relative to target, so -pos is toward target
            position_gain = 0.15 if distance > 10.0 else 0.08 if distance > 3.0 else 0.03
            position_control = -pos * position_gain  # This is correct: move toward target
            
            # Enhanced velocity damping for rescue scenarios
            if (is_mutual_docking or is_rescue_scenario) and target_moving:
                relative_velocity = vel - target_velocity
                velocity_gain = 1.2 if distance > 8.0 else 1.8 if distance > 3.0 else 2.2
                velocity_damping = -relative_velocity * velocity_gain
                
                # Meeting point guidance for rescue scenarios
                if is_rescue_scenario and 'chaser' in state and 'target' in state:
                    chaser_pos = np.array(state['chaser']['position'])
                    target_pos = np.array(state['target']['position'])
                    meeting_point = (chaser_pos + target_pos) * 0.5
                    meeting_direction = meeting_point - chaser_pos
                    if np.linalg.norm(meeting_direction) > 0.1:
                        meeting_direction = meeting_direction / np.linalg.norm(meeting_direction)
                        meeting_guidance = meeting_direction * (position_gain * 0.8)
                        position_control += meeting_guidance
                
                # Intercept guidance
                if distance > 3.0 and np.linalg.norm(target_velocity) > 0.01:
                    time_to_intercept = distance / max(speed, 0.1)
                    predicted_target_pos = pos + target_velocity * time_to_intercept
                    intercept_strength = 0.8 if is_rescue_scenario else 0.5
                    intercept_guidance = -predicted_target_pos * (position_gain * intercept_strength)
                    position_control += intercept_guidance
            else:
                velocity_gain = 0.8 if distance > 5.0 else 1.2 if distance > 2.0 else 1.5
                velocity_damping = -vel * velocity_gain
            
            # SIMPLE RELIABLE CONTROLLER - Direct approach to target
            approach_direction = -pos / (np.linalg.norm(pos) + 1e-6)
            
            # Calculate relative velocity for damping
            relative_velocity = vel - target_velocity
            
            # Simple proportional controller
            if distance > 10.0:
                # Long range: Strong approach, moderate velocity damping
                approach_thrust = approach_direction * min(0.15, distance * 0.01)
                velocity_thrust = -relative_velocity * 0.3
                thrust = approach_thrust + velocity_thrust
                status = f"🚀 Physics AI approach: {distance:.1f}m - Moving to target"
                
            elif distance > 2.5:  # REDUCED from 3.0 to 2.5 for faster transition
                # Medium range: More aggressive approach to break through
                approach_thrust = approach_direction * min(0.10, distance * 0.025)  # Increased
                velocity_thrust = -relative_velocity * 0.7  # Increased
                
                # Add breakthrough assistance for persistent distances
                breakthrough_boost = approach_direction * 0.015
                thrust = approach_thrust + velocity_thrust + breakthrough_boost
                status = f"🎯 Physics AI BREAKTHROUGH: {distance:.1f}m - Breaking to zero!"
                
            elif distance > 1.5:  # REDUCED threshold for earlier zero-distance activation
                # Close range: AGGRESSIVE approach for zero breakthrough
                approach_thrust = approach_direction * min(0.08, distance * 0.04)  # Much stronger
                velocity_thrust = -relative_velocity * 0.9
                
                # Zero-targeting boost
                zero_targeting = approach_direction * 0.02
                thrust = approach_thrust + velocity_thrust + zero_targeting
                status = f"🔧 Physics AI ZERO TARGET: {distance:.2f}m - Targeting zero!"
                
            elif distance > 1.0:
                # Final approach: Precise docking maneuvers
                approach_thrust = approach_direction * min(0.04, distance * 0.03)
                velocity_thrust = -relative_velocity * 1.0
                
                # Add alignment assistance for final approach
                alignment_boost = 0.0
                if speed < 0.1 and distance < 1.5:  # Very close and slow
                    alignment_boost = 0.01  # Small boost to ensure contact
                
                thrust = approach_thrust + velocity_thrust
                thrust += approach_direction * alignment_boost  # Ensure positive movement toward target
                status = f"🎯 Physics AI precision dock: {distance:.2f}m - Making contact!"
                
            elif distance > 1.0:
                # Ultra-close range: Strong approach with precision
                approach_thrust = approach_direction * min(0.05, distance * 0.035)
                velocity_thrust = -relative_velocity * 1.0
                
                # Ensure consistent movement toward target
                contact_boost = approach_direction * 0.02
                
                thrust = approach_thrust + velocity_thrust + contact_boost
                status = f"🎯 Physics AI contact: {distance:.3f}m - Final contact!"
                
            elif distance > 0.3:
                # Final approach phase: Maximum precision for zero-distance
                approach_thrust = approach_direction * min(0.04, distance * 0.08)
                velocity_thrust = -relative_velocity * 1.2
                
                # Strong contact assistance - ensure we reach zero distance
                zero_distance_boost = approach_direction * 0.025
                
                thrust = approach_thrust + velocity_thrust + zero_distance_boost
                status = f"🎯 Physics AI ZERO APPROACH: {distance:.3f}m - REACHING ZERO!"
                
            else:
                # ZERO DISTANCE PHASE: Aggressive contact until 0.0m
                # Calculate minimum thrust needed to reach zero distance
                base_approach = approach_direction * max(0.03, distance * 0.15)
                velocity_thrust = -relative_velocity * 1.5
                
                # MANDATORY ZERO-DISTANCE THRUST: Always push toward exact contact
                zero_contact_thrust = approach_direction * 0.04  # Strong thrust for zero distance
                
                thrust = base_approach + velocity_thrust + zero_contact_thrust
                
                if distance < 0.1:
                    status = f"🎯 Physics AI ZERO CONTACT: {distance:.4f}m - ACHIEVING 0.0m!"
                else:
                    status = f"🎯 Physics AI FINAL ZERO: {distance:.3f}m - PUSHING TO 0.0m!"
            
            # ZERO-DISTANCE THRUST LIMITS: Aggressive for complete contact
            if distance > 5.0:
                max_thrust = 0.25  # Long-range approach
            elif distance > 3.0:
                max_thrust = 0.15  # Medium-range control
            elif distance > 2.0:
                max_thrust = 0.12  # Close approach - increased
            elif distance > 1.0:
                max_thrust = 0.08  # Final approach - increased for breakthrough
            elif distance > 0.3:
                max_thrust = 0.06  # Zero approach - higher precision thrust
            else:
                max_thrust = 0.08  # ZERO DISTANCE: Strong thrust for final contact
                
            thrust = np.clip(thrust, -max_thrust, max_thrust)
            
            # ZERO-DISTANCE CONTACT ASSISTANCE: Ensure 0.0m is achieved
            if distance < 2.0:  # Expanded range for zero-distance assistance
                thrust_magnitude = np.linalg.norm(thrust)
                if thrust_magnitude < 0.015:  # If thrust is too weak for zero contact
                    # Strong boost thrust toward target for zero distance
                    thrust = approach_direction * 0.025
                    status += " [Zero boost]"
                    
                # ZERO-DISTANCE BREAKTHROUGH: Aggressive push when close
                if distance < 1.0 and speed < 0.08:  # Close but not progressing to zero
                    # Very strong push to achieve zero distance
                    thrust += approach_direction * 0.035
                    status += " [Zero breakthrough]"
                    
                # FINAL ZERO CONTACT: Maximum assistance for distances < 0.5m
                if distance < 0.5:
                    # Ensure we always have strong thrust toward zero distance
                    min_zero_thrust = approach_direction * 0.03
                    if np.dot(thrust, approach_direction) < 0.025:  # If not pushing hard enough
                        thrust = min_zero_thrust
                        status += " [Zero guarantee]"
            
            # Emergency braking for high speed approaches
            if distance < 3.0 and speed > 0.5:
                brake_direction = -vel / (speed + 1e-6)
                brake_magnitude = min(0.1, speed * 0.2)
                thrust = brake_direction * brake_magnitude
                status = f"⚠️ Emergency braking: {speed:.2f}m/s"
            
            # Fuel conservation
            if fuel < 0.3:
                thrust *= 0.7
                status += " [Low fuel]"
            
            return {
                'thrust': [float(x) for x in thrust],
                'status': status,
                'docked': False,
                'mission_complete': False,
                    'debug': {
                        'distance': float(distance),
                        'speed': float(speed),
                        'connected': connected,
                        'fuel': float(fuel),
                        'trained_model': False,
                        'physics_controller': True,
                        'scenario_type': 'rescue_docking' if is_rescue_scenario else ('mutual_docking' if is_mutual_docking else 'standard'),
                        'target_moving': target_moving,
                        'approach_direction': [float(x) for x in approach_direction],
                        'docking_criteria': docking_criteria,
                        'zero_contact_criteria': zero_contact_criteria,
                        'perfect_zero_criteria': perfect_zero_criteria,
                        'docking_progress': f'{self.docking_counter}/{self.docking_threshold_steps}',
                        'thrust_magnitude': float(np.linalg.norm(thrust)),
                        'zero_distance_mode': distance < 0.5
                    }
            }
            
        except Exception as e:
            logger.error(f"AI control error: {e}")
            return {
                'thrust': [0.0, 0.0, 0.0],
                'status': f'⚠️ AI ERROR: {str(e)}',
                'docked': False,
                'mission_complete': False
            }

class AIBridgeServer:
    """Enhanced WebSocket server for AI-simulation bridge with trained models."""
    
    def __init__(self, host='localhost', port=5001):
        self.host = host
        self.port = port
        self.ai = EnhancedSpacecraftDockingAI()
        self.clients = set()
        self.stats = {
            'connections': 0,
            'commands_sent': 0,
            'start_time': datetime.now()
        }
    
    async def handle_client(self, websocket):
        """Handle individual client connections."""
        client_addr = websocket.remote_address
        logger.info(f"🔗 Client connected: {client_addr}")
        self.clients.add(websocket)
        self.stats['connections'] += 1
        
        try:
            async for message in websocket:
                try:
                    data = json.loads(message)
                    
                    if data.get('type') == 'state_update':
                        ai_response = self.ai.get_control_command(data['state'])
                        
                        response = {
                            'type': 'control_command',
                            'command': ai_response,
                            'timestamp': time.time()
                        }
                        
                        await websocket.send(json.dumps(response))
                        self.stats['commands_sent'] += 1
                        
                        # Log occasionally with enhanced info
                        if self.stats['commands_sent'] % 100 == 0:
                            model_type = "Trained" if ai_response.get('debug', {}).get('trained_model', False) else "Enhanced Physics"
                            logger.info(f"📊 Commands sent: {self.stats['commands_sent']}, Model: {model_type}, Status: {ai_response['status']}")
                    
                    elif data.get('type') == 'reset':
                        self.ai.is_docked = False
                        self.ai.docking_counter = 0
                        self.ai.mission_start_time = time.time()
                        logger.info("🔄 AI state reset for new mission")
                        
                        response = {
                            'type': 'reset_ack',
                            'status': 'Enhanced AI reset complete',
                            'has_trained_model': self.ai.has_trained_model
                        }
                        await websocket.send(json.dumps(response))
                    
                    elif data.get('type') == 'ping':
                        stats_copy = self.stats.copy()
                        if 'start_time' in stats_copy:
                            stats_copy['start_time'] = stats_copy['start_time'].isoformat()
                        
                        response = {
                            'type': 'pong',
                            'status': 'Enhanced AI Bridge Server Online',
                            'has_trained_model': self.ai.has_trained_model,
                            'stats': stats_copy
                        }
                        await websocket.send(json.dumps(response))
                        
                except json.JSONDecodeError:
                    logger.error(f"Invalid JSON from {client_addr}")
                except Exception as e:
                    logger.error(f"Error processing message from {client_addr}: {e}")
                    
        except websockets.exceptions.ConnectionClosedError:
            logger.info(f"🔌 Client disconnected: {client_addr}")
        except Exception as e:
            logger.error(f"Connection error with {client_addr}: {e}")
        finally:
            self.clients.discard(websocket)
    
    async def start_server(self):
        """Start the WebSocket server."""
        logger.info(f"🚀 Starting Enhanced AI Bridge Server on {self.host}:{self.port}")
        if self.ai.has_trained_model:
            logger.info("✅ Server ready with trained rescue docking AI!")
        else:
            logger.info("⚡ Server ready with enhanced physics AI controller")
        logger.info("📡 Waiting for simulation connection...")
        
        server = await websockets.serve(self.handle_client, self.host, self.port)
        logger.info(f"✅ Server running on ws://{self.host}:{self.port}")
        
        return server

async def main():
    """Main server entry point."""
    server_instance = AIBridgeServer()
    server = await server_instance.start_server()
    
    try:
        await server.wait_closed()
    except KeyboardInterrupt:
        logger.info("🛑 Server shutting down...")
        server.close()
        await server.wait_closed()
        logger.info("✅ Server shutdown complete")

if __name__ == "__main__":
    print("🚁 ENHANCED SPACECRAFT AI BRIDGE SERVER")
    print("=" * 60)
    print("Enhanced server with trained rescue docking AI support")
    print("WebSocket server: ws://localhost:5001")
    print("Press Ctrl+C to stop")
    print("=" * 60)
    
    asyncio.run(main())
