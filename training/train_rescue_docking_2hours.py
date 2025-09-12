#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HELICOPTER 2-HOUR INTENSIVE RESCUE DOCKING AI TRAINING
Continuous training script that runs for exactly 2 hours to teach AI
dual-satellite coordination and rescue docking scenarios.
"""

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
import time
import json
import os
from datetime import datetime, timedelta
from collections import deque
import matplotlib.pyplot as plt
from rescue_docking_training import RescueDockingTrainingEnvironment

class RescueDockingAI(nn.Module):
    """Enhanced AI model for rescue docking scenarios."""
    
    def __init__(self, input_dim=24, hidden_dim=512):
        super().__init__()
        
        # Enhanced architecture for dual-satellite coordination (no BatchNorm to avoid small batch issues)
        self.network = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            
            nn.Linear(hidden_dim, hidden_dim//2),
            nn.ReLU(),
            nn.Dropout(0.1),
            
            nn.Linear(hidden_dim//2, hidden_dim//4),
            nn.ReLU(),
            nn.Dropout(0.05),
            
            nn.Linear(hidden_dim//4, hidden_dim//8),
            nn.ReLU(),
            
            nn.Linear(hidden_dim//8, 3),  # Output: [thrust_x, thrust_y, thrust_z]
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

class RescueDockingTrainer:
    """Intensive 2-hour training system for rescue docking AI."""
    
    def __init__(self):
        print("HELICOPTER INITIALIZING 2-HOUR RESCUE DOCKING AI TRAINING")
        print("=" * 80)
        
        # Training configuration
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f"FIRE Training device: {self.device}")
        
        # Initialize AI model
        self.ai_model = RescueDockingAI().to(self.device)
        self.optimizer = optim.Adam(self.ai_model.parameters(), lr=0.001)
        self.scheduler = optim.lr_scheduler.StepLR(self.optimizer, step_size=1000, gamma=0.95)
        
        # Training environments with progressive difficulty
        self.easy_env = RescueDockingTrainingEnvironment({
            'drift_distance': 25.0,
            'target_approach_speed': 0.05,
            'success_distance': 2.0,
            'success_speed': 0.15,
            'max_steps': 4000,
            'fuel_capacity': 1.0,
            'fuel_efficiency': 0.001,
            'physics_dt': 0.1
        })
        
        self.medium_env = RescueDockingTrainingEnvironment({
            'drift_distance': 35.0,
            'target_approach_speed': 0.1,
            'success_distance': 1.5,
            'success_speed': 0.12,
            'max_steps': 3000,
            'fuel_capacity': 1.0,
            'fuel_efficiency': 0.002,
            'physics_dt': 0.1
        })
        
        self.hard_env = RescueDockingTrainingEnvironment({
            'drift_distance': 45.0,
            'target_approach_speed': 0.15,
            'success_distance': 1.2,
            'success_speed': 0.08,
            'max_steps': 2500,
            'fuel_capacity': 1.0,
            'fuel_efficiency': 0.003,
            'physics_dt': 0.1
        })
        
        # Training metrics
        self.training_stats = {
            'episodes': 0,
            'total_reward': 0,
            'successes': 0,
            'best_reward': -float('inf'),
            'recent_rewards': deque(maxlen=100),
            'success_rate_history': [],
            'avg_reward_history': [],
            'learning_phases': []
        }
        
        # Experience replay buffer
        self.replay_buffer = deque(maxlen=50000)
        self.batch_size = 256
        
        print(f"ROBOT AI Model: {sum(p.numel() for p in self.ai_model.parameters()):,} parameters")
        print(f"DISK Replay buffer capacity: {self.replay_buffer.maxlen:,}")
        print(f"ZAP Batch size: {self.batch_size}")
    
    def collect_experience(self, env, episodes=50, exploration_rate=0.1):
        """Collect training experiences from environment."""
        experiences = []
        
        for episode in range(episodes):
            obs = env.reset()
            done = False
            episode_experience = []
            
            while not done:
                # Epsilon-greedy exploration
                if np.random.random() < exploration_rate:
                    action = np.random.uniform(-0.6, 0.6, 3)
                else:
                    with torch.no_grad():
                        obs_tensor = torch.FloatTensor(obs).unsqueeze(0).to(self.device)
                        action = self.ai_model(obs_tensor).cpu().numpy().flatten()
                
                next_obs, reward, done, info = env.step(action)
                
                # Store experience
                episode_experience.append({
                    'obs': obs.copy(),
                    'action': action.copy(),
                    'reward': reward,
                    'next_obs': next_obs.copy(),
                    'done': done
                })
                
                obs = next_obs
            
            # Add episode experiences to buffer
            experiences.extend(episode_experience)
            self.training_stats['episodes'] += 1
            self.training_stats['total_reward'] += sum(exp['reward'] for exp in episode_experience)
            
            if info.get('success', False):
                self.training_stats['successes'] += 1
        
        return experiences
    
    def train_batch(self, experiences):
        """Train AI model on batch of experiences."""
        if len(experiences) < self.batch_size:
            return 0.0
        
        # Sample random batch
        batch_indices = np.random.choice(len(experiences), self.batch_size, replace=False)
        batch = [experiences[i] for i in batch_indices]
        
        # Prepare batch tensors
        obs_batch = torch.FloatTensor([exp['obs'] for exp in batch]).to(self.device)
        action_batch = torch.FloatTensor([exp['action'] for exp in batch]).to(self.device)
        reward_batch = torch.FloatTensor([exp['reward'] for exp in batch]).to(self.device)
        next_obs_batch = torch.FloatTensor([exp['next_obs'] for exp in batch]).to(self.device)
        done_batch = torch.BoolTensor([exp['done'] for exp in batch]).to(self.device)
        
        # Forward pass
        predicted_actions = self.ai_model(obs_batch)
        
        # Compute target actions using reward-weighted learning
        with torch.no_grad():
            next_actions = self.ai_model(next_obs_batch)
            # Use reward as learning signal for action improvement
            reward_weight = torch.tanh(reward_batch / 10.0).unsqueeze(1)
            target_actions = predicted_actions + 0.1 * reward_weight * (action_batch - predicted_actions)
        
        # Loss computation
        loss = nn.MSELoss()(predicted_actions, target_actions)
        
        # Backpropagation
        self.optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.ai_model.parameters(), max_norm=1.0)
        self.optimizer.step()
        self.scheduler.step()
        
        return loss.item()
    
    def evaluate_model(self, env, episodes=20):
        """Evaluate current model performance."""
        self.ai_model.eval()
        total_reward = 0
        successes = 0
        
        with torch.no_grad():
            for _ in range(episodes):
                obs = env.reset()
                done = False
                episode_reward = 0
                
                while not done:
                    obs_tensor = torch.FloatTensor(obs).unsqueeze(0).to(self.device)
                    action = self.ai_model(obs_tensor).cpu().numpy().flatten()
                    obs, reward, done, info = env.step(action)
                    episode_reward += reward
                
                total_reward += episode_reward
                if info.get('success', False):
                    successes += 1
        
        self.ai_model.train()
        avg_reward = total_reward / episodes
        success_rate = successes / episodes
        
        return avg_reward, success_rate
    
    def save_checkpoint(self, phase_name):
        """Save model checkpoint."""
        checkpoint = {
            'model_state_dict': self.ai_model.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'training_stats': self.training_stats,
            'phase': phase_name,
            'timestamp': datetime.now().isoformat()
        }
        
        filename = f"rescue_ai_checkpoint_{phase_name}_{datetime.now().strftime('%H%M%S')}.pth"
        torch.save(checkpoint, filename)
        print(f"DISK Saved checkpoint: {filename}")
        return filename
    
    def train_2_hours(self):
        """Main 2-hour training loop."""
        start_time = time.time()
        end_time = start_time + (2 * 60 * 60)  # 2 hours
        
        print(f"\nROCKET STARTING 2-HOUR INTENSIVE TRAINING")
        print(f"CLOCK Start time: {datetime.now().strftime('%H:%M:%S')}")
        print(f"TARGET End time: {(datetime.now() + timedelta(hours=2)).strftime('%H:%M:%S')}")
        print("=" * 80)
        
        # Phase 1: Easy training (First 40 minutes)
        phase1_end = start_time + (40 * 60)
        print(f"\nGREEN PHASE 1: EASY RESCUE SCENARIOS (40 minutes)")
        print(f"   Target speed: 0.05 m/s, Success distance: 2.0m")
        
        phase_start = time.time()
        while time.time() < phase1_end:
            # Collect experience
            experiences = self.collect_experience(self.easy_env, episodes=20, exploration_rate=0.3)
            self.replay_buffer.extend(experiences)
            
            # Train on collected experience
            if len(self.replay_buffer) > 1000:
                loss = self.train_batch(list(self.replay_buffer))
                
                # Periodic evaluation
                if self.training_stats['episodes'] % 100 == 0:
                    avg_reward, success_rate = self.evaluate_model(self.easy_env, episodes=10)
                    self.training_stats['recent_rewards'].append(avg_reward)
                    self.training_stats['success_rate_history'].append(success_rate)
                    self.training_stats['avg_reward_history'].append(avg_reward)
                    
                    elapsed = time.time() - phase_start
                    remaining = phase1_end - time.time()
                    print(f"   CHART Episode {self.training_stats['episodes']:4d} | "
                          f"Success: {success_rate:.2%} | "
                          f"Reward: {avg_reward:7.1f} | "
                          f"Loss: {loss:.4f} | "
                          f"Time: {remaining/60:.1f}m left")
        
        phase1_checkpoint = self.save_checkpoint("phase1_easy")
        self.training_stats['learning_phases'].append({
            'phase': 'easy', 'episodes': self.training_stats['episodes'],
            'success_rate': self.training_stats['success_rate_history'][-1] if self.training_stats['success_rate_history'] else 0
        })
        
        # Phase 2: Medium training (Next 40 minutes)
        phase2_end = start_time + (80 * 60)
        print(f"\nYELLOW PHASE 2: MEDIUM RESCUE SCENARIOS (40 minutes)")
        print(f"   Target speed: 0.10 m/s, Success distance: 1.5m")
        
        phase_start = time.time()
        while time.time() < phase2_end:
            experiences = self.collect_experience(self.medium_env, episodes=15, exploration_rate=0.2)
            self.replay_buffer.extend(experiences)
            
            if len(self.replay_buffer) > 2000:
                loss = self.train_batch(list(self.replay_buffer))
                
                if self.training_stats['episodes'] % 75 == 0:
                    avg_reward, success_rate = self.evaluate_model(self.medium_env, episodes=10)
                    self.training_stats['recent_rewards'].append(avg_reward)
                    self.training_stats['success_rate_history'].append(success_rate)
                    self.training_stats['avg_reward_history'].append(avg_reward)
                    
                    remaining = phase2_end - time.time()
                    print(f"   CHART Episode {self.training_stats['episodes']:4d} | "
                          f"Success: {success_rate:.2%} | "
                          f"Reward: {avg_reward:7.1f} | "
                          f"Loss: {loss:.4f} | "
                          f"Time: {remaining/60:.1f}m left")
        
        phase2_checkpoint = self.save_checkpoint("phase2_medium")
        self.training_stats['learning_phases'].append({
            'phase': 'medium', 'episodes': self.training_stats['episodes'],
            'success_rate': self.training_stats['success_rate_history'][-1] if self.training_stats['success_rate_history'] else 0
        })
        
        # Phase 3: Hard training (Final 40 minutes)
        print(f"\nRED PHASE 3: HARD RESCUE SCENARIOS (40 minutes)")
        print(f"   Target speed: 0.15 m/s, Success distance: 1.2m")
        
        phase_start = time.time()
        while time.time() < end_time:
            experiences = self.collect_experience(self.hard_env, episodes=10, exploration_rate=0.1)
            self.replay_buffer.extend(experiences)
            
            if len(self.replay_buffer) > 3000:
                loss = self.train_batch(list(self.replay_buffer))
                
                if self.training_stats['episodes'] % 50 == 0:
                    avg_reward, success_rate = self.evaluate_model(self.hard_env, episodes=10)
                    self.training_stats['recent_rewards'].append(avg_reward)
                    self.training_stats['success_rate_history'].append(success_rate)
                    self.training_stats['avg_reward_history'].append(avg_reward)
                    
                    remaining = end_time - time.time()
                    print(f"   CHART Episode {self.training_stats['episodes']:4d} | "
                          f"Success: {success_rate:.2%} | "
                          f"Reward: {avg_reward:7.1f} | "
                          f"Loss: {loss:.4f} | "
                          f"Time: {remaining/60:.1f}m left")
        
        final_checkpoint = self.save_checkpoint("phase3_hard_FINAL")
        self.training_stats['learning_phases'].append({
            'phase': 'hard', 'episodes': self.training_stats['episodes'],
            'success_rate': self.training_stats['success_rate_history'][-1] if self.training_stats['success_rate_history'] else 0
        })
        
        # Final evaluation
        print(f"\nTARGET FINAL EVALUATION ON ALL DIFFICULTY LEVELS")
        print("=" * 60)
        
        easy_reward, easy_success = self.evaluate_model(self.easy_env, episodes=50)
        medium_reward, medium_success = self.evaluate_model(self.medium_env, episodes=50)
        hard_reward, hard_success = self.evaluate_model(self.hard_env, episodes=50)
        
        print(f"GREEN Easy Scenarios:   Success: {easy_success:.1%}, Reward: {easy_reward:.1f}")
        print(f"YELLOW Medium Scenarios: Success: {medium_success:.1%}, Reward: {medium_reward:.1f}")
        print(f"RED Hard Scenarios:   Success: {hard_success:.1%}, Reward: {hard_reward:.1f}")
        
        # Save final results
        results = {
            'training_duration_hours': 2,
            'total_episodes': self.training_stats['episodes'],
            'final_performance': {
                'easy': {'success_rate': easy_success, 'avg_reward': easy_reward},
                'medium': {'success_rate': medium_success, 'avg_reward': medium_reward},
                'hard': {'success_rate': hard_success, 'avg_reward': hard_reward}
            },
            'learning_phases': self.training_stats['learning_phases'],
            'checkpoints': [phase1_checkpoint, phase2_checkpoint, final_checkpoint]
        }
        
        with open(f"rescue_training_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json", 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\nPARTY 2-HOUR TRAINING COMPLETE!")
        print(f"CHART Total Episodes: {self.training_stats['episodes']:,}")
        print(f"TROPHY Best Performance: {max(easy_success, medium_success, hard_success):.1%} success rate")
        print(f"DISK Model saved as: {final_checkpoint}")
        
        return final_checkpoint, results

def main():
    """Run 2-hour rescue docking training."""
    trainer = RescueDockingTrainer()
    
    try:
        final_model, results = trainer.train_2_hours()
        
        print(f"\nCHECK TRAINING SUCCESSFUL!")
        print(f"HELICOPTER Your AI is now trained for rescue docking scenarios!")
        print(f"FOLDER Model file: {final_model}")
        print(f"CHART Results saved with performance metrics")
        
        # Instructions for using trained model
        print(f"\nGAME TO USE YOUR TRAINED AI:")
        print(f"1. Copy {final_model} to your main directory")
        print(f"2. Update ai_bridge_server.py to load this model")
        print(f"3. Run python ai_bridge_server.py")
        print(f"4. Click 'HELICOPTER AI RESCUE DOCKING' in simulation")
        print(f"5. Watch your trained AI perform rescue docking!")
        
    except KeyboardInterrupt:
        print(f"\nWARNING Training interrupted by user")
        print(f"CHART Episodes completed: {trainer.training_stats['episodes']}")
        print(f"DISK Latest checkpoint available")
    except Exception as e:
        print(f"\nX Training error: {e}")
        print(f"CHART Episodes completed: {trainer.training_stats['episodes']}")

if __name__ == "__main__":
    main()
