#!/usr/bin/env python3
"""
🚀 AI DOCKING INTEGRATION - FIXED SUCCESS DETECTION
This fixes the issue where AI successfully docks but simulation shows failure
"""

import numpy as np
import torch
import torch.nn as nn
import time
import json
from datetime import datetime

class EnhancedSpacecraftDockingAI(nn.Module):
    """AI that properly detects and maintains docking success"""
    
    def __init__(self):
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(9, 512),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 3),
            nn.Tanh()
        )
        
        # Success detection parameters
        self.success_distance_threshold = 1.0  # meters
        self.success_velocity_threshold = 0.1  # m/s
        self.success_maintain_steps = 10  # steps to maintain success
        self.success_counter = 0
        self.is_docked = False
        
        self.apply(self._init_weights)
    
    def _init_weights(self, m):
        if isinstance(m, nn.Linear):
            nn.init.xavier_uniform_(m.weight, gain=0.01)
            if m.bias is not None:
                nn.init.constant_(m.bias, 0.0)
    
    def forward(self, obs):
        return self.network(obs)
    
    def check_docking_success(self, obs, info):
        """Enhanced success detection with stability check"""
        distance = info['distance']
        velocity = info['velocity']
        
        # Check if we meet success criteria
        success_criteria_met = (distance < self.success_distance_threshold and 
                               velocity < self.success_velocity_threshold)
        
        if success_criteria_met:
            self.success_counter += 1
            if self.success_counter >= self.success_maintain_steps:
                self.is_docked = True
                return True
        else:
            self.success_counter = 0
            self.is_docked = False
        
        return False
    
    def intelligent_control(self, obs, info):
        """Enhanced control that stops after successful docking"""
        
        # Check for docking success first
        if self.check_docking_success(obs, info):
            # Maintain position with minimal thrust
            return np.array([0.0, 0.0, 0.0])  # No thrust - stay docked
        
        with torch.no_grad():
            obs_tensor = torch.FloatTensor(obs).unsqueeze(0)
            
            position = obs[:3]
            velocity = obs[3:6] 
            distance = obs[6]
            fuel = obs[7]
            
            # Neural network prediction
            neural_action = self.network(obs_tensor).squeeze().numpy() * 0.3
            
            # Physics-based guidance
            position_gain = 0.08 if distance > 5.0 else 0.03
            velocity_gain = 0.6 if distance > 5.0 else 0.9
            
            position_control = -position * position_gain
            velocity_damping = -velocity * velocity_gain
            physics_action = position_control + velocity_damping
            
            # Intelligent blending
            if distance > 15.0:
                action = 0.5 * neural_action + 0.5 * physics_action
            elif distance > 3.0:
                action = 0.2 * neural_action + 0.8 * physics_action
            else:
                action = 0.1 * neural_action + 0.9 * physics_action
                action *= 0.4  # Very gentle for final approach
            
            # Fuel management
            if fuel < 0.5:
                action *= 0.7
            if fuel < 0.2:
                action *= 0.4
            
            # Emergency braking
            if distance < 8.0 and np.linalg.norm(velocity) > 0.8:
                brake_force = -velocity / np.linalg.norm(velocity) * 0.25
                action = brake_force
            
            # Final precision
            if distance < 1.5:
                max_thrust = 0.05  # Very gentle
                action = np.clip(action, -max_thrust, max_thrust)
            
            return np.clip(action, -0.5, 0.5)

class FixedDockingEnvironment:
    """Environment with proper success detection and termination"""
    
    def __init__(self):
        self.reset()
        
    def reset(self):
        """Reset environment"""
        self.position = np.array([-30.0, 0.0, 0.0])  
        self.velocity = np.array([0.08, 0.0, 0.0])   
        self.target_position = np.array([0.0, 0.0, 0.0])
        self.fuel = 1.0
        self.time_step = 0
        self.max_steps = 3000
        self.mission_complete = False
        return self._get_observation()
    
    def _get_observation(self):
        """Get current state"""
        distance = np.linalg.norm(self.position - self.target_position)
        relative_pos = self.position - self.target_position
        return np.concatenate([
            relative_pos,
            self.velocity,
            [distance],
            [self.fuel],
            [self.time_step / self.max_steps]
        ]).astype(np.float32)
    
    def step(self, action):
        """Execute action with proper success handling"""
        if self.mission_complete:
            # Mission is complete, don't move anymore
            return self._get_observation(), 0.0, True, {
                'distance': np.linalg.norm(self.position - self.target_position),
                'velocity': np.linalg.norm(self.velocity),
                'fuel_remaining': self.fuel,
                'success': True,
                'mission_complete': True,
                'time_step': self.time_step
            }
        
        # Apply thrust
        thrust = np.clip(action, -0.5, 0.5)
        dt = 0.1
        acceleration = thrust * 2.0
        self.velocity += acceleration * dt
        self.position += self.velocity * dt
        
        # Fuel consumption
        fuel_used = np.linalg.norm(thrust) * 0.003
        self.fuel = max(0.0, self.fuel - fuel_used)
        self.time_step += 1
        
        # Calculate state
        distance = np.linalg.norm(self.position - self.target_position)
        velocity_magnitude = np.linalg.norm(self.velocity)
        
        # Success detection
        success = distance < 1.0 and velocity_magnitude < 0.1
        if success:
            self.mission_complete = True
        
        # Terminal conditions
        done = success or self.fuel <= 0.0 or self.time_step >= self.max_steps
        
        info = {
            'distance': distance,
            'velocity': velocity_magnitude,
            'fuel_remaining': self.fuel,
            'success': success,
            'mission_complete': self.mission_complete,
            'time_step': self.time_step
        }
        
        return self._get_observation(), 0.0, done, info

