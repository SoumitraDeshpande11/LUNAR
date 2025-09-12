#!/usr/bin/env python3
"""
🤝 MUTUAL DOCKING TRAINING ENVIRONMENT
Enhanced training environment where both spacecraft move toward each other
This simulates realistic dual-satellite rendezvous scenarios for better AI training
"""

import numpy as np
import torch
import torch.nn as nn
import time
from datetime import datetime
from typing import Dict, List, Tuple, Optional

class MutualDockingTrainingEnvironment:
    """Enhanced training environment for mutual docking scenarios."""
    
    def __init__(self, config: Dict = None):
        """
        Initialize mutual docking training environment.
        
        Args:
            config: Configuration dictionary with environment parameters
        """
        # Default configuration
        self.config = config or {
            'max_distance': 50.0,          # Maximum starting distance
            'min_distance': 10.0,          # Minimum starting distance
            'target_speed_range': (0.05, 0.25),  # Target satellite speed range (m/s)
            'success_distance': 1.2,       # Distance for successful docking
            'success_speed': 0.15,         # Max relative speed for success
            'max_steps': 2500,             # Maximum episode length
            'fuel_capacity': 1.0,          # Total fuel available
            'fuel_efficiency': 0.003,      # Fuel consumption per thrust unit
            'physics_dt': 0.1,             # Physics time step
        }
        
        print("🤝 Initializing Mutual Docking Training Environment...")
        print(f"   Configuration: {self.config}")
        self.reset()
        
    def reset(self) -> np.ndarray:
        """Reset environment for new training episode."""
        # Random starting positions for both satellites
        angle = np.random.uniform(0, 2 * np.pi)
        
        # Chaser (AI-controlled) starting position
        chaser_distance = np.random.uniform(self.config['min_distance'], self.config['max_distance'])
        self.chaser_position = np.array([
            chaser_distance * np.cos(angle),
            chaser_distance * np.sin(angle) * 0.5,  # Less Y variation
            np.random.uniform(-2, 2)  # Small Z variation
        ], dtype=np.float32)
        
        # Target starting position (opposite side)
        target_angle = angle + np.pi + np.random.uniform(-0.5, 0.5)  # Roughly opposite
        target_distance = np.random.uniform(self.config['min_distance'], self.config['max_distance'])
        self.target_position = np.array([
            target_distance * np.cos(target_angle),
            target_distance * np.sin(target_angle) * 0.5,
            np.random.uniform(-2, 2)
        ], dtype=np.float32)
        
        # Meeting point (slightly random offset from origin)
        self.meeting_point = np.array([
            np.random.uniform(-1, 1),
            np.random.uniform(-1, 1),
            np.random.uniform(-0.5, 0.5)
        ], dtype=np.float32)
        
        # Initial velocities toward meeting point
        chaser_to_meeting = self.meeting_point - self.chaser_position
        chaser_direction = chaser_to_meeting / (np.linalg.norm(chaser_to_meeting) + 1e-6)
        chaser_speed = np.random.uniform(0.05, 0.15)
        self.chaser_velocity = chaser_direction * chaser_speed
        
        target_to_meeting = self.meeting_point - self.target_position
        target_direction = target_to_meeting / (np.linalg.norm(target_to_meeting) + 1e-6)
        target_speed = np.random.uniform(*self.config['target_speed_range'])
        self.target_velocity = target_direction * target_speed
        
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
        
        # Enhanced observation with mutual docking information
        observation = np.array([
            # Basic relative state (6 dims)
            relative_position[0], relative_position[1], relative_position[2],
            relative_velocity[0], relative_velocity[1], relative_velocity[2],
            
            # Distance and speed metrics (2 dims)
            distance, relative_speed,
            
            # Fuel and time progress (2 dims)
            self.fuel,
            self.time_step / self.config['max_steps'],
            
            # Enhanced mutual docking info (9 dims)
            self.chaser_position[0], self.chaser_position[1], self.chaser_position[2],
            self.target_position[0], self.target_position[1], self.target_position[2],
            self.target_velocity[0], self.target_velocity[1], self.target_velocity[2],
            
            # Meeting point information (3 dims)
            self.meeting_point[0], self.meeting_point[1], self.meeting_point[2],
        ], dtype=np.float32)
        
        return observation  # 22-dimensional observation
    
    def step(self, action: np.ndarray) -> Tuple[np.ndarray, float, bool, Dict]:
        """Execute one step of the environment with AI action."""
        # Clip and apply AI thrust
        thrust = np.clip(action, -0.8, 0.8)  # Higher thrust limits for mutual docking
        
        # Physics simulation
        dt = self.config['physics_dt']
        
        # Apply thrust to chaser (AI-controlled)
        chaser_acceleration = thrust * 3.0  # Increased thrust power
        self.chaser_velocity += chaser_acceleration * dt
        self.chaser_position += self.chaser_velocity * dt
        
        # Update target satellite movement (continues toward meeting point with small variations)
        if self.time_step < self.config['max_steps'] * 0.7:  # Target moves for 70% of episode
            # Add small random variations to target velocity for realism
            velocity_noise = np.random.normal(0, 0.005, 3)
            self.target_velocity += velocity_noise
            
            # Gradually slow down target as it approaches meeting point
            distance_to_meeting = np.linalg.norm(self.target_position - self.meeting_point)
            if distance_to_meeting < 5.0:
                slowdown_factor = max(0.3, distance_to_meeting / 5.0)
                self.target_velocity *= slowdown_factor
        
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
        reward = self._calculate_reward(distance, relative_speed, thrust)
        
        # Check termination conditions
        success = (distance < self.config['success_distance'] and 
                  relative_speed < self.config['success_speed'])
        
        fuel_depleted = self.fuel <= 0.0
        time_up = self.time_step >= self.config['max_steps']
        collision = distance < 0.5 and relative_speed > 0.5
        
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
            'episode_duration': time.time() - self.episode_start_time
        }
        
        self.time_step += 1
        return self._get_observation(), reward, done, info
    
    def _calculate_reward(self, distance: float, relative_speed: float, thrust: np.ndarray) -> float:
        """Calculate reward for mutual docking training."""
        reward = 0.0
        
        # Distance reward - exponential bonus for getting closer
        if distance < 10.0:
            reward += 2.0 * (10.0 - distance) / 10.0
        if distance < 3.0:
            reward += 5.0 * (3.0 - distance) / 3.0
        if distance < 1.5:
            reward += 10.0 * (1.5 - distance) / 1.5
        
        # Speed control reward - bonus for appropriate relative speed
        if distance > 5.0:
            # Encourage moderate approach speed when far
            optimal_speed = min(0.3, distance * 0.05)
            speed_error = abs(relative_speed - optimal_speed)
            reward += max(0, 1.0 - speed_error * 5.0)
        else:
            # Encourage slow approach when close
            if relative_speed < 0.2:
                reward += 3.0 * (0.2 - relative_speed) / 0.2
            else:
                reward -= relative_speed * 2.0  # Penalty for going too fast
        
        # Fuel efficiency reward
        thrust_magnitude = np.linalg.norm(thrust)
        if thrust_magnitude < 0.3:
            reward += 0.5 * (0.3 - thrust_magnitude) / 0.3
        else:
            reward -= thrust_magnitude * 0.5  # Penalty for excessive thrust
        
        # Success bonus
        if distance < self.config['success_distance'] and relative_speed < self.config['success_speed']:
            reward += 50.0  # Large success bonus
        
        # Collision penalty
        if distance < 0.5 and relative_speed > 0.5:
            reward -= 20.0
        
        # Time penalty to encourage faster completion
        reward -= 0.01
        
        # Fuel depletion penalty
        if self.fuel <= 0.0:
            reward -= 10.0
        
        return reward

