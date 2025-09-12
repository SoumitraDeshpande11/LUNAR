#!/usr/bin/env python3
"""
🚀 SPACECRAFT TRAINING ENVIRONMENT - NEW IMPLEMENTATION
5-parallel environment with drift simulation and domain randomization
Designed specifically for 3-hour training sessions
"""

import numpy as np
import gymnasium as gym
from gymnasium import spaces
import random
import time
from typing import Dict, List, Tuple, Any, Optional


class SpacecraftDockingEnv(gym.Env):
    """
    Enhanced spacecraft docking environment with drift scenarios and domain randomization
    """
    
    def __init__(self, env_id: int = 0, enable_drift: bool = True,
                 enable_failure_scenario: bool = False,
                 failure_trigger_distance: float = 0.8,
                 failure_target_speed: float = 0.05,
                 failure_drift_strength: float = 0.2,
                 # New options
                 log_trajectory: bool = True,
                 failure_deterministic: bool = False,
                 failure_seed: int | None = None):
        super().__init__()
        
        self.env_id = env_id
        self.enable_drift = enable_drift
        
        # SPADEX-like failure scenario controls (target executes late drift)
        self.enable_failure_scenario = enable_failure_scenario
        self.failure_trigger_distance = failure_trigger_distance
        self.failure_target_speed = failure_target_speed
        self.failure_drift_strength = failure_drift_strength
        
        # Trajectory logging and deterministic failure support
        self.log_trajectory = log_trajectory
        self.failure_deterministic = failure_deterministic
        self.failure_seed = failure_seed
        self._fail_rng = np.random.RandomState(failure_seed) if failure_deterministic else None
        
        # Action space: thrust commands [x, y, z] in range [-1, 1]
        self.action_space = spaces.Box(
            low=-1.0, high=1.0, 
            shape=(3,), dtype=np.float32
        )
        
        # Observation space: [rel_pos(3), rel_vel(3), distance(1), speed(1), fuel(1), connected(1)]
        self.observation_space = spaces.Box(
            low=-np.inf, high=np.inf,
            shape=(10,), dtype=np.float32
        )
        
        # Environment parameters
        self.max_steps = 2000
        self.dt = 0.1  # Time step (seconds)
        self.fuel_consumption_rate = 0.002
        self.mass = 1000.0  # kg
        self.max_thrust = 100.0  # N per thruster
        
        # Success criteria
        self.success_distance = 1.0  # meters
        self.success_velocity = 0.1  # m/s
        self.success_maintain_steps = 20  # Must maintain for stability
        
        # Drift simulation parameters (SPADEX-like)
        self.drift_trigger_distance = 2.5  # Trigger drift when within this distance
        self.drift_probability = 0.3  # Probability of drift occurring
        self.drift_velocity = np.array([0.0, 0.0, 0.0])  # Current drift velocity
        self.drift_applied = False
        self.drift_timer = 0.0
        
        # Domain randomization parameters
        self.randomize_params = {
            'initial_distance': (10.0, 50.0),  # Random starting distance
            'initial_velocity': (-0.2, 0.2),  # Random initial velocity components  
            'target_rotation': (0.0, 0.05),  # Target rotation rate
            'fuel_level': (0.6, 1.0),  # Random initial fuel
            'drift_strength': (0.3, 1.2),  # Random drift intensity
            'mass_variation': (0.8, 1.2),  # Mass uncertainty
            'thrust_variation': (0.9, 1.1)  # Thrust uncertainty
        }
        
        # Initialize state
        self.reset()
        
    def reset(self, seed: Optional[int] = None, options: Optional[Dict] = None) -> Tuple[np.ndarray, Dict[str, Any]]:
        """Reset environment with domain randomization"""
        
        if seed is not None:
            np.random.seed(seed)
            random.seed(seed)
        
        # Domain randomization
        params = {}
        for param, (low, high) in self.randomize_params.items():
            params[param] = np.random.uniform(low, high)
        
        # Initialize spacecraft state with randomization
        distance_range = params['initial_distance']
        angle = np.random.uniform(0, 2 * np.pi)  # Random approach angle
        
        # Position: random distance and angle
        self.position = np.array([
            distance_range * np.cos(angle),
            distance_range * np.sin(angle),
            np.random.uniform(-2.0, 2.0)  # Some Z variation
        ], dtype=np.float32)
        
        # Velocity: small random initial velocity
        self.velocity = np.array([
            np.random.uniform(-params['initial_velocity'], params['initial_velocity']),
            np.random.uniform(-params['initial_velocity'], params['initial_velocity']),
            np.random.uniform(-params['initial_velocity'], params['initial_velocity'])
        ], dtype=np.float32)
        
        # Target and meeting point setup
        if self.enable_failure_scenario:
            # Choose a meeting point near origin
            self.meeting_point = np.array([
                np.random.uniform(-1.0, 1.0),
                np.random.uniform(-1.0, 1.0),
                np.random.uniform(-0.5, 0.5)
            ], dtype=np.float32)
            
            # Place target on opposite side of agent wrt meeting point
            vec_mp_to_agent = self.position - self.meeting_point
            if np.linalg.norm(vec_mp_to_agent) < 1e-6:
                vec_mp_to_agent = np.array([1.0, 0.0, 0.0], dtype=np.float32)
            vec_mp_to_agent = vec_mp_to_agent / np.linalg.norm(vec_mp_to_agent)
            target_start_distance = np.random.uniform(8.0, 20.0)
            self.target_position = self.meeting_point - vec_mp_to_agent * target_start_distance
            
            # Nominal target velocity toward meeting point
            dir_to_mp = self.meeting_point - self.target_position
            dir_to_mp = dir_to_mp / (np.linalg.norm(dir_to_mp) + 1e-8)
            self.target_velocity = dir_to_mp * self.failure_target_speed
        else:
            # Target (was always at origin); allow slight motion
            self.meeting_point = np.array([0.0, 0.0, 0.0], dtype=np.float32)
            self.target_position = np.array([0.0, 0.0, 0.0], dtype=np.float32)
            self.target_velocity = np.array([
                np.random.uniform(-0.02, 0.02),  # Slight target motion
                np.random.uniform(-0.02, 0.02),
                0.0
            ], dtype=np.float32)
        
        # Target rotation (simulates rotating space station)
        self.target_angular_velocity = params['target_rotation']
        
        # Randomized physical parameters
        self.current_mass = self.mass * params['mass_variation']
        self.current_max_thrust = self.max_thrust * params['thrust_variation']
        self.fuel = params['fuel_level']
        
        # Reset drift state (agent drift)
        self.drift_applied = False
        self.drift_velocity = np.array([0.0, 0.0, 0.0])
        self.drift_timer = 0.0
        self.drift_strength = params['drift_strength']
        
        # Failure mode (target late drift)
        self.failure_triggered = False
        self.failure_timer = 0.0
        self.target_drift_velocity = np.array([0.0, 0.0, 0.0], dtype=np.float32)
        
        # Reset episode state
        self.step_count = 0
        self.success_counter = 0
        self.is_docked = False
        self.episode_reward = 0.0
        self.last_distance = np.linalg.norm(self.position - self.target_position)
        
        # Reset trajectories
        if self.log_trajectory:
            self._traj_chaser = [self.position.copy()]
            self._traj_target = [self.target_position.copy()]
            self._traj_times = [0.0]
        
        observation = self._get_observation()
        info = self._get_info()
        
        return observation, info
    
    def step(self, action: np.ndarray) -> Tuple[np.ndarray, float, bool, bool, Dict[str, Any]]:
        """Execute one time step"""
        
        self.step_count += 1
        
        # Clip and scale action
        thrust_command = np.clip(action, -1.0, 1.0) * self.current_max_thrust
        
        # Calculate fuel consumption
        thrust_magnitude = np.linalg.norm(thrust_command)
        fuel_used = thrust_magnitude * self.fuel_consumption_rate * self.dt
        self.fuel = max(0.0, self.fuel - fuel_used)
        
        # Apply thrust (F = ma, so a = F/m)
        if self.fuel > 0.0:
            acceleration = thrust_command / self.current_mass
        else:
            acceleration = np.array([0.0, 0.0, 0.0])  # No thrust without fuel
        
        # Update spacecraft dynamics
        self.velocity += acceleration * self.dt
        self.position += self.velocity * self.dt
        
        # Update target position (if moving)
        self.target_position += self.target_velocity * self.dt
        
        # Log trajectory
        if self.log_trajectory:
            self._traj_chaser.append(self.position.copy())
            self._traj_target.append(self.target_position.copy())
            self._traj_times.append(self.step_count * self.dt)
        
        # Target failure scenario (late drift causes miss)
        if self.enable_failure_scenario:
            self._update_failure()
        
        # SPADEX-style drift simulation (agent disturbance)
        if self.enable_drift:
            self._update_drift()
        
        # Calculate current state
        distance = np.linalg.norm(self.position - self.target_position)
        speed = np.linalg.norm(self.velocity)
        
        # Connection detection (simple proximity + low speed)
        connected = distance < 1.2 and speed < 0.2
        
        # Success detection with stability requirement
        success_criteria = distance < self.success_distance and speed < self.success_velocity
        if success_criteria and connected:
            self.success_counter += 1
            if self.success_counter >= self.success_maintain_steps:
                self.is_docked = True
        else:
            self.success_counter = 0
        
        # Calculate reward
        reward = self._calculate_reward(distance, speed, thrust_magnitude, connected)
        self.episode_reward += reward
        
        # Check termination conditions
        terminated = self.is_docked  # Success termination
        truncated = (
            self.step_count >= self.max_steps or  # Time limit
            distance > 100.0 or  # Flew too far away
            self.fuel <= 0.0  # Out of fuel
        )
        
        observation = self._get_observation()
        info = self._get_info()
        
        return observation, reward, terminated, truncated, info
    
    def _update_drift(self):
        """Update SPADEX-style drift behavior for the chaser (agent)"""
        current_distance = np.linalg.norm(self.position - self.target_position)
        
        # Check if we should trigger drift
        if (not self.drift_applied and 
            current_distance <= self.drift_trigger_distance and
            np.random.random() < self.drift_probability):
            
            # Trigger drift (simulate thruster malfunction or external disturbance)
            self.drift_applied = True
            
            # Calculate drift direction (away from target + random component)
            to_target = self.target_position - self.position
            if np.linalg.norm(to_target) > 0:
                away_from_target = -to_target / np.linalg.norm(to_target)
            else:
                away_from_target = np.array([1.0, 0.0, 0.0])
            
            # Add random component for realism
            random_component = np.random.normal(0, 0.3, 3)
            drift_direction = away_from_target + random_component
            drift_direction = drift_direction / np.linalg.norm(drift_direction)
            
            # Set drift velocity
            drift_magnitude = self.drift_strength * np.random.uniform(0.2, 0.8)
            self.drift_velocity = drift_direction * drift_magnitude
            
            print(f"[Env {self.env_id}] DRIFT TRIGGERED! Distance: {current_distance:.2f}m, Strength: {drift_magnitude:.3f}m/s")
        
        # Apply drift if active
        if self.drift_applied:
            self.drift_timer += self.dt
            
            # Apply drift force (reduces over time)
            decay_factor = max(0.0, 1.0 - self.drift_timer / 5.0)  # Drift lasts ~5 seconds
            current_drift = self.drift_velocity * decay_factor
            
            self.velocity += current_drift * self.dt * 0.5  # Apply as acceleration
            
            # Stop drift after some time
            if self.drift_timer > 8.0:
                self.drift_applied = False
                self.drift_velocity = np.array([0.0, 0.0, 0.0])
    
    def _update_failure(self):
        """SPADEX-like failure: as both approach a meeting point, the target executes a late drift and moves away,
        preventing docking."""
        # Trigger when target is very near meeting point OR when vehicles are close to each other
        dist_target_to_mp = np.linalg.norm(self.target_position - self.meeting_point)
        dist_chaser_to_target = np.linalg.norm(self.position - self.target_position)
        
        if not self.failure_triggered and (
            dist_target_to_mp <= max(0.5, self.failure_trigger_distance) or
            dist_chaser_to_target <= self.failure_trigger_distance
        ):
            # Trigger the failure: target deviates suddenly
            self.failure_triggered = True
            print(f"[Env {self.env_id}] FAILURE TRIGGERED at step {self.step_count}! Target-to-MP: {dist_target_to_mp:.2f}m, Chaser-to-Target: {dist_chaser_to_target:.2f}m")
            
            # Drift direction: away from the line connecting target->meeting_point plus some randomness
            away_from_mp = self.target_position - self.meeting_point
            if np.linalg.norm(away_from_mp) < 1e-6:
                away_from_mp = np.array([1.0, 0.0, 0.0], dtype=np.float32)
            away_from_mp = away_from_mp / np.linalg.norm(away_from_mp)
            # Use deterministic or stochastic randomness
            if self._fail_rng is not None:
                random_component = self._fail_rng.normal(0, 0.3, 3)
            else:
                random_component = np.random.normal(0, 0.3, 3)
            drift_dir = away_from_mp + random_component
            drift_dir = drift_dir / (np.linalg.norm(drift_dir) + 1e-8)
            
            if self._fail_rng is not None:
                u = self._fail_rng.uniform(0.8, 1.5)
            else:
                u = np.random.uniform(0.8, 1.5)
            drift_mag = np.clip(self.failure_drift_strength * u, 0.05, 0.6)
            self.target_drift_velocity = drift_dir * drift_mag
            
            # Replace the nominal target velocity with drift motion
            self.target_velocity = self.target_drift_velocity
        
        # After triggering, optionally decay/continue for some seconds
        if self.failure_triggered:
            self.failure_timer += self.dt
            # Keep drifting for ~8-12s then keep the target moving slowly away
            if self.failure_timer > 10.0:
                self.target_velocity *= 0.95  # mild decay but still away
        
    def _calculate_reward(self, distance: float, speed: float, thrust_used: float, connected: bool) -> float:
        """Calculate reward function optimized for docking with drift/failure"""
        
        reward = 0.0
        
        # Distance reward (exponential - closer is much better)
        distance_reward = -np.exp(distance / 10.0) + 1.0
        reward += distance_reward * 2.0
        
        # Speed penalty (want to approach slowly)
        if distance < 5.0:  # Only penalize speed when close
            speed_penalty = -speed * speed * 0.5
            reward += speed_penalty
        
        # Fuel efficiency (penalty for excessive thrust)
        fuel_penalty = -(thrust_used / self.current_max_thrust) * 0.1
        reward += fuel_penalty
        
        # Connection bonus
        if connected:
            reward += 1.0
            
        # Approach progress reward
        distance_improvement = self.last_distance - distance
        if distance_improvement > 0:
            reward += distance_improvement * 2.0
        self.last_distance = distance
        
        # Success bonus
        if self.is_docked:
            reward += 50.0  # Big success bonus
            
        # Drift survival bonus (reward for overcoming agent drift)
        if self.drift_applied and distance < self.drift_trigger_distance:
            reward += 0.5  # Small bonus for handling drift
        
        # Failure scenario shaping (slightly penalize chasing too aggressively right before trigger)
        if self.enable_failure_scenario and not self.failure_triggered and distance < (self.failure_trigger_distance + 0.2):
            reward -= 0.1
            
        # Failure penalties
        if distance > 50.0:
            reward -= 10.0  # Penalty for flying away
        if self.fuel <= 0.0:
            reward -= 5.0  # Penalty for running out of fuel
            
        return reward
    
    def _get_observation(self) -> np.ndarray:
        """Get current observation"""
        
        relative_position = self.position - self.target_position
        relative_velocity = self.velocity - self.target_velocity
        distance = np.linalg.norm(relative_position)
        speed = np.linalg.norm(relative_velocity)
        
        # Connection status
        connected = float(distance < 1.2 and speed < 0.2)
        
        obs = np.array([
            relative_position[0], relative_position[1], relative_position[2],
            relative_velocity[0], relative_velocity[1], relative_velocity[2],
            distance, speed, self.fuel, connected
        ], dtype=np.float32)
        
        return obs
    
    def _get_info(self) -> Dict[str, Any]:
        """Get environment info"""
        
        distance = np.linalg.norm(self.position - self.target_position)
        speed = np.linalg.norm(self.velocity)
        
        return {
            'distance': distance,
            'speed': speed,
            'fuel': self.fuel,
            'connected': distance < 1.2 and speed < 0.2,
            'docked': self.is_docked,
            'drift_active': self.drift_applied,
            'failure_triggered': self.failure_triggered,
            'meeting_point': self.meeting_point.copy(),
            'target_position': self.target_position.copy(),
            'target_velocity': self.target_velocity.copy(),
            'success_counter': self.success_counter,
            'episode_reward': self.episode_reward,
            'step_count': self.step_count
        }
    
    def render(self, mode='human'):
        """Simple text rendering for debugging or plot saving when mode=='plot'"""
        if mode == 'human':
            distance = np.linalg.norm(self.position - self.target_position)
            speed = np.linalg.norm(self.velocity)
            drift_status = "🌪️ DRIFT" if self.drift_applied else "✅ STABLE"
            
            print(f"[Env {self.env_id}] Step {self.step_count}: "
                  f"Distance={distance:.2f}m, Speed={speed:.3f}m/s, "
                  f"Fuel={self.fuel:.2f}, {drift_status}")
        elif mode == 'plot':
            # Convenience: save to default path
            self.save_trajectory_plot("./training_results/plots/failure_episode.png")

    
    def save_trajectory_plot(self, path: str):
        """Save a 2D trajectory plot (top-down XY) showing chaser, target, and meeting point"""
        import os
        import matplotlib.pyplot as plt
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if not self.log_trajectory:
            print("[Env] Trajectory logging was disabled; cannot plot.")
            return
        ch = np.array(self._traj_chaser)
        tg = np.array(self._traj_target)
        fig, ax = plt.subplots(figsize=(6,6))
        ax.plot(ch[:,0], ch[:,1], '-', color='tab:blue', label='Chaser')
        ax.plot(tg[:,0], tg[:,1], '-', color='tab:orange', label='Target')
        ax.scatter([self.meeting_point[0]],[self.meeting_point[1]], c='green', marker='*', s=150, label='Meeting point')
        ax.scatter([ch[0,0]],[ch[0,1]], c='tab:blue', marker='o', s=40, label='Chaser start')
        ax.scatter([tg[0,0]],[tg[0,1]], c='tab:orange', marker='o', s=40, label='Target start')
        ax.set_aspect('equal', 'box')
        ax.set_title('Rendezvous Trajectories (Top-Down XY)')
        ax.set_xlabel('X [m]')
        ax.set_ylabel('Y [m]')
        ax.grid(True, alpha=0.3)
        ax.legend(loc='best')
        fig.tight_layout()
        fig.savefig(path, dpi=150)
        plt.close(fig)
        print(f"[Env {self.env_id}] Saved trajectory plot to {path}")
    