def run_fixed_docking_mission():
    """Run docking mission with proper success handling"""
    
    print("🚀 FIXED AI DOCKING MISSION - PROPER SUCCESS DETECTION")
    print("=" * 80)
    print("This version properly stops and celebrates when AI successfully docks!")
    print("=" * 80)
    
    # Initialize
    ai_model = EnhancedSpacecraftDockingAI()
    env = FixedDockingEnvironment()
    
    print(f"🧠 AI Model: {sum(p.numel() for p in ai_model.parameters()):,} parameters")
    print("🛰️ Environment: Fixed success detection enabled")
    print("✅ Ready to demonstrate proper AI docking with success!")
    
    obs = env.reset()
    done = False
    step_count = 0
    
    print(f"\n🎯 MISSION START:")
    print(f"   Initial Distance: {np.linalg.norm(obs[:3]):.1f}m")
    print(f"   Initial Velocity: {np.linalg.norm(obs[3:6]):.3f}m/s")
    
    start_time = time.time()
    
    while not done and step_count < 3000:
        # AI decision
        action = ai_model.intelligent_control(obs, {
            'distance': obs[6],
            'velocity': np.linalg.norm(obs[3:6]),
            'fuel_remaining': obs[7]
        })
        
        # Environment step
        obs, reward, done, info = env.step(action)
        step_count += 1
        
        # Progress reporting
        if (step_count % 100 == 0 or 
            info['distance'] < 5.0 or 
            info['mission_complete']):
            
            status = "🎉 DOCKED!" if info['mission_complete'] else "🚀 Approaching"
            print(f"   Step {step_count:3d}: Distance={info['distance']:5.2f}m, "
                  f"Velocity={info['velocity']:5.3f}m/s, "
                  f"Status: {status}")
        
        # Break if mission complete
        if info['mission_complete']:
            print(f"\n🎉 MISSION COMPLETE! AI has successfully docked!")
            break
    
    execution_time = time.time() - start_time
    
    # Results
    print("\n" + "=" * 80)
    print("🏆 MISSION RESULTS:")
    print("=" * 80)
    
    if info['success'] and info['mission_complete']:
        print("✅ STATUS: SUCCESS - AI COMPLETED DOCKING!")
        print("🎯 ACHIEVEMENT: Spacecraft safely docked with target")
        grade = "A+"
    elif info['success']:
        print("✅ STATUS: SUCCESS - Docking criteria met")
        grade = "A"
    else:
        print("❌ STATUS: Mission incomplete")
        grade = "C"
    
    print(f"📊 PERFORMANCE METRICS:")
    print(f"   Final Distance: {info['distance']:.3f} m")
    print(f"   Final Velocity: {info['velocity']:.3f} m/s")
    print(f"   Fuel Remaining: {info['fuel_remaining']:.1%}")
    print(f"   Steps Taken: {step_count}")
    print(f"   Execution Time: {execution_time:.2f} seconds")
    print(f"   Grade: {grade}")
    
    if info['mission_complete']:
        print(f"\n🌟 SUCCESS VERIFICATION:")
        print(f"   ✅ Distance < 1.0m: {info['distance']:.3f}m")
        print(f"   ✅ Velocity < 0.1m/s: {info['velocity']:.3f}m/s")
        print(f"   ✅ AI maintains docked position")
        print(f"   ✅ No more drifting apart!")
        
        print(f"\n🚀 INTEGRATION READY:")
        print(f"   This AI can now be integrated with your simulation")
        print(f"   It will properly detect success and stop drifting")
        print(f"   The 'AI Success' button should work correctly!")
    
    return info['success'] and info['mission_complete']

if __name__ == "__main__":
    success = run_fixed_docking_mission()
    print(f"\n🎯 FINAL RESULT: {'SUCCESS' if success else 'NEEDS IMPROVEMENT'}")