def run_mutual_docking_training_episode(env: MutualDockingTrainingEnvironment, 
                                       ai_model = None) -> Dict:
    """Run a single training episode."""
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
            # Simple physics-based controller for testing
            relative_pos = obs[:3]
            relative_vel = obs[3:6]
            distance = obs[6]
            
            # Simple PD controller
            position_gain = 0.15 if distance > 5.0 else 0.08
            velocity_gain = 1.2 if distance > 3.0 else 1.8
            
            action = -relative_pos * position_gain - relative_vel * velocity_gain
            action = np.clip(action, -0.8, 0.8)
        
        obs, reward, done, info = env.step(action)
        total_reward += reward
        step_count += 1
    
    return {
        'total_reward': total_reward,
        'steps': step_count,
        'success': info.get('success', False),
        'final_distance': info.get('distance', float('inf')),
        'fuel_remaining': info.get('fuel_remaining', 0.0),
        'episode_duration': info.get('episode_duration', 0.0)
    }

def demonstrate_mutual_docking_training():
    """Demonstrate the mutual docking training environment."""
    print("🤝 MUTUAL DOCKING TRAINING ENVIRONMENT DEMONSTRATION")
    print("=" * 80)
    
    # Create training environment
    env = MutualDockingTrainingEnvironment()
    
    # Run demonstration episodes
    episodes = 5
    results = []
    
    print(f"\n🚀 Running {episodes} demonstration episodes...")
    
    for episode in range(episodes):
        print(f"\n📋 Episode {episode + 1}/{episodes}")
        result = run_mutual_docking_training_episode(env)
        results.append(result)
        
        print(f"   Result: {'✅ SUCCESS' if result['success'] else '❌ Failed'}")
        print(f"   Reward: {result['total_reward']:.1f}")
        print(f"   Steps: {result['steps']}")
        print(f"   Final Distance: {result['final_distance']:.3f}m")
        print(f"   Fuel Remaining: {result['fuel_remaining']:.3f}")
        print(f"   Duration: {result['episode_duration']:.2f}s")
    
    # Summary statistics
    successes = sum(1 for r in results if r['success'])
    avg_reward = np.mean([r['total_reward'] for r in results])
    avg_distance = np.mean([r['final_distance'] for r in results])
    avg_fuel = np.mean([r['fuel_remaining'] for r in results])
    
    print(f"\n📊 TRAINING ENVIRONMENT SUMMARY")
    print("=" * 50)
    print(f"Success Rate: {successes}/{episodes} ({successes/episodes*100:.1f}%)")
    print(f"Average Reward: {avg_reward:.1f}")
    print(f"Average Final Distance: {avg_distance:.3f}m")
    print(f"Average Fuel Remaining: {avg_fuel:.3f}")
    
    print("\n🎯 TRAINING RECOMMENDATIONS:")
    if successes >= episodes * 0.6:
        print("✅ Environment is suitable for AI training")
        print("   Good balance of challenge and achievability")
    else:
        print("⚠️ Environment may need tuning for better training")
        print("   Consider adjusting reward parameters or constraints")
    
    print("\n🤝 Mutual Docking Training Environment Ready!")
    print("   Use this environment to train your AI for dual-satellite scenarios")
    print("   Both chaser and target satellites move, creating realistic challenges")
    
    return env, results

if __name__ == "__main__":
    env, results = demonstrate_mutual_docking_training()
    print(f"\n🎉 Training environment demonstration complete!")
    print(f"   Environment supports 22-dimensional observations")
    print(f"   Includes both satellite positions and velocities")
    print(f"   Enhanced for mutual docking scenario training")
