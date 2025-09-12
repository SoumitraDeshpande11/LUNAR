#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Proper RL Training for Docking - CPU only with experience replay
"""

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
import time
import random
from datetime import datetime
from collections import deque
from improved_rescue_training import ImprovedRescueDockingTraining, ImprovedDockingAI

class ExperienceBuffer:
    """Simple experience replay buffer."""
    def __init__(self, capacity=50000):
        self.buffer = deque(maxlen=capacity)
    
    def add(self, obs, action, reward, next_obs, done):
        self.buffer.append((obs, action, reward, next_obs, done))
    
    def sample(self, batch_size):
        if len(self.buffer) < batch_size:
            return None
        samples = random.sample(self.buffer, batch_size)
        return zip(*samples)

class ProperRLTrainer:
    """Proper RL trainer with experience replay."""
    
    def __init__(self):
        print("PROPER RL TRAINING - 1 HOUR")
        print("=" * 50)
        
        # Force CPU for stability
        self.device = torch.device('cpu')
        print(f"DEVICE: {self.device}")
        
        # RL components
        self.ai_model = ImprovedDockingAI(input_dim=12, hidden_dim=256)
        self.target_model = ImprovedDockingAI(input_dim=12, hidden_dim=256)
        self.target_model.load_state_dict(self.ai_model.state_dict())
        
        self.optimizer = optim.Adam(self.ai_model.parameters(), lr=0.001)
        self.experience_buffer = ExperienceBuffer()
        
        # Training hyperparameters
        self.epsilon = 0.8  # Start with high exploration
        self.epsilon_min = 0.05
        self.epsilon_decay = 0.995
        self.batch_size = 64
        self.gamma = 0.99
        self.target_update_freq = 500
        
        # Environment with easier parameters
        self.env = ImprovedRescueDockingTraining({
            'initial_distance_range': (5.0, 15.0),  # Closer start
            'success_distance': 2.0,  # Easier success
            'success_speed': 0.2,  # More forgiving speed
            'max_steps': 800,
            'fuel_capacity': 2.0,  # More fuel
            'fuel_efficiency': 0.0005,  # More efficient
            'physics_dt': 0.1,  # Slower physics for stability
            'target_speed_range': (0.02, 0.08)  # Slower targets
        })
        
        self.stats = {
            'episodes': 0,
            'successes': 0,
            'total_reward': 0,
            'best_reward': -float('inf'),
            'recent_rewards': deque(maxlen=100)
        }
        
        print(f"AI MODEL: {sum(p.numel() for p in self.ai_model.parameters()):,} parameters")
        print(f"TARGET MODEL: {sum(p.numel() for p in self.target_model.parameters()):,} parameters")
    
    def select_action(self, obs):
        """Epsilon-greedy action selection."""
        if np.random.random() < self.epsilon:
            # Random exploration - but biased toward reasonable thrust values
            return np.random.uniform(-0.2, 0.2, 3)
        else:
            with torch.no_grad():
                obs_tensor = torch.FloatTensor(obs).unsqueeze(0)
                action = self.ai_model(obs_tensor).squeeze().numpy()
                return np.clip(action, -1.0, 1.0)
    
    def train_from_experience(self):
        """Train the model from experience replay."""
        batch = self.experience_buffer.sample(self.batch_size)
        if batch is None:
            return 0.0
        
        obs_batch, action_batch, reward_batch, next_obs_batch, done_batch = batch
        
        # Convert to tensors
        obs_tensor = torch.FloatTensor(obs_batch)
        action_tensor = torch.FloatTensor(action_batch)
        reward_tensor = torch.FloatTensor(reward_batch)
        next_obs_tensor = torch.FloatTensor(next_obs_batch)
        done_tensor = torch.BoolTensor(done_batch)
        
        # Current Q values
        current_q = self.ai_model(obs_tensor)
        
        # Target Q values
        with torch.no_grad():
            next_q = self.target_model(next_obs_tensor)
            target_q = reward_tensor.unsqueeze(1) + (self.gamma * next_q * ~done_tensor.unsqueeze(1))
        
        # Loss
        loss = nn.MSELoss()(current_q, target_q)
        
        # Update
        self.optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.ai_model.parameters(), 1.0)
        self.optimizer.step()
        
        return loss.item()
    
    def train_1_hour(self):
        """Train for 1 hour with proper RL."""
        start_time = time.time()
        end_time = start_time + (60 * 60)  # 1 hour
        
        print(f"STARTING TRAINING: {datetime.now().strftime('%H:%M:%S')}")
        print("Building experience buffer...")
        
        steps_total = 0
        
        while time.time() < end_time:
            # Episode
            obs = self.env.reset()
            done = False
            episode_reward = 0
            steps = 0
            
            while not done and time.time() < end_time:
                # Select action
                action = self.select_action(obs)
                
                # Environment step
                next_obs, reward, done, info = self.env.step(action)
                episode_reward += reward
                steps += 1
                steps_total += 1
                
                # Store experience
                self.experience_buffer.add(obs, action, reward, next_obs, done)
                
                # Train from experience
                if len(self.experience_buffer.buffer) > self.batch_size:
                    loss = self.train_from_experience()
                
                # Update target network
                if steps_total % self.target_update_freq == 0:
                    self.target_model.load_state_dict(self.ai_model.state_dict())
                
                obs = next_obs
            
            # Episode complete
            self.stats['episodes'] += 1
            self.stats['total_reward'] += episode_reward
            self.stats['recent_rewards'].append(episode_reward)
            
            if episode_reward > self.stats['best_reward']:
                self.stats['best_reward'] = episode_reward
            
            if info.get('success', False):
                self.stats['successes'] += 1
            
            # Decay exploration
            if self.epsilon > self.epsilon_min:
                self.epsilon *= self.epsilon_decay
            
            # Progress update
            if self.stats['episodes'] % 50 == 0:
                remaining = (end_time - time.time()) / 60
                success_rate = self.stats['successes'] / self.stats['episodes']
                avg_reward = sum(self.stats['recent_rewards']) / len(self.stats['recent_rewards'])
                
                print(f"Episode {self.stats['episodes']:4d} | "
                      f"Success: {success_rate:.1%} | "
                      f"Reward: {avg_reward:7.1f} | "
                      f"Best: {self.stats['best_reward']:7.1f} | "
                      f"ε: {self.epsilon:.3f} | "
                      f"Buffer: {len(self.experience_buffer.buffer):5d} | "
                      f"Time: {remaining:.1f}m")
        
        # Save model
        filename = f"improved_ai_model_proper_{datetime.now().strftime('%H%M%S')}.pth"
        checkpoint = {
            'model_state_dict': self.ai_model.state_dict(),
            'target_model_state_dict': self.target_model.state_dict(),
            'training_stats': self.stats,
            'hyperparameters': {
                'epsilon': self.epsilon,
                'batch_size': self.batch_size,
                'gamma': self.gamma
            },
            'timestamp': datetime.now().isoformat()
        }
        torch.save(checkpoint, filename)
        print(f"SAVED: {filename}")
        
        print(f"TRAINING COMPLETE!")
        print(f"Episodes: {self.stats['episodes']}")
        print(f"Successes: {self.stats['successes']}")
        print(f"Success Rate: {self.stats['successes']/max(1, self.stats['episodes']):.1%}")
        print(f"Best Reward: {self.stats['best_reward']:.1f}")
        print(f"Final Epsilon: {self.epsilon:.3f}")
        
        return filename

def main():
    trainer = ProperRLTrainer()
    try:
        model_file = trainer.train_1_hour()
        print(f"Model ready: {model_file}")
    except Exception as e:
        print(f"Training error: {e}")
        import traceback
        traceback.print_exc()
        # Save partial model
        filename = f"improved_ai_model_partial_{datetime.now().strftime('%H%M%S')}.pth"
        torch.save(trainer.ai_model.state_dict(), filename)
        print(f"Partial model saved: {filename}")

if __name__ == "__main__":
    main()
