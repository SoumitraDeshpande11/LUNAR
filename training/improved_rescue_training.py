#!/usr/bin/env python3
"""
🚁 IMPROVED RESCUE DOCKING TRAINING ENVIRONMENT
Fixed training that actually teaches AI to move toward targets
"""

import numpy as np
import torch
import torch.nn as nn
import time
from datetime import datetime
from typing import Dict, List, Tuple, Optional

class ImprovedRescueDockingTraining:
    """Much better training environment that teaches correct approach behavior."""
    
    def __init__(self, config: Dict = None):
        """Initialize improved training environment."""
        self.config = config or {
            'initial_distance_range': (8.0, 25.0),  # Start distances
            'success_distance': 1.0,                # Success when this close
            'success_speed': 0.15,                  # Max relative speed for success  
            'max_steps': 2000,                      # Episode length
            'fuel_capacity': 1.0,
            'fuel_efficiency': 0.001,
            'physics_dt': 0.05,                     # Smaller time step for stability
            'target_speed_range': (0.02, 0.12),    # Target movement speed
        }
        
        print("HELICOPTER Improved Rescue Docking Training Environment")
        print(f"   Distance range: {self.config['initial_distance_range'][0]}-{self.config['initial_distance_range'][1]}m")
        print(f"   Success criteria: <{self.config['success_distance']}m, <{self.config['success_speed']}m/s")
        self.reset()
        
    def reset(self) -> np.ndarray:
        """Reset for new episode with better initial conditions."""
        # Random initial distance
        distance = np.random.uniform(*self.config['initial_distance_range'])
        
        # Chaser starts at random position around target
        angle = np.random.uniform(0, 2 * np.pi)
        elevation = np.random.uniform(-0.3, 0.3)  # Small elevation variation
        
        self.chaser_position = np.array([
            distance * np.cos(angle),
            distance * np.sin(angle) * 0.5,  # Flatter distribution
            distance * elevation
        ], dtype=np.float32)
        
        # Target starts at origin 
        self.target_position = np.array([0.0, 0.0, 0.0], dtype=np.float32)
        
        # Initial velocities - both moving toward each other slightly
        chaser_speed = np.random.uniform(0.02, 0.08)
        target_speed = np.random.uniform(*self.config['target_speed_range'])
        
        # Chaser has slight velocity toward target
        to_target = self.target_position - self.chaser_position
        to_target_unit = to_target / (np.linalg.norm(to_target) + 1e-6)
        self.chaser_velocity = to_target_unit * chaser_speed + np.random.normal(0, 0.02, 3)
        
        # Target has slight velocity toward chaser
        to_chaser = self.chaser_position - self.target_position
        to_chaser_unit = to_chaser / (np.linalg.norm(to_chaser) + 1e-6)
        self.target_velocity = to_chaser_unit * target_speed + np.random.normal(0, 0.01, 3)
        
        # Mission parameters
        self.fuel = self.config['fuel_capacity']
        self.time_step = 0
        self.episode_start_time = time.time()
        
        return self._get_observation()
    
    def _get_observation(self) -> np.ndarray:
        """Create observation that clearly shows direction to target."""
        # Basic relative state
        relative_position = self.target_position - self.chaser_position  # Vector TO target
        relative_velocity = self.target_velocity - self.chaser_velocity
        
        distance = np.linalg.norm(relative_position)
        relative_speed = np.linalg.norm(relative_velocity)
        
        # Normalize relative position to unit vector (direction to target)
        direction_to_target = relative_position / (distance + 1e-6)
        
        # Create clear 12-dimensional observation
        observation = np.array([
            # Direction to target (3 dims) - MOST IMPORTANT
            direction_to_target[0], direction_to_target[1], direction_to_target[2],
            
            # Distance and speed (2 dims)
            distance / 30.0,  # Normalized distance
            relative_speed / 0.5,  # Normalized speed
            
            # Chaser velocity (3 dims)
            self.chaser_velocity[0], self.chaser_velocity[1], self.chaser_velocity[2],
            
            # Target velocity (3 dims) 
            self.target_velocity[0], self.target_velocity[1], self.target_velocity[2],
            
            # Mission state (1 dim)
            self.fuel
        ], dtype=np.float32)
        
        return observation  # 12-dimensional observation
    
    def step(self, action: np.ndarray) -> Tuple[np.ndarray, float, bool, Dict]:
        """Execute step with correct physics and rewards."""
        # Apply thrust to chaser
        thrust = np.clip(action, -0.5, 0.5)
        dt = self.config['physics_dt']
        
        # Update chaser physics
        chaser_acceleration = thrust * 3.0  # Reasonable thrust-to-acceleration ratio
        self.chaser_velocity += chaser_acceleration * dt
        self.chaser_position += self.chaser_velocity * dt
        
        # Update target movement (simple constant velocity)
        self.target_position += self.target_velocity * dt
        
        # Add slight random perturbation to target
        if np.random.random() < 0.02:  # 2% chance per step
            self.target_velocity += np.random.normal(0, 0.005, 3)
            self.target_velocity = np.clip(self.target_velocity, -0.2, 0.2)
        
        # Calculate current state
        relative_position = self.target_position - self.chaser_position
        distance = np.linalg.norm(relative_position)
        relative_velocity = self.target_velocity - self.chaser_velocity
        relative_speed = np.linalg.norm(relative_velocity)
        
        # Update fuel
        fuel_used = np.linalg.norm(thrust) * self.config['fuel_efficiency']
        self.fuel = max(0.0, self.fuel - fuel_used)
        
        # Calculate reward that teaches correct behavior
        reward = self._calculate_improved_reward(distance, relative_speed, thrust, relative_position)
        
        # Check termination
        success = (distance < self.config['success_distance'] and 
                  relative_speed < self.config['success_speed'])
        
        fuel_out = self.fuel <= 0.0
        time_up = self.time_step >= self.config['max_steps']
        crash = distance < 0.3 and relative_speed > 0.6
        
        done = success or fuel_out or time_up or crash
        
        # Episode info
        info = {
            'distance': distance,
            'relative_speed': relative_speed,
            'fuel_remaining': self.fuel,
            'success': success,
            'crash': crash,
            'fuel_out': fuel_out,
            'time_step': self.time_step,
            'chaser_position': self.chaser_position.copy(),
            'target_position': self.target_position.copy(),
            'relative_position': relative_position.copy()
        }
        
        self.time_step += 1
        return self._get_observation(), reward, done, info
    
    def _calculate_improved_reward(self, distance: float, relative_speed: float, 
                                 thrust: np.ndarray, relative_position: np.ndarray) -> float:
        """Reward function that teaches correct approach behavior."""
        reward = 0.0
        
        # 1. HUGE reward for moving closer to target
        if hasattr(self, 'last_distance'):
            distance_change = self.last_distance - distance
            if distance_change > 0:  # Got closer
                reward += distance_change * 200.0  # MASSIVE reward for approaching
            else:  # Got farther
                reward -= abs(distance_change) * 300.0  # HUGE penalty for moving away
        self.last_distance = distance
        
        # 2. Distance-based reward (exponential bonus for being close)
        reward += 50.0 / (distance + 1.0)  # Higher reward when closer
        
        # 3. Thrust direction reward - reward for thrusting toward target
        if np.linalg.norm(thrust) > 1e-6:
            direction_to_target = relative_position / (np.linalg.norm(relative_position) + 1e-6)
            thrust_direction = thrust / np.linalg.norm(thrust)
            thrust_alignment = np.dot(thrust_direction, direction_to_target)
            
            if thrust_alignment > 0:
                reward += thrust_alignment * 30.0  # Reward for thrusting toward target
            else:
                reward -= abs(thrust_alignment) * 50.0  # Penalty for thrusting away
        
        # 4. Speed control reward
        if distance > 5.0:
            # Encourage reasonable approach speed when far
            optimal_speed = min(0.3, distance * 0.05)
            speed_error = abs(relative_speed - optimal_speed)
            reward += max(0, 10.0 - speed_error * 20.0)
        else:
            # Encourage slow approach when close
            if relative_speed < 0.2:
                reward += (0.2 - relative_speed) * 25.0
        
        # 5. Success bonus
        if distance < self.config['success_distance'] and relative_speed < self.config['success_speed']:
            reward += 500.0  # HUGE success bonus
        
        # 6. Fuel efficiency
        thrust_magnitude = np.linalg.norm(thrust)
        if thrust_magnitude < 0.3:
            reward += (0.3 - thrust_magnitude) * 5.0
        
        # 7. Time penalty (encourage efficiency)
        reward -= 0.5
        
        # 8. Crash penalty
        if distance < 0.3 and relative_speed > 0.6:
            reward -= 200.0
        
        # 9. Fuel penalty
        if self.fuel <= 0.0:
            reward -= 100.0
        
        return reward