class ParallelDockingEnv:
    """
    Parallel wrapper for 5 simultaneous training environments
    """
    
    def __init__(self, num_envs: int = 5):
        self.num_envs = num_envs
        self.envs = [SpacecraftDockingEnv(env_id=i, enable_drift=True) for i in range(num_envs)]
        
        # Environment specs
        self.observation_space = self.envs[0].observation_space
        self.action_space = self.envs[0].action_space
        
        print(f"🚀 Created {num_envs} parallel training environments")
        for i, env in enumerate(self.envs):
            print(f"   Environment {i}: Drift enabled, Domain randomization active")
    
    def reset(self) -> Tuple[List[np.ndarray], List[Dict[str, Any]]]:
        """Reset all environments"""
        observations = []
        infos = []
        
        for env in self.envs:
            obs, info = env.reset()
            observations.append(obs)
            infos.append(info)
            
        return observations, infos
    
    def step(self, actions: List[np.ndarray]) -> Tuple[List[np.ndarray], List[float], List[bool], List[bool], List[Dict[str, Any]]]:
        """Step all environments"""
        observations = []
        rewards = []
        terminateds = []
        truncateds = []
        infos = []
        
        for env, action in zip(self.envs, actions):
            obs, reward, terminated, truncated, info = env.step(action)
            observations.append(obs)
            rewards.append(reward)
            terminateds.append(terminated)
            truncateds.append(truncated)
            infos.append(info)
            
        return observations, rewards, terminateds, truncateds, infos
    
    def close(self):
        """Close all environments"""
        for env in self.envs:
            env.close()


