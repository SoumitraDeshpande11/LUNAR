#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Minimal working AI training - CPU only for stability
"""

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
import time
import json
from datetime import datetime, timedelta
from collections import deque
from improved_rescue_training import ImprovedRescueDockingTraining, ImprovedDockingAI

class MinimalTrainer:
    """Minimal working trainer."""
    
    def __init__(self):
        print("MINIMAL AI TRAINING - 1 HOUR")
        print("=" * 50)
        
        # Force CPU for stability across processes
        self.device = torch.device('cpu')
        print(f"DEVICE: {self.device}")
        
        # Simple AI model
        self.ai_model = ImprovedDockingAI(input_dim=12, hidden_dim=128)  # Smaller model
        self.optimizer = optim.Adam(self.ai_model.parameters(), lr=0.001)
        
        # Simple training environment
        self.env = ImprovedRescueDockingTraining({
            'initial_distance_range': (10.0, 20.0),
            'success_distance': 1.0,
            'success_speed': 0.15,
            'max_steps': 1000,  # Shorter episodes
            'fuel_capacity': 1.0,
            'fuel_efficiency': 0.001,
            'physics_dt': 0.05,
            'target_speed_range': (0.05, 0.1)
        })
        
        self.stats = {
            'episodes': 0,
            'successes': 0,
            'total_reward': 0
        }
        
        print(f"AI MODEL: {sum(p.numel() for p in self.ai_model.parameters()):,} parameters")
    
    def train_1_hour(self):
        """Simple 1-hour training."""
        start_time = time.time()
        end_time = start_time + (60 * 60)  # 1 hour
        
        print(f"STARTING TRAINING: {datetime.now().strftime('%H:%M:%S')}")
        
        while time.time() < end_time:
            # Simple training loop
            obs = self.env.reset()
            done = False
            episode_reward = 0
            
            while not done:
                # Simple policy: random exploration or AI action
                if np.random.random() < 0.2:  # 20% exploration
                    action = np.random.uniform(-0.3, 0.3, 3)
                else:
                    with torch.no_grad():
                        obs_tensor = torch.FloatTensor(obs).unsqueeze(0)
                        action = self.ai_model(obs_tensor).squeeze().numpy()
                
                next_obs, reward, done, info = self.env.step(action)
                episode_reward += reward
                obs = next_obs
                
                # Simple learning update
                if np.random.random() < 0.1:  # Occasional updates
                    obs_tensor = torch.FloatTensor(obs).unsqueeze(0)
                    action_tensor = torch.FloatTensor(action).unsqueeze(0)
                    
                    predicted_action = self.ai_model(obs_tensor)
                    loss = nn.MSELoss()(predicted_action, action_tensor)
                    
                    self.optimizer.zero_grad()
                    loss.backward()
                    self.optimizer.step()
            
            # Update stats
            self.stats['episodes'] += 1
            self.stats['total_reward'] += episode_reward
            if info.get('success', False):
                self.stats['successes'] += 1
            
            # Progress update
            if self.stats['episodes'] % 100 == 0:
                remaining = (end_time - time.time()) / 60
                success_rate = self.stats['successes'] / self.stats['episodes']
                avg_reward = self.stats['total_reward'] / self.stats['episodes']
                print(f"Episode {self.stats['episodes']:4d} | Success: {success_rate:.1%} | Reward: {avg_reward:6.1f} | Time: {remaining:.1f}m")
        
        # Save model
        filename = f"improved_ai_model_minimal_{datetime.now().strftime('%H%M%S')}.pth"
        checkpoint = {
            'model_state_dict': self.ai_model.state_dict(),
            'training_stats': self.stats,
            'timestamp': datetime.now().isoformat()
        }
        torch.save(checkpoint, filename)
        print(f"SAVED: {filename}")
        
        print(f"TRAINING COMPLETE!")
        print(f"Episodes: {self.stats['episodes']}")
        print(f"Successes: {self.stats['successes']}")
        print(f"Success Rate: {self.stats['successes']/max(1, self.stats['episodes']):.1%}")
        
        return filename

def main():
    trainer = MinimalTrainer()
    try:
        model_file = trainer.train_1_hour()
        print(f"Model ready: {model_file}")
    except Exception as e:
        print(f"Training error: {e}")
        # Save partial model anyway
        filename = f"improved_ai_model_partial_{datetime.now().strftime('%H%M%S')}.pth"
        torch.save(trainer.ai_model.state_dict(), filename)
        print(f"Partial model saved: {filename}")

if __name__ == "__main__":
    main()
