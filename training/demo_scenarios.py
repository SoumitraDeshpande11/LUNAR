#!/usr/bin/env python3
"""
Demo script showing both normal docking and SPADEX-like failure scenarios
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


def run_normal_scenario(seed: int = 123):
    """Run normal docking scenario (no failure)"""
    print("🟢 NORMAL DOCKING SCENARIO")
    print("=" * 50)
    
    env = SpacecraftDockingEnv(
        env_id=1,
        enable_drift=False,
        enable_failure_scenario=False,  # Normal scenario
        log_trajectory=True,
    )
    
    obs, info = env.reset(seed=seed)
    env.fuel_consumption_rate = 0.0  # Disable for demo
    
    total_reward = 0.0
    for t in range(1500):
        # Simple PD controller
        rel_pos = obs[0:3]
        rel_vel = obs[3:6]
        distance = obs[6]
        
        kp = 0.8 if distance > 5 else 0.2
        kd = 0.15
        action = -kp * rel_pos - kd * rel_vel
        action = np.clip(action, -1.0, 1.0)
        
        obs, reward, terminated, truncated, info = env.step(action)
        total_reward += reward
        
        if t % 50 == 0:
            dist = np.linalg.norm(obs[0:3])
            print(f"  Step {t}: Distance={dist:.2f}m, Docked={info.get('docked', False)}")
        
        if terminated or truncated:
            break
    
    # Save plot
    out_path = "./training_results/plots/normal_docking.png"
    Path(os.path.dirname(out_path)).mkdir(parents=True, exist_ok=True)
    env.save_trajectory_plot(out_path)
    env.close()
    
    print(f"✅ Normal scenario finished in {t+1} steps")
    print(f"   Final distance: {np.linalg.norm(obs[0:3]):.2f}m")
    print(f"   Docked: {info.get('docked', False)}")
    print(f"   Plot saved: {Path(out_path).resolve()}")
    print()


def run_failure_scenario(seed: int = 42):
    """Run SPADEX-like failure scenario"""
    print("🔴 SPADEX-LIKE FAILURE SCENARIO")
    print("=" * 50)
    
    env = SpacecraftDockingEnv(
        env_id=2,
        enable_drift=False,
        enable_failure_scenario=True,  # Enable SPADEX failure
        failure_trigger_distance=2.5,
        failure_target_speed=0.15,
        failure_drift_strength=0.4,
        log_trajectory=True,
        failure_deterministic=True,
        failure_seed=seed,
    )
    
    obs, info = env.reset(seed=seed)
    env.fuel_consumption_rate = 0.0  # Disable for demo
    
    print(f"Starting configuration:")
    print(f"  Chaser start: {env.position}")
    print(f"  Target start: {env.target_position}")
    print(f"  Meeting point: {env.meeting_point}")
    print(f"  Initial distance: {np.linalg.norm(env.position - env.target_position):.2f}m")
    print()
    
    total_reward = 0.0
    for t in range(2000):
        # Simple PD controller
        rel_pos = obs[0:3]
        rel_vel = obs[3:6]
        distance = obs[6]
        
        kp = 1.0 if distance > 10 else 0.3
        kd = 0.2
        action = -kp * rel_pos - kd * rel_vel
        action = np.clip(action, -1.0, 1.0)
        
        obs, reward, terminated, truncated, info = env.step(action)
        total_reward += reward
        
        if t % 100 == 0:
            dist = np.linalg.norm(obs[0:3])
            failure = info.get('failure_triggered', False)
            print(f"  Step {t}: Distance={dist:.2f}m, Failure triggered={failure}")
        
        if terminated or truncated:
            break
    
    # Save plot
    out_path = "./training_results/plots/failure_scenario.png"
    Path(os.path.dirname(out_path)).mkdir(parents=True, exist_ok=True)
    env.save_trajectory_plot(out_path)
    env.close()
    
    print(f"❌ Failure scenario finished in {t+1} steps")
    print(f"   Final distance: {np.linalg.norm(obs[0:3]):.2f}m")
    print(f"   Failure triggered: {info.get('failure_triggered', False)}")
    print(f"   Docked: {info.get('docked', False)}")
    print(f"   Plot saved: {Path(out_path).resolve()}")
    print()


if __name__ == "__main__":
    print("🚀 SPACECRAFT RENDEZVOUS SCENARIOS DEMO")
    print("=" * 70)
    print()
    
    # Run both scenarios
    run_normal_scenario()
    run_failure_scenario()
    
    print("🎯 SUMMARY")
    print("=" * 30)
    print("✅ Normal scenario: Both vehicles successfully dock")
    print("❌ SPADEX failure: Target drifts away preventing docking")
    print()
    print("📊 Trajectory plots saved in ./training_results/plots/")
    print("   - normal_docking.png: Successful rendezvous")
    print("   - failure_scenario.png: SPADEX-like failure")