class ImprovedDockingAI(nn.Module):
    """Simpler, more focused AI architecture."""
    
    def __init__(self, input_dim=12, hidden_dim=256):
        super().__init__()
        
        # Simpler architecture that's easier to train
        self.network = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.05),
            
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(0.05),
            
            nn.Linear(hidden_dim // 2, hidden_dim // 4),
            nn.ReLU(),
            
            nn.Linear(hidden_dim // 4, 3),  # Output: [thrust_x, thrust_y, thrust_z]
            nn.Tanh()
        )
        
        # Initialize weights for stable learning
        self.apply(self._init_weights)
    
    def _init_weights(self, m):
        if isinstance(m, nn.Linear):
            nn.init.xavier_uniform_(m.weight, gain=0.1)
            if m.bias is not None:
                nn.init.constant_(m.bias, 0.0)
    
    def forward(self, x):
        return self.network(x)

def run_improved_training_episode(env: ImprovedRescueDockingTraining, 
                                ai_model=None) -> Dict:
    """Run single episode with improved environment."""
    obs = env.reset()
    done = False
    total_reward = 0.0
    step_count = 0
    
    while not done and step_count < env.config['max_steps']:
        if ai_model:
            # Use AI model
            with torch.no_grad():
                obs_tensor = torch.FloatTensor(obs).unsqueeze(0)
                action = ai_model(obs_tensor).squeeze().numpy()
        else:
            # Simple physics-based controller for comparison
            direction_to_target = obs[:3]  # First 3 elements are direction to target
            distance = obs[3] * 30.0  # Unnormalize distance
            chaser_vel = obs[5:8]
            
            # Simple proportional controller
            approach_thrust = direction_to_target * min(0.2, distance * 0.01)
            velocity_damping = -chaser_vel * 0.3
            action = approach_thrust + velocity_damping
            action = np.clip(action, -0.5, 0.5)
        
        obs, reward, done, info = env.step(action)
        total_reward += reward
        step_count += 1
    
    return {
        'total_reward': total_reward,
        'steps': step_count,
        'success': info.get('success', False),
        'final_distance': info.get('distance', float('inf')),
        'fuel_remaining': info.get('fuel_remaining', 0.0)
    }
