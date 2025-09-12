#!/usr/bin/env python3
"""
🚀 ENHANCED DOCKING AI - PROPER CONNECTION AND THRUST STOP
This AI properly detects docking, stops thrust, and maintains connection
"""

import numpy as np
import torch
import torch.nn as nn
import time
from datetime import datetime

# Global state management
_ai_model = None
_ai_active = False
_docking_state = "INACTIVE"
_success_counter = 0
_connection_hold_counter = 0
_final_thrust = [0.0, 0.0, 0.0]

class EnhancedDockingAI(nn.Module):
    """Enhanced AI that properly stops thrust when docking is complete"""
    
    def __init__(self):
        super().__init__()
        
        # Main control network
        self.control_network = nn.Sequential(
            nn.Linear(12, 512),  # Expanded input for better state awareness
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 3),
            nn.Tanh()
        )
        
        # Connection detection network
        self.connection_detector = nn.Sequential(
            nn.Linear(12, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()  # Output 0-1 for connection probability
        )
        
        self.apply(self._init_weights)
    
    def _init_weights(self, m):
        if isinstance(m, nn.Linear):
            nn.init.xavier_uniform_(m.weight, gain=0.1)
            if m.bias is not None:
                nn.init.constant_(m.bias, 0.0)
    
    def forward(self, obs):
        """Forward pass for both control and connection detection"""
        thrust_command = self.control_network(obs)
        connection_prob = self.connection_detector(obs)
        return thrust_command, connection_prob

def initialize_enhanced_ai():
    """Initialize the enhanced AI model"""
    global _ai_model
    if _ai_model is None:
        _ai_model = EnhancedDockingAI()
        print("🤖 Enhanced Docking AI initialized!")
        print(f"   Control Parameters: {sum(p.numel() for p in _ai_model.control_network.parameters()):,}")
        print(f"   Detection Parameters: {sum(p.numel() for p in _ai_model.connection_detector.parameters()):,}")
    return _ai_model

def start_enhanced_docking(spacecraft_position, spacecraft_velocity, target_distance, target_velocity=[0,0,0]):
    """
    Start enhanced AI docking with proper connection detection
    
    Args:
        spacecraft_position: [x, y, z] position relative to target
        spacecraft_velocity: [vx, vy, vz] velocity
        target_distance: distance to target
        target_velocity: [vx, vy, vz] target's velocity (optional)
    """
    global _ai_active, _docking_state, _success_counter, _connection_hold_counter, _final_thrust
    
    initialize_enhanced_ai()
    
    _ai_active = True
    _docking_state = "APPROACHING"
    _success_counter = 0
    _connection_hold_counter = 0
    _final_thrust = [0.0, 0.0, 0.0]
    
    print("🚀 ENHANCED AI DOCKING INITIATED")
    print(f"   Target distance: {target_distance:.2f}m")
    print(f"   Spacecraft velocity: {np.linalg.norm(spacecraft_velocity):.3f}m/s")
    print("   Mission: Dock and maintain stable connection")
    
    return {
        'status': 'AI_ACTIVE',
        'docking_state': _docking_state,
        'message': '🤖 Enhanced AI taking control - Initiating precision docking sequence'
    }

def get_enhanced_docking_command(spacecraft_position, spacecraft_velocity, target_distance, 
                                target_velocity=[0,0,0], fuel_level=1.0, connection_detected=False):
    """
    Get enhanced AI docking command with proper connection handling
    
    Args:
        spacecraft_position: [x, y, z] position relative to target
        spacecraft_velocity: [vx, vy, vz] current velocity
        target_distance: distance to target satellite
        target_velocity: [vx, vy, vz] target satellite velocity
        fuel_level: remaining fuel (0-1)
        connection_detected: True if physical connection is detected
    
    Returns:
        dict: Enhanced command with connection status
    """
    global _ai_model, _ai_active, _docking_state, _success_counter, _connection_hold_counter, _final_thrust
    
    if not _ai_active:
        return {
            'thrust': [0, 0, 0],
            'status': 'INACTIVE',
            'docking_state': 'INACTIVE',
            'message': 'AI not active'
        }
    
    # Convert inputs
    pos = np.array(spacecraft_position, dtype=np.float32)
    vel = np.array(spacecraft_velocity, dtype=np.float32)
    target_vel = np.array(target_velocity, dtype=np.float32)
    distance = float(target_distance)
    fuel = float(fuel_level)
    
    # Calculate relative motion
    relative_velocity = vel - target_vel
    relative_speed = np.linalg.norm(relative_velocity)
    approach_rate = np.dot(relative_velocity, -pos / (np.linalg.norm(pos) + 1e-6))
    
    # Enhanced observation vector
    obs = np.concatenate([
        pos,                    # [3] position
        vel,                    # [3] velocity  
        target_vel,             # [3] target velocity
        [distance],             # [1] distance
        [relative_speed],       # [1] relative speed
        [approach_rate]         # [1] approach rate
    ]).astype(np.float32)
    
    # Pad to 12 dimensions if needed
    if len(obs) < 12:
        obs = np.pad(obs, (0, 12 - len(obs)), 'constant')
    
    # State machine for docking phases
    if _docking_state == "DOCKED":
        # Already docked - maintain connection
        _connection_hold_counter += 1
        return {
            'thrust': [0.0, 0.0, 0.0],
            'status': 'SUCCESS',
            'docking_state': 'DOCKED',
            'message': f'✅ DOCKING COMPLETE - Connection maintained ({_connection_hold_counter} frames)',
            'success': True,
            'connection_stable': True
        }
    
    # Check for successful docking conditions
    docking_conditions = {
        'distance_ok': distance < 1.5,  # Close enough
        'speed_ok': relative_speed < 0.15,  # Moving slowly relative to target
        'approach_ok': abs(approach_rate) < 0.1,  # Not approaching too fast
        'connection_ok': connection_detected  # Physical connection detected
    }
    
    all_conditions_met = all(docking_conditions.values())
    
    if all_conditions_met:
        _success_counter += 1
        if _success_counter >= 20:  # Stable for 20 frames
            _docking_state = "DOCKED"
            _final_thrust = [0.0, 0.0, 0.0]
            
            print("\n🎉 DOCKING SUCCESS CONFIRMED!")
            print("   ✅ Distance within tolerance")
            print("   ✅ Relative velocity controlled") 
            print("   ✅ Connection established")
            print("   🔒 Thrust stopped - Connection locked")
            
            return {
                'thrust': [0.0, 0.0, 0.0],
                'status': 'SUCCESS',
                'docking_state': 'DOCKED',
                'message': '🎉 DOCKING COMPLETE! Connection established and locked.',
                'success': True,
                'connection_stable': True,
                'docking_conditions': docking_conditions
            }
        else:
            _docking_state = "FINAL_APPROACH"
            message = f"🔧 Final docking sequence ({_success_counter}/20 stable)"
    else:
        _success_counter = 0  # Reset if conditions not met
    
    # AI control computation
    try:
        obs_tensor = torch.FloatTensor(obs).unsqueeze(0)
        
        with torch.no_grad():
            neural_thrust, connection_confidence = _ai_model(obs_tensor)
            neural_action = neural_thrust.squeeze().numpy() * 0.15
            connection_prob = connection_confidence.squeeze().item()
        
        # Physics-based guidance
        if distance > 10.0:
            # Long range approach
            position_gain = 0.08
            velocity_gain = 0.4
            _docking_state = "LONG_RANGE"
            phase_message = f"🚀 Long-range approach: {distance:.1f}m"
            
        elif distance > 3.0:
            # Medium range precision
            position_gain = 0.05
            velocity_gain = 0.7
            _docking_state = "MEDIUM_RANGE" 
            phase_message = f"🎯 Precision approach: {distance:.1f}m"
            
        else:
            # Close range - very careful
            position_gain = 0.02
            velocity_gain = 0.9
            _docking_state = "CLOSE_RANGE"
            phase_message = f"🔧 Close-range docking: {distance:.2f}m"
        
        # Enhanced physics control
        position_control = -pos * position_gain
        velocity_damping = -relative_velocity * velocity_gain
        
        # Target velocity matching
        velocity_matching = (target_vel - vel) * 0.1
        
        physics_action = position_control + velocity_damping + velocity_matching
        
        # Intelligent blending
        if distance > 5.0:
            action = 0.4 * neural_action + 0.6 * physics_action
        elif distance > 1.5:
            action = 0.2 * neural_action + 0.8 * physics_action
        else:
            # Very close - pure physics for safety
            action = 0.1 * neural_action + 0.9 * physics_action
            action *= 0.4  # Extra gentle
        
        # Safety constraints
        max_thrust = 0.25 if distance > 2.0 else 0.1
        action = np.clip(action, -max_thrust, max_thrust)
        
        # Emergency braking
        if distance < 2.0 and relative_speed > 0.3:
            brake_action = -relative_velocity / (relative_speed + 1e-6) * 0.2
            action = brake_action
            phase_message = f"⚠️ Emergency braking: {relative_speed:.3f}m/s"
        
        # Connection detection feedback
        if connection_prob > 0.7:
            phase_message += f" (Connection likely: {connection_prob:.2f})"
        
        # Fuel management
        if fuel < 0.4:
            action *= 0.6
            phase_message += " [Fuel conservation]"
        
        message = phase_message if _success_counter == 0 else f"🔧 Final docking sequence ({_success_counter}/20)"
        
        return {
            'thrust': action.tolist(),
            'status': 'APPROACHING',
            'docking_state': _docking_state,
            'message': message,
            'success': False,
            'connection_probability': connection_prob,
            'docking_conditions': docking_conditions,
            'relative_speed': relative_speed,
            'approach_rate': approach_rate
        }
        
    except Exception as e:
        print(f"AI Error: {e}")
        return {
            'thrust': [0, 0, 0],
            'status': 'ERROR',
            'docking_state': 'ERROR',
            'message': f'AI Error: {str(e)}',
            'success': False
        }

def reset_docking_ai():
    """Reset AI state"""
    global _ai_active, _docking_state, _success_counter, _connection_hold_counter
    _ai_active = False
    _docking_state = "INACTIVE"
    _success_counter = 0
    _connection_hold_counter = 0
    return {'status': 'RESET', 'message': 'AI docking system reset'}

def get_docking_status():
    """Get current docking status"""
    return {
        'ai_active': _ai_active,
        'docking_state': _docking_state,
        'success_counter': _success_counter,
        'connection_hold_counter': _connection_hold_counter,
        'is_docked': _docking_state == "DOCKED"
    }

# Demo function
def demonstrate_enhanced_docking():
    """Demonstrate the enhanced docking with proper connection handling"""
    
    print("🚀 ENHANCED DOCKING AI DEMONSTRATION")
    print("=" * 70)
    print("This AI properly stops thrust when connection is established")
    print("=" * 70)
    
    # Initialize
    initialize_enhanced_ai()
    
    # Start docking
    print("\n👆 SIMULATING: User clicks 'AI Success' button")
    start_result = start_enhanced_docking(
        spacecraft_position=[-15.0, 0.0, 0.0],
        spacecraft_velocity=[0.2, 0.0, 0.0],
        target_distance=15.0,
        target_velocity=[0.0, 0.0, 0.0]
    )
    print(f"   {start_result['message']}")
    
    # Simulate docking sequence
    current_pos = [-15.0, 0.0, 0.0]
    current_vel = [0.2, 0.0, 0.0]
    target_vel = [0.0, 0.0, 0.0]
    
    print(f"\n🤖 AI DOCKING SEQUENCE:")
    
    for step in range(200):
        distance = np.linalg.norm(current_pos)
        
        # Simulate connection detection when very close
        connection_detected = distance < 1.2 and np.linalg.norm(current_vel) < 0.1
        
        # Get AI command
        command = get_enhanced_docking_command(
            spacecraft_position=current_pos,
            spacecraft_velocity=current_vel,
            target_distance=distance,
            target_velocity=target_vel,
            fuel_level=0.8,
            connection_detected=connection_detected
        )
        
        # Show progress
        if (step % 40 == 0 or 
            command['docking_state'] in ['CLOSE_RANGE', 'FINAL_APPROACH', 'DOCKED'] or
            command['success']):
            print(f"   Step {step:3d}: {command['message']}")
            if 'relative_speed' in command:
                print(f"             Distance: {distance:.3f}m, Speed: {command['relative_speed']:.3f}m/s")
        
        # Break if docked
        if command['success'] and command['docking_state'] == 'DOCKED':
            print(f"\n🎉 DOCKING COMPLETED at step {step}!")
            print("   ✅ Thrust automatically stopped")
            print("   ✅ Connection maintained")
            print("   ✅ Status: DOCKING COMPLETE")
            break
        
        # Simple physics simulation
        if not command['success']:
            thrust = np.array(command['thrust'])
            dt = 0.1
            
            # Update velocity and position
            current_vel = (np.array(current_vel) + thrust * dt).tolist()
            current_pos = (np.array(current_pos) + np.array(current_vel) * dt).tolist()
    
    print(f"\n✅ DEMONSTRATION COMPLETE!")
    print("   This AI will replace your TODO button and properly handle docking!")
    
    return True

if __name__ == "__main__":
    demonstrate_enhanced_docking()
    
    print(f"\n🔧 INTEGRATION INSTRUCTIONS:")
    print("=" * 50)
    print("1. Replace 'AI Success (TODO)' button with:")
    print("   start_enhanced_docking(pos, vel, distance)")
    print("\n2. In simulation loop, call every frame:")
    print("   get_enhanced_docking_command(pos, vel, distance, target_vel, fuel, connection_detected)")
    print("\n3. Apply returned thrust to spacecraft physics")
    print("\n4. When command['success'] == True and docking_state == 'DOCKED':")
    print("   - Stop applying thrust (AI returns [0,0,0])")
    print("   - Display 'DOCKING COMPLETE' status")
    print("   - Maintain connection until user resets")
    print("\n✅ This fixes the disconnection issue!")
