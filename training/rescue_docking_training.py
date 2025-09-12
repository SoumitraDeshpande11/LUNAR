#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HELICOPTER RESCUE DOCKING TRAINING ENVIRONMENT
Specialized training for scenarios where both satellites move toward each other
This teaches AI to coordinate with a moving target for mutual docking
"""

import numpy as np
import torch
import torch.nn as nn
import time
from datetime import datetime
from typing import Dict, List, Tuple, Optional

class RescueDockingTrainingEnvironment:
    """Specialized training environment for rescue docking scenarios."""
    
    def __init__(self, config: Dict = None):
        """Initialize rescue docking training environment."""
        self.config = config or {
            'drift_distance': 25.0,        # Distance satellites drift apart
            'target_approach_speed': 0.1,  # Speed target moves toward meeting point
            'success_distance': 1.5,       # Distance for successful docking
            'success_speed': 0.2,          # Max relative speed for success
            'max_steps': 3000,             # Maximum episode length
            'fuel_capacity': 1.0,          # Total fuel available
            'fuel_efficiency': 0.002,      # Fuel consumption per thrust unit
            'physics_dt': 0.1,             # Physics time step
        }
        
        print("HELICOPTER Initializing Rescue Docking Training Environment...")
        print(f"   Target approach speed: {self.config['target_approach_speed']} m/s")
        print(f"   Success criteria: {self.config['success_distance']}m, {self.config['success_speed']} m/s")
        self.reset()
        
    def reset(self) -> np.ndarray:
        """Reset environment for new training episode."""
        # Start with satellites drifted apart (simulate post-drift state)
        drift_distance = np.random.uniform(self.config['drift_distance'] * 0.8, 
                                          self.config['drift_distance'] * 1.2)
        
        # Chaser position (AI-controlled)
        angle = np.random.uniform(0, 2 * np.pi)
        self.chaser_position = np.array([
            drift_distance * np.cos(angle),
            drift_distance * np.sin(angle) * 0.3,  # Less Y variation
            np.random.uniform(-1, 1)  # Small Z variation
        ], dtype=np.float32)
        
        # Target position (opposite side, moving toward meeting point)
        self.target_position = np.array([
            -drift_distance * np.cos(angle) * 0.8,  # Not exactly opposite
            -drift_distance * np.sin(angle) * 0.3 + np.random.uniform(-2, 2),
            np.random.uniform(-1, 1)
        ], dtype=np.float32)
        
        # Meeting point (where they should dock)
        self.meeting_point = np.array([
            np.random.uniform(-2, 2),
            np.random.uniform(-2, 2),
            np.random.uniform(-0.5, 0.5)
        ], dtype=np.float32)
        
        # Initial velocities (both moving toward meeting point)
        chaser_to_meeting = self.meeting_point - self.chaser_position
        chaser_direction = chaser_to_meeting / (np.linalg.norm(chaser_to_meeting) + 1e-6)
        self.chaser_velocity = chaser_direction * np.random.uniform(0.05, 0.1)
        
        target_to_meeting = self.meeting_point - self.target_position
        target_direction = target_to_meeting / (np.linalg.norm(target_to_meeting) + 1e-6)
        self.target_velocity = target_direction * self.config['target_approach_speed']
        
        # Mission parameters
        self.fuel = self.config['fuel_capacity']
        self.time_step = 0
        self.episode_start_time = time.time()
        
        return self._get_observation()
    
    def _get_observation(self) -> np.ndarray:
        """Get current state observation for AI agent."""
        # Relative position and velocity
        relative_position = self.target_position - self.chaser_position
        relative_velocity = self.target_velocity - self.chaser_velocity
        
        distance = np.linalg.norm(relative_position)
        relative_speed = np.linalg.norm(relative_velocity)
        
        # Meeting point relative positions
        chaser_to_meeting = self.meeting_point - self.chaser_position
        target_to_meeting = self.meeting_point - self.target_position
        
        # Enhanced observation for rescue docking
        observation = np.array([
            # Basic relative state (6 dims)
            relative_position[0], relative_position[1], relative_position[2],
            relative_velocity[0], relative_velocity[1], relative_velocity[2],
            
            # Distance and speed metrics (2 dims)
            distance, relative_speed,
            
            # Fuel and time progress (2 dims)
            self.fuel,
            self.time_step / self.config['max_steps'],
            
            # Target satellite info (6 dims)
            self.target_position[0], self.target_position[1], self.target_position[2],
            self.target_velocity[0], self.target_velocity[1], self.target_velocity[2],
            
            # Meeting point information (6 dims)
            chaser_to_meeting[0], chaser_to_meeting[1], chaser_to_meeting[2],
            target_to_meeting[0], target_to_meeting[1], target_to_meeting[2],
            
            # Coordination metrics (2 dims)
            np.linalg.norm(chaser_to_meeting),  # Distance to meeting point
            np.linalg.norm(target_to_meeting)   # Target distance to meeting point
        ], dtype=np.float32)
        
        return observation  # 24-dimensional observation
    
    def step(self, action: np.ndarray) -> Tuple[np.ndarray, float, bool, Dict]:
        """Execute one step with AI action and moving target."""
        # Clip and apply AI thrust to chaser
        thrust = np.clip(action, -0.6, 0.6)
        
        # Physics simulation
        dt = self.config['physics_dt']
        
        # Apply thrust to chaser (AI-controlled)
        chaser_acceleration = thrust * 2.5
        self.chaser_velocity += chaser_acceleration * dt
        self.chaser_position += self.chaser_velocity * dt
        
        # Update target satellite movement (moves toward meeting point)
        distance_to_meeting = np.linalg.norm(self.target_position - self.meeting_point)
        
        if distance_to_meeting > 0.5:  # Continue moving toward meeting point
            # Adaptive target speed based on distance to meeting point
            target_speed = self.config['target_approach_speed']
            if distance_to_meeting < 5.0:
                target_speed *= 0.7  # Slow down when close to meeting point
            if distance_to_meeting < 2.0:
                target_speed *= 0.5  # Very slow for final approach
            
            # Update target velocity toward meeting point
            direction_to_meeting = self.meeting_point - self.target_position
            if np.linalg.norm(direction_to_meeting) > 1e-6:
                direction_to_meeting = direction_to_meeting / np.linalg.norm(direction_to_meeting)
                self.target_velocity = direction_to_meeting * target_speed
        else:
            # Target reached meeting point, maintain position
            self.target_velocity *= 0.9  # Gradual slowdown
        
        self.target_position += self.target_velocity * dt
        
        # Update fuel consumption
        fuel_used = np.linalg.norm(thrust) * self.config['fuel_efficiency']
        self.fuel = max(0.0, self.fuel - fuel_used)
        
        # Calculate state
        relative_position = self.target_position - self.chaser_position
        distance = np.linalg.norm(relative_position)
        relative_velocity = self.target_velocity - self.chaser_velocity
        relative_speed = np.linalg.norm(relative_velocity)
        
        # Calculate reward
        reward = self._calculate_rescue_reward(distance, relative_speed, thrust)
        
        # Enhanced termination conditions for better docking detection
        # Primary success: close distance and low relative speed
        primary_success = (distance < self.config['success_distance'] and 
                          relative_speed < self.config['success_speed'])
        
        # Secondary success: very close contact with reasonable speed
        contact_success = (distance < 0.8 and relative_speed < 0.15)
        
        # Combined success criteria
        success = primary_success or contact_success
        
        fuel_depleted = self.fuel <= 0.0
        time_up = self.time_step >= self.config['max_steps']
        collision = distance < 0.5 and relative_speed > 0.8
        
        done = success or fuel_depleted or time_up or collision
        
        # Episode info
        info = {
            'distance': distance,
            'relative_speed': relative_speed,
            'fuel_remaining': self.fuel,
            'success': success,
            'collision': collision,
            'fuel_depleted': fuel_depleted,
            'time_step': self.time_step,
            'chaser_position': self.chaser_position.copy(),
            'target_position': self.target_position.copy(),
            'target_velocity': self.target_velocity.copy(),
            'meeting_point': self.meeting_point.copy(),
            'episode_duration': time.time() - self.episode_start_time,
            'target_distance_to_meeting': np.linalg.norm(self.target_position - self.meeting_point)
        }
        
        self.time_step += 1
        return self._get_observation(), reward, done, info
    
    def _calculate_rescue_reward(self, distance: float, relative_speed: float, thrust: np.ndarray) -> float:
        """Calculate reward specifically for rescue docking scenarios."""
        reward = 0.0
        
        # Distance reward - exponential bonus for getting closer
        if distance < 15.0:
            reward += 3.0 * (15.0 - distance) / 15.0
        if distance < 5.0:
            reward += 8.0 * (5.0 - distance) / 5.0
        if distance < 2.0:
            reward += 15.0 * (2.0 - distance) / 2.0
        
        # Meeting point coordination reward
        chaser_to_meeting = np.linalg.norm(self.chaser_position - self.meeting_point)
        target_to_meeting = np.linalg.norm(self.target_position - self.meeting_point)
        
        # Reward for both satellites approaching meeting point
        if chaser_to_meeting < 10.0:
            reward += 2.0 * (10.0 - chaser_to_meeting) / 10.0
        
        # Bonus when both satellites are close to meeting point
        if chaser_to_meeting < 5.0 and target_to_meeting < 5.0:
            reward += 5.0
        
        # Speed control reward - crucial for moving target scenarios
        if distance > 8.0:
            # Encourage moderate approach speed when far
            optimal_speed = min(0.4, distance * 0.04)
            speed_error = abs(relative_speed - optimal_speed)
            reward += max(0, 2.0 - speed_error * 8.0)
        else:
            # Encourage slow approach when close
            if relative_speed < 0.3:
                reward += 4.0 * (0.3 - relative_speed) / 0.3
            else:
                reward -= relative_speed * 3.0  # Penalty for going too fast
        
        # Fuel efficiency reward
        thrust_magnitude = np.linalg.norm(thrust)
        if thrust_magnitude < 0.2:
            reward += 1.0 * (0.2 - thrust_magnitude) / 0.2
        else:
            reward -= thrust_magnitude * 0.3
        
        # Enhanced docking completion rewards
        if distance < self.config['success_distance'] and relative_speed < self.config['success_speed']:
            reward += 100.0  # Massive success bonus for rescue scenarios
        
        # Progressive docking bonus for getting very close
        if distance < 1.0:
            reward += 25.0 * (1.0 - distance)  # Big bonus for final approach
        if distance < 0.8:
            reward += 35.0 * (0.8 - distance)  # Even bigger bonus for docking contact
        
        # Contact success bonus (alternative docking criteria)
        if distance < 0.8 and relative_speed < 0.15:
            reward += 75.0  # Large contact docking bonus
        
        # Smart collision penalty - only penalize high-speed collisions
        if distance < 0.3 and relative_speed > 0.5:
            reward -= 40.0  # High speed collision penalty
        elif distance < 0.2 and relative_speed > 0.3:
            reward -= 20.0  # Medium speed collision penalty
        # Very gentle contact (distance < 0.5, speed < 0.2) is actually good for docking!
        
        # Time penalty to encourage efficiency
        reward -= 0.02
        
        # Fuel depletion penalty
        if self.fuel <= 0.0:
            reward -= 25.0
        
        return reward

def run_rescue_training_episode(env: RescueDockingTrainingEnvironment, 
                               ai_model = None) -> Dict:
    """Run a single rescue docking training episode."""
    obs = env.reset()
    done = False
    total_reward = 0.0
    step_count = 0
    
    while not done and step_count < env.config['max_steps']:
        if ai_model:
            # Use AI model if provided
            with torch.no_grad():
                obs_tensor = torch.FloatTensor(obs).unsqueeze(0)
                action = ai_model(obs_tensor).squeeze().numpy()
        else:
            # Enhanced physics-based controller for rescue scenarios
            relative_pos = obs[:3]
            relative_vel = obs[3:6]
            distance = obs[6]
            chaser_to_meeting = obs[16:19]
            target_to_meeting = obs[19:22]
            
            # Meeting point guidance - head toward meeting point
            meeting_gain = 0.1 if distance > 10.0 else 0.05
            meeting_control = -chaser_to_meeting * meeting_gain
            
            # Intercept guidance - predict where target will be
            target_vel = obs[13:16]
            if np.linalg.norm(target_vel) > 0.01:
                time_to_intercept = distance / max(np.linalg.norm(relative_vel), 0.1)
                predicted_target_pos = relative_pos + target_vel * time_to_intercept
                intercept_control = -predicted_target_pos * 0.08
            else:
                intercept_control = np.zeros(3)
            
            # Velocity damping
            velocity_gain = 1.0 if distance > 5.0 else 1.5
            velocity_damping = -relative_vel * velocity_gain
            
            # Combine guidance methods
            action = meeting_control + intercept_control + velocity_damping
            action = np.clip(action, -0.6, 0.6)
        
        obs, reward, done, info = env.step(action)
        total_reward += reward
        step_count += 1
    
    return {
        'total_reward': total_reward,
        'steps': step_count,
        'success': info.get('success', False),
        'final_distance': info.get('distance', float('inf')),
        'fuel_remaining': info.get('fuel_remaining', 0.0),
        'episode_duration': info.get('episode_duration', 0.0),
        'target_coordination': info.get('target_distance_to_meeting', float('inf'))
    }

def demonstrate_rescue_training():
    """Demonstrate the rescue docking training environment."""
    print("🚁 RESCUE DOCKING TRAINING ENVIRONMENT DEMONSTRATION")
    print("=" * 80)
    
    # Create rescue training environment
    env = RescueDockingTrainingEnvironment()
    
    # Run demonstration episodes
    episodes = 5
    results = []
    
    print(f"\n🚀 Running {episodes} rescue training episodes...")
    
    for episode in range(episodes):
        print(f"\n📋 Episode {episode + 1}/{episodes}")
        result = run_rescue_training_episode(env)
        results.append(result)
        
        print(f"   Result: {'✅ SUCCESS' if result['success'] else '❌ Failed'}")
        print(f"   Reward: {result['total_reward']:.1f}")
        print(f"   Steps: {result['steps']}")
        print(f"   Final Distance: {result['final_distance']:.3f}m")
        print(f"   Fuel Remaining: {result['fuel_remaining']:.3f}")
        print(f"   Target Coordination: {result['target_coordination']:.3f}m")
        print(f"   Duration: {result['episode_duration']:.2f}s")
    
    # Summary statistics
    successes = sum(1 for r in results if r['success'])
    avg_reward = np.mean([r['total_reward'] for r in results])
    avg_distance = np.mean([r['final_distance'] for r in results])
    avg_coordination = np.mean([r['target_coordination'] for r in results])
    
    print(f"\n📊 RESCUE TRAINING SUMMARY")
    print("=" * 50)
    print(f"Success Rate: {successes}/{episodes} ({successes/episodes*100:.1f}%)")
    print(f"Average Reward: {avg_reward:.1f}")
    print(f"Average Final Distance: {avg_distance:.3f}m")
    print(f"Average Target Coordination: {avg_coordination:.3f}m")
    
    print("\n🎯 RESCUE TRAINING RECOMMENDATIONS:")
    if successes >= episodes * 0.6:
        print("✅ Good rescue scenario performance")
        print("   AI can handle dual-moving-satellite scenarios")
    else:
        print("⚠️ Need more rescue-specific training")
        print("   Focus on moving target interception skills")
    
    print("\n🚁 Rescue Docking Training Environment Ready!")
    print("   Use this to train AI for dual-satellite coordination")
    print("   24-dimensional observations include meeting point guidance")
    
    return env, results

if __name__ == "__main__":
    env, results = demonstrate_rescue_training()
    print(f"\n🎉 Rescue training demonstration complete!")
    print(f"   Environment supports moving target scenarios")
    print(f"   Enhanced for dual-satellite coordination training")
