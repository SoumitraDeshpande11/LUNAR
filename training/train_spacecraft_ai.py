#!/usr/bin/env python3
"""
🚀 SPACECRAFT AI TRAINING - 3 HOUR SESSION
Multi-environment PPO training with drift scenarios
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
        pass  # Ignore errors, will work with ASCII fallbacks
import time
import numpy as np
import torch
import torch.nn as nn
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
from typing import Dict, List, Any
import json
from pathlib import Path

# Add training directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from spacecraft_training_env import SpacecraftDockingEnv, ParallelDockingEnv

# Stable-Baselines3 for PPO
try:
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import SubprocVecEnv, VecNormalize
    from stable_baselines3.common.callbacks import BaseCallback, EvalCallback
    from stable_baselines3.common.logger import configure
    from stable_baselines3.common.env_util import make_vec_env
    from stable_baselines3.common.utils import set_random_seed
except ImportError as e:
    print("❌ Missing dependencies. Install with:")
    print("pip install stable-baselines3[extra] gymnasium torch matplotlib")
    sys.exit(1)


class TrainingProgressCallback(BaseCallback):
    """Custom callback to track training progress and save intermediate models"""
    
    def __init__(self, save_freq: int = 50000, save_path: str = "./models", verbose: int = 1):
        super().__init__(verbose)
        self.save_freq = save_freq
        self.save_path = Path(save_path)
        self.save_path.mkdir(exist_ok=True)
        
        # Training metrics
        self.episode_rewards = []
        self.episode_lengths = []
        self.success_rates = []
        self.drift_encounters = []
        
        # Performance tracking
        self.last_save_step = 0
        self.training_start_time = time.time()
        self.target_duration = 3 * 3600  # 3 hours in seconds
        
        # Best model tracking
        self.best_success_rate = 0.0
        self.best_model_path = None
        
        print(f"📊 Training Progress Callback initialized")
        print(f"   Save frequency: {save_freq:,} steps")
        print(f"   Save path: {save_path}")
        print(f"   Target duration: 3 hours")
    
    def _on_step(self) -> bool:
        # Check if we should save model
        if self.num_timesteps - self.last_save_step >= self.save_freq:
            self.save_intermediate_model()
            self.last_save_step = self.num_timesteps
        
        # Check training time limit
        elapsed_time = time.time() - self.training_start_time
        if elapsed_time >= self.target_duration:
            print(f"\n⏰ 3-hour training limit reached! Stopping training...")
            print(f"   Total steps: {self.num_timesteps:,}")
            print(f"   Training time: {elapsed_time/3600:.2f} hours")
            return False  # Stop training
        
        return True
    
    def _on_rollout_end(self) -> None:
        """Called at the end of each rollout"""
        # Extract episode statistics
        if len(self.model.ep_info_buffer) > 0:
            episode_rewards = [ep_info['r'] for ep_info in self.model.ep_info_buffer]
            episode_lengths = [ep_info['l'] for ep_info in self.model.ep_info_buffer]
            
            self.episode_rewards.extend(episode_rewards)
            self.episode_lengths.extend(episode_lengths)
            
            # Calculate recent performance
            recent_rewards = episode_rewards[-20:] if len(episode_rewards) >= 20 else episode_rewards
            avg_reward = np.mean(recent_rewards) if recent_rewards else 0.0
            
            # Log progress
            elapsed_time = time.time() - self.training_start_time
            remaining_time = self.target_duration - elapsed_time
            
            print(f"\n📈 Training Progress - Step {self.num_timesteps:,}")
            print(f"   Time: {elapsed_time/3600:.2f}h / 3.0h (Remaining: {remaining_time/3600:.2f}h)")
            print(f"   Recent avg reward: {avg_reward:.2f}")
            print(f"   Episodes completed: {len(self.episode_rewards)}")
            
            if len(recent_rewards) >= 10:
                success_rate = sum(1 for r in recent_rewards if r > 40) / len(recent_rewards)
                self.success_rates.append(success_rate)
                print(f"   Recent success rate: {success_rate:.2%}")
                
                # Save best model if performance improved
                if success_rate > self.best_success_rate:
                    self.best_success_rate = success_rate
                    self.save_best_model()
    
    def save_intermediate_model(self):
        """Save intermediate model checkpoint"""
        timestamp = datetime.now().strftime("%H%M%S")
        model_path = self.save_path / f"spacecraft_ai_step_{self.num_timesteps:07d}_{timestamp}.zip"
        
        self.model.save(str(model_path))
        print(f"💾 Saved intermediate model: {model_path.name}")
    
    def save_best_model(self):
        """Save best performing model"""
        model_path = self.save_path / "spacecraft_ai_best.zip"
        self.model.save(str(model_path))
        self.best_model_path = model_path
        
        print(f"🏆 New best model saved! Success rate: {self.best_success_rate:.2%}")
    
    def save_final_model_and_stats(self):
        """Save final model and training statistics"""
        # Save final model
        final_model_path = self.save_path / "spacecraft_ai_final.zip"
        self.model.save(str(final_model_path))
        
        # Save training statistics
        stats = {
            'training_duration_hours': (time.time() - self.training_start_time) / 3600,
            'total_timesteps': self.num_timesteps,
            'total_episodes': len(self.episode_rewards),
            'best_success_rate': self.best_success_rate,
            'final_avg_reward': np.mean(self.episode_rewards[-50:]) if len(self.episode_rewards) >= 50 else np.mean(self.episode_rewards),
            'episode_rewards': self.episode_rewards,
            'success_rates': self.success_rates,
            'timestamp': datetime.now().isoformat()
        }
        
        stats_path = self.save_path / "training_stats.json"
        with open(stats_path, 'w', encoding='utf-8') as f:
            json.dump(stats, f, indent=2)
        
        print(f"📊 Training statistics saved: {stats_path.name}")
        print(f"💾 Final model saved: {final_model_path.name}")
        
        return stats


def make_training_env(env_id: int, enable_drift: bool = True, enable_failure_scenario: bool = False):
    """Create a single training environment"""
    def _init():
        env = SpacecraftDockingEnv(
            env_id=env_id,
            enable_drift=enable_drift,
            enable_failure_scenario=enable_failure_scenario
        )
        return env
    return _init


def create_training_environments(num_envs: int = 5, enable_drift: bool = True, enable_failure_scenario: bool = False):
    """Create vectorized training environments"""
    print(f"🚀 Creating {num_envs} parallel training environments...")
    
    # Create parallel environments using SubprocVecEnv for true parallelism
    env_fns = [make_training_env(i, enable_drift, enable_failure_scenario) for i in range(num_envs)]
    vec_env = SubprocVecEnv(env_fns, start_method='spawn')
    
    # Normalize observations and rewards for stable training
    vec_env = VecNormalize(
        vec_env,
        norm_obs=True,
        norm_reward=True,
        clip_obs=10.0,
        clip_reward=10.0,
        gamma=0.99
    )
    
    print(f"✅ Created vectorized environment with {num_envs} parallel processes")
    print(f"   Observation normalization: Enabled")
    print(f"   Reward normalization: Enabled") 
    print(f"   Drift simulation: {'Enabled' if enable_drift else 'Disabled'}")
    print(f"   Failure scenario (SPADEX-like): {'Enabled' if enable_failure_scenario else 'Disabled'}")
    
    return vec_env


def create_ppo_model(vec_env, learning_rate: float = 3e-4):
    """Create PPO model optimized for spacecraft docking"""
    
    # PPO hyperparameters optimized for continuous control
    model = PPO(
        policy="MlpPolicy",
        env=vec_env,
        learning_rate=learning_rate,
        n_steps=2048,  # Steps per rollout per environment
        batch_size=64,  # Mini-batch size
        n_epochs=10,  # Epochs per rollout
        gamma=0.99,  # Discount factor
        gae_lambda=0.95,  # GAE parameter
        clip_range=0.2,  # PPO clipping parameter
        clip_range_vf=None,  # No value function clipping
        normalize_advantage=True,
        ent_coef=0.01,  # Entropy regularization
        vf_coef=0.5,  # Value function coefficient
        max_grad_norm=0.5,  # Gradient clipping
        target_kl=0.01,  # Target KL divergence for early stopping
        use_sde=False,  # No state-dependent exploration (too complex for this task)
        tensorboard_log="./tensorboard_logs",
        policy_kwargs={
            "net_arch": {
                "pi": [512, 256, 128],  # Policy network architecture
                "vf": [512, 256, 128]   # Value network architecture
            },
            "activation_fn": nn.ReLU,
            "ortho_init": True,
        },
        verbose=1,
        device="auto"  # Use GPU if available
    )
    
    print(f"🧠 Created PPO model with optimized hyperparameters")
    print(f"   Learning rate: {learning_rate}")
    print(f"   Steps per rollout: {model.n_steps * vec_env.num_envs:,}")
    print(f"   Policy network: [512, 256, 128] neurons")
    print(f"   Device: {model.device}")
    
    return model


def train_spacecraft_ai():
    """Main training function - 3 hour session"""
    
    print("🚀" + "="*70)
    print("    SPACECRAFT AI TRAINING - 3 HOUR SESSION")
    print("="*72)
    print(f"Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Target duration: 3 hours")
    print(f"Training environments: 5 parallel")
    print(f"Drift simulation: Enabled")
    print("="*72)
    
    # Set random seeds for reproducibility
    set_random_seed(42)
    
    # Create output directories
    output_dir = Path("./training_results")
    models_dir = output_dir / "models"
    logs_dir = output_dir / "logs"
    
    for dir_path in [output_dir, models_dir, logs_dir]:
        dir_path.mkdir(exist_ok=True)
    
    # Create training environment
    vec_env = create_training_environments(num_envs=5, enable_drift=True, enable_failure_scenario=True)
    
    # Create PPO model
    model = create_ppo_model(vec_env)
    
    # Configure logging
    model.set_logger(configure(str(logs_dir), ["stdout", "csv", "tensorboard"]))
    
    # Create training callback
    callback = TrainingProgressCallback(
        save_freq=25000,  # Save every 25k steps
        save_path=str(models_dir),
        verbose=1
    )
    
    print(f"\n🎯 Starting 3-hour training session...")
    print(f"   Models will be saved to: {models_dir}")
    print(f"   Logs will be saved to: {logs_dir}")
    print(f"   Tensorboard: tensorboard --logdir {logs_dir}")
    
    try:
        # Start training with very high step limit (will be stopped by time callback)
        training_start = time.time()
        
        model.learn(
            total_timesteps=10_000_000,  # Large number, will be limited by time
            callback=callback,
            progress_bar=True,
            tb_log_name="spacecraft_ai_3hr"
        )
        
    except KeyboardInterrupt:
        print(f"\n⚠️ Training interrupted by user")
    except Exception as e:
        print(f"\n❌ Training error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        training_end = time.time()
        training_duration = training_end - training_start
        
        print(f"\n📊 Training session completed!")
        print(f"   Duration: {training_duration/3600:.2f} hours")
        print(f"   Total steps: {model.num_timesteps:,}")
        
        # Save final results
        final_stats = callback.save_final_model_and_stats()
        
        # Create training summary
        create_training_summary(final_stats, models_dir)
        
        # Close environments
        vec_env.close()
        
        print(f"\n✅ Training complete! Check {output_dir} for results")


def create_training_summary(stats: Dict[str, Any], models_dir: Path):
    """Create training summary report"""
    
    summary_path = models_dir / "training_summary.md"
    
    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write("# 🚀 Spacecraft AI Training Summary\n\n")
        f.write(f"**Training Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        f.write("## Training Configuration\n")
        f.write("- **Duration:** 3 hours\n")
        f.write("- **Environments:** 5 parallel\n")
        f.write("- **Algorithm:** PPO (Proximal Policy Optimization)\n")
        f.write("- **Drift Simulation:** Enabled (SPADEX-style)\n")
        f.write("- **Domain Randomization:** Full randomization\n\n")
        
        f.write("## Results\n")
        f.write(f"- **Total Timesteps:** {stats['total_timesteps']:,}\n")
        f.write(f"- **Episodes Completed:** {stats['total_episodes']:,}\n")
        f.write(f"- **Training Duration:** {stats['training_duration_hours']:.2f} hours\n")
        f.write(f"- **Best Success Rate:** {stats['best_success_rate']:.2%}\n")
        f.write(f"- **Final Average Reward:** {stats['final_avg_reward']:.2f}\n\n")
        
        f.write("## Model Files\n")
        f.write("- `spacecraft_ai_final.zip` - Final trained model\n")
        f.write("- `spacecraft_ai_best.zip` - Best performing model\n")
        f.write("- `training_stats.json` - Detailed statistics\n\n")
        
        f.write("## Usage\n")
        f.write("1. Start the AI bridge server: `python ai_bridge_server.py`\n")
        f.write("2. Load the model in the server by replacing the network weights\n")
        f.write("3. Use the 'Python AI' button in the simulation\n\n")
    
    print(f"📄 Training summary saved: {summary_path.name}")


def test_trained_model(model_path: str, num_episodes: int = 10):
    """Test a trained model"""
    print(f"🧪 Testing trained model: {model_path}")
    
    # Create test environment (single env, no drift for initial test)
    test_env = SpacecraftDockingEnv(env_id=999, enable_drift=False)
    
    # Load model
    model = PPO.load(model_path)
    
    successes = 0
    total_reward = 0
    
    for episode in range(num_episodes):
        obs, info = test_env.reset()
        episode_reward = 0
        done = False
        step_count = 0
        
        while not done and step_count < 1000:
            action, _ = model.predict(obs, deterministic=True)
            obs, reward, terminated, truncated, info = test_env.step(action)
            episode_reward += reward
            step_count += 1
            done = terminated or truncated
            
            if step_count % 100 == 0:
                print(f"  Episode {episode+1}, Step {step_count}: Distance={info['distance']:.2f}m, Reward={episode_reward:.1f}")
        
        total_reward += episode_reward
        if info['docked']:
            successes += 1
            print(f"  ✅ Episode {episode+1}: SUCCESS! Reward={episode_reward:.1f}")
        else:
            print(f"  ❌ Episode {episode+1}: Failed. Reward={episode_reward:.1f}")
    
    success_rate = successes / num_episodes
    avg_reward = total_reward / num_episodes
    
    print(f"\n📊 Test Results:")
    print(f"   Success rate: {success_rate:.1%} ({successes}/{num_episodes})")
    print(f"   Average reward: {avg_reward:.2f}")
    
    test_env.close()
    return success_rate, avg_reward


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Train Spacecraft AI")
    parser.add_argument("--test", type=str, help="Test a trained model (provide path)")
    parser.add_argument("--episodes", type=int, default=10, help="Number of test episodes")
    
    args = parser.parse_args()
    
    if args.test:
        test_trained_model(args.test, args.episodes)
    else:
        train_spacecraft_ai()
