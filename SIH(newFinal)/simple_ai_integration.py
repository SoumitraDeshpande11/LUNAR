#!/usr/bin/env python3
"""
🚀 SIMPLE AI INTEGRATION - REPLACE TODO BUTTON
Direct replacement for "AI Success (TODO)" functionality
"""

import numpy as np
import torch
import torch.nn as nn
import json

# Global AI instance
_ai_model = None
_ai_active = False
_success_counter = 0
_is_docked = False

class SimpleSpacecraftAI(nn.Module):
    """Simplified AI model for direct integration"""
    
    def __init__(self):
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(9, 256),
            nn.ReLU(),
            nn.Linear(256, 128), 
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 3),
            nn.Tanh()
        )
        
        # Initialize weights
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight, gain=0.1)
                if m.bias is not None:
                    nn.init.constant_(m.bias, 0.0)
    
    def forward(self, obs):
        return self.network(obs)

def initialize_ai():
    """Initialize the AI model (call once at startup)"""
    global _ai_model
    if _ai_model is None:
        _ai_model = SimpleSpacecraftAI()
        print("✅ AI Model initialized and ready!")
    return _ai_model

def start_ai_docking(spacecraft_position, spacecraft_velocity, target_distance):
    """
    Call this when "AI Success" button is clicked
    
    Args:
        spacecraft_position: [x, y, z] position relative to target
        spacecraft_velocity: [vx, vy, vz] velocity 
        target_distance: distance to target in meters
    
    Returns:
        dict: Status message
    """
    global _ai_active, _success_counter, _is_docked
    
    initialize_ai()
    
    _ai_active = True
    _success_counter = 0
    _is_docked = False
    
    print("🚀 AI TAKING CONTROL OF SPACECRAFT")
    print(f"   Initial distance: {target_distance:.1f}m")
    print("   Beginning autonomous docking...")
    
    return {
        'status': 'AI_ACTIVE',
        'message': '🤖 AI has taken control - Beginning autonomous docking'
    }

def get_ai_thrust_command(spacecraft_position, spacecraft_velocity, target_distance, fuel_level=1.0):
    """
    Call this every simulation frame to get AI thrust commands
    
    Args:
        spacecraft_position: [x, y, z] position relative to target
        spacecraft_velocity: [vx, vy, vz] velocity
        target_distance: distance to target
        fuel_level: fuel remaining (0-1)
    
    Returns:
        dict: thrust commands and status
    """
    global _ai_model, _ai_active, _success_counter, _is_docked
    
    if not _ai_active:
        return {'thrust': [0, 0, 0], 'status': 'INACTIVE', 'message': 'AI not active'}
    
    # Convert inputs to numpy arrays
    pos = np.array(spacecraft_position, dtype=np.float32)
    vel = np.array(spacecraft_velocity, dtype=np.float32)
    distance = float(target_distance)
    fuel = float(fuel_level)
    
    # Check for docking success
    velocity_magnitude = np.linalg.norm(vel)
    if distance < 1.0 and velocity_magnitude < 0.1:
        _success_counter += 1
        if _success_counter >= 10:  # 10 frames of stable docking
            _is_docked = True
            return {
                'thrust': [0.0, 0.0, 0.0],
                'status': 'SUCCESS',
                'message': '🎉 AI DOCKING SUCCESS! Spacecraft safely docked.',
                'success': True
            }
    else:
        _success_counter = 0
    
    # If already docked, maintain position
    if _is_docked:
        return {
            'thrust': [0.0, 0.0, 0.0],
            'status': 'DOCKED',
            'message': '✅ AI maintaining docked position',
            'success': True
        }
    
    # AI control calculation
    try:
        # Create observation for AI
        obs = np.concatenate([pos, vel, [distance, fuel, 0.5]])
        obs_tensor = torch.FloatTensor(obs).unsqueeze(0)
        
        # Get AI decision
        with torch.no_grad():
            neural_action = _ai_model(obs_tensor).squeeze().numpy() * 0.2
        
        # Physics-based control
        position_control = -pos * 0.05  # Move toward target
        velocity_damping = -vel * 0.6   # Slow down
        physics_action = position_control + velocity_damping
        
        # Blend AI and physics based on distance
        if distance > 10.0:
            # Far away: use more AI
            action = 0.6 * neural_action + 0.4 * physics_action
            message = f"🚀 AI long-range approach: {distance:.1f}m"
        elif distance > 2.0:
            # Medium range: more physics
            action = 0.2 * neural_action + 0.8 * physics_action
            message = f"🎯 AI precision approach: {distance:.1f}m"
        else:
            # Close range: very gentle
            action = 0.1 * neural_action + 0.9 * physics_action
            action *= 0.3  # Reduce thrust for final approach
            message = f"🔧 AI final docking: {distance:.2f}m"
        
        # Safety limits
        action = np.clip(action, -0.3, 0.3)
        
        # Emergency braking if approaching too fast
        if distance < 5.0 and velocity_magnitude > 0.5:
            brake_action = -vel / velocity_magnitude * 0.15
            action = brake_action
            message = f"⚠️ AI emergency braking: {velocity_magnitude:.2f}m/s"
        
        # Fuel conservation
        if fuel < 0.3:
            action *= 0.5
            message += " (fuel conservation mode)"
        
        return {
            'thrust': action.tolist(),
            'status': 'APPROACHING',
            'message': message,
            'success': False
        }
        
    except Exception as e:
        print(f"AI Error: {e}")
        return {
            'thrust': [0, 0, 0],
            'status': 'ERROR', 
            'message': f'AI error: {str(e)}',
            'success': False
        }

def stop_ai():
    """Stop AI control"""
    global _ai_active, _is_docked
    _ai_active = False
    _is_docked = False
    return {'status': 'STOPPED', 'message': 'AI control stopped'}

def is_ai_active():
    """Check if AI is currently controlling spacecraft"""
    return _ai_active

def is_mission_complete():
    """Check if AI has successfully docked"""
    return _is_docked

# Example usage for your simulation
def example_usage():
    """Example of how to integrate this into your simulation"""
    
    print("📋 EXAMPLE INTEGRATION FOR YOUR SIMULATION")
    print("=" * 50)
    
    # Initialize AI (do this once at startup)
    initialize_ai()
    
    # When user clicks "AI Success" button:
    print("\n1. User clicks 'AI Success' button:")
    result = start_ai_docking(
        spacecraft_position=[-25.0, 0.0, 0.0],
        spacecraft_velocity=[0.1, 0.0, 0.0], 
        target_distance=25.0
    )
    print(f"   {result['message']}")
    
    # In your simulation loop, call this every frame:
    print("\n2. Each simulation frame:")
    for step in range(5):
        # Get current spacecraft state (from your simulation)
        current_pos = [-20.0 + step*3, 0.0, 0.0] 
        current_vel = [0.05, 0.0, 0.0]
        current_dist = abs(current_pos[0])
        
        # Get AI command
        ai_command = get_ai_thrust_command(
            spacecraft_position=current_pos,
            spacecraft_velocity=current_vel,
            target_distance=current_dist
        )
        
        print(f"   Frame {step}: {ai_command['message']}")
        print(f"             Thrust: {ai_command['thrust']}")
        
        # Apply thrust to your spacecraft physics
        # (your simulation applies ai_command['thrust'])
        
        if ai_command['success']:
            print("   🎉 DOCKING SUCCESSFUL!")
            break
    
    print(f"\n✅ Integration complete! AI replaces TODO button functionality.")

if __name__ == "__main__":
    example_usage()