if __name__ == "__main__":
    # Test the environment
    print("🧪 Testing Spacecraft Training Environment")
    
    # Test single environment
    env = SpacecraftDockingEnv(env_id=0, enable_drift=True)
    obs, info = env.reset()
    
    print(f"Observation space: {env.observation_space}")
    print(f"Action space: {env.action_space}")
    print(f"Initial observation shape: {obs.shape}")
    print(f"Initial info: {info}")
    
    # Test a few steps
    for i in range(5):
        action = env.action_space.sample()  # Random action
        obs, reward, terminated, truncated, info = env.step(action)
        env.render()
        
        if terminated or truncated:
            print("Episode ended, resetting...")
            obs, info = env.reset()
    
    env.close()
    
    # Test parallel environments
    print("\n🔥 Testing Parallel Environment")
    parallel_env = ParallelDockingEnv(num_envs=3)
    
    observations, infos = parallel_env.reset()
    print(f"Parallel observations: {len(observations)} environments")
    
    # Test parallel step
    actions = [env.action_space.sample() for _ in range(3)]
    obs, rewards, terminateds, truncateds, infos = parallel_env.step(actions)
    
    print(f"Parallel rewards: {rewards}")
    print(f"Parallel terminateds: {terminateds}")
    
    parallel_env.close()
    print("✅ Environment tests completed!")
