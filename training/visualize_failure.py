#!/usr/bin/env python3
"""
Visualize SPADEX-like deterministic failure.
Runs a single episode with deterministic failure and saves a trajectory plot.
"""

# Fix Windows Unicode console issues
import os
import sys
if sys.platform.startswith('win'):
    try:
        os.system('chcp 65001 >nul 2>&1')
        os.environ['PYTHONIOENCODING'] = 'utf-8'
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except:
        pass

from pathlib import Path
import numpy as np

# Local import
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from spacecraft_training_env import SpacecraftDockingEnv


def run_one_episode(seed: int = 42, max_steps: int = 3000, out_path: str = "./training_results/plots/failure_episode.png"):
    env = SpacecraftDockingEnv(
        env_id=0,
        enable_drift=False,  # focus on failure scenario from target, not agent drift
        enable_failure_scenario=True,
        failure_trigger_distance=2.5,  # Trigger at larger distance
        failure_target_speed=0.15,  # Faster approach to meeting point
        failure_drift_strength=0.4,  # Stronger drift for clear visualization
        log_trajectory=True,
        failure_deterministic=True,
        failure_seed=seed,
    )
    
    obs, info = env.reset(seed=seed)
    # Override fuel and disable consumption for demo
    env.fuel = 1.0
    original_consumption = env.fuel_consumption_rate
    env.fuel_consumption_rate = 0.0  # Disable fuel consumption for demo
    total_reward = 0.0
    
    print(f"Starting positions:")
    print(f"  Chaser: {env.position}")
    print(f"  Target: {env.target_position}")
    print(f"  Meeting Point: {env.meeting_point}")
    print(f"  Distance chaser->target: {np.linalg.norm(env.position - env.target_position):.2f}m")
    print()
    
    for t in range(max_steps):
        # Better PD controller with proportional to distance
        rel_pos = obs[0:3]  # chaser - target
        rel_vel = obs[3:6]
        distance = obs[6]  # distance scalar
        
        # Stronger control when farther away
        kp = 1.0 if distance > 10 else 0.3
        kd = 0.2
        action = -kp * rel_pos - kd * rel_vel
        action = np.clip(action, -1.0, 1.0)
        
        obs, reward, terminated, truncated, info = env.step(action)
        total_reward += reward
        
        # Debug output every 20 steps
        if t % 20 == 0:
            dist = np.linalg.norm(obs[0:3])
            fuel = obs[8] if len(obs) > 8 else env.fuel
            print(f"Step {t}: Distance={dist:.2f}m, Fuel={fuel:.2f}, Failure={info.get('failure_triggered', False)}")
        
        if terminated or truncated:
            break
    
    # Restore fuel consumption
    env.fuel_consumption_rate = original_consumption
    
    # Save plot
    Path(os.path.dirname(out_path)).mkdir(parents=True, exist_ok=True)
    env.save_trajectory_plot(out_path)
    env.close()
    print(f"Episode finished in {t+1} steps, total reward={total_reward:.2f}")
    print(f"Failure triggered: {info.get('failure_triggered', False)}")
    print(f"Plot saved at {Path(out_path).resolve()}")


if __name__ == "__main__":
    # Run with default seed for deterministic result
    run_one_episode()

