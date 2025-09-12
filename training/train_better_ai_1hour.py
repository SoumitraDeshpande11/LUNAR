#!/usr/bin/env python3
"""
HELICOPTER 1-HOUR FOCUSED AI TRAINING - FIXED VERSION
Train AI properly to approach targets correctly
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
from improved_rescue_training import ImprovedRescueDockingTraining, ImprovedDockingAI, run_improved_training_episode

class FocusedTrainer:
    """1-hour focused training with improved methods."""
    
    def __init__(self):
        print("HELICOPTER FOCUSED AI TRAINING - 1 HOUR")
        print("=" * 70)
        
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f"FIRE Device: {self.device}")
        
        # Initialize improved AI model (simpler architecture)
        self.ai_model = ImprovedDockingAI(input_dim=12, hidden_dim=256).to(self.device)
        self.optimizer = optim.Adam(self.ai_model.parameters(), lr=0.002)  # Higher learning rate
        
        # Training environments (progressive difficulty)
        self.easy_env = ImprovedRescueDockingTraining({
            'initial_distance_range': (8.0, 15.0),
            'success_distance': 1.2,
            'success_speed': 0.2,
            'max_steps': 1500,
            'target_speed_range': (0.02, 0.08)
        })
        
        self.medium_env = ImprovedRescueDockingTraining({
            'initial_distance_range': (12.0, 22.0),
            'success_distance': 1.0,
            'success_speed': 0.15,
            'max_steps': 2000,
            'target_speed_range': (0.05, 0.12)
        })
        
        self.hard_env = ImprovedRescueDockingTraining({
            'initial_distance_range': (15.0, 30.0),
            'success_distance': 0.8,
            'success_speed': 0.12,
            'max_steps': 2500,
            'target_speed_range': (0.08, 0.15)
        })
        
        # Training stats
        self.stats = {
            'episodes': 0,
            'successes': 0,
            'total_reward': 0,
            'best_reward': -float('inf'),
            'recent_rewards': deque(maxlen=50),
            'success_history': [],
            'reward_history': []
        }
        
        # Experience replay
        self.replay_buffer = deque(maxlen=20000)
        self.batch_size = 128
        
        print(f"ROBOT AI Model: {sum(p.numel() for p in self.ai_model.parameters()):,} parameters")
        print(f"MEMORY Buffer size: {self.replay_buffer.maxlen:,}")
    
    def collect_experience(self, env, episodes=25, exploration=0.15):
        """Collect training experience."""
        experiences = []
        
        for _ in range(episodes):
            obs = env.reset()
            done = False
            episode_experiences = []
            
            while not done:
                # Epsilon-greedy exploration
                if np.random.random() < exploration:
                    action = np.random.uniform(-0.4, 0.4, 3)
                else:
                    with torch.no_grad():
                        obs_tensor = torch.FloatTensor(obs).unsqueeze(0).to(self.device)
                        action = self.ai_model(obs_tensor).cpu().numpy().flatten()
                
                next_obs, reward, done, info = env.step(action)
                
                episode_experiences.append({
                    'obs': obs.copy(),
                    'action': action.copy(), 
                    'reward': reward,
                    'next_obs': next_obs.copy(),
                    'done': done
                })
                
                obs = next_obs
            
            experiences.extend(episode_experiences)
            self.stats['episodes'] += 1
            episode_reward = sum(exp['reward'] for exp in episode_experiences)
            self.stats['total_reward'] += episode_reward
            
            if info.get('success', False):
                self.stats['successes'] += 1
        
        return experiences
    
    def train_on_batch(self, experiences):
        """Train AI on experience batch."""
        if len(experiences) < self.batch_size:
            return 0.0
        
        # Sample batch
        batch_indices = np.random.choice(len(experiences), self.batch_size, replace=False)
        batch = [experiences[i] for i in batch_indices]
        
        # Prepare tensors
        obs_batch = torch.FloatTensor([exp['obs'] for exp in batch]).to(self.device)
        action_batch = torch.FloatTensor([exp['action'] for exp in batch]).to(self.device)
        reward_batch = torch.FloatTensor([exp['reward'] for exp in batch]).to(self.device)
        
        # Forward pass
        predicted_actions = self.ai_model(obs_batch)
        
        # Improved loss function with reward weighting
        with torch.no_grad():
            # Use rewards to weight the importance of actions
            reward_weights = torch.tanh(reward_batch / 100.0).unsqueeze(1)
            target_actions = action_batch * (1.0 + reward_weights * 0.5)
        
        # MSE loss with reward importance weighting
        action_loss = nn.MSELoss()(predicted_actions, target_actions)
        
        # Additional reward prediction loss (helps AI understand good vs bad actions)
        reward_prediction = torch.sum(predicted_actions * action_batch, dim=1)
        reward_loss = nn.MSELoss()(reward_prediction, reward_batch / 100.0)
        
        total_loss = action_loss + 0.1 * reward_loss
        
        # Backpropagation
        self.optimizer.zero_grad()
        total_loss.backward()
        torch.nn.utils.clip_grad_norm_(self.ai_model.parameters(), max_norm=1.0)
        self.optimizer.step()
        
        return total_loss.item()
    
    def evaluate_performance(self, env, episodes=15):
        """Evaluate current AI performance."""
        self.ai_model.eval()
        total_reward = 0
        successes = 0
        
        with torch.no_grad():
            for _ in range(episodes):
                result = run_improved_training_episode(env, self.ai_model)
                total_reward += result['total_reward']
                if result['success']:
                    successes += 1
        
        self.ai_model.train()
        return total_reward / episodes, successes / episodes
    
    def save_model(self, phase_name):
        """Save trained model."""
        checkpoint = {
            'model_state_dict': self.ai_model.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'training_stats': self.stats,
            'phase': phase_name,
            'timestamp': datetime.now().isoformat()
        }
        
        filename = f"improved_ai_model_{phase_name}_{datetime.now().strftime('%H%M%S')}.pth"
        torch.save(checkpoint, filename)
        print(f"DISK Saved: {filename}")
        return filename
    
    def train_1_hour(self):
        """Main 1-hour training loop."""
        start_time = time.time()
        end_time = start_time + (60 * 60)  # 1 hour
        
        print(f"\\nROCKET STARTING 1-HOUR FOCUSED TRAINING")
        print(f"CLOCK Start: {datetime.now().strftime('%H:%M:%S')}")
        print(f"TARGET End: {(datetime.now() + timedelta(hours=1)).strftime('%H:%M:%S')}")
        print("=" * 60)
        
        # Phase 1: Easy training (20 minutes)
        phase1_end = start_time + (20 * 60)
        print(f"\\nGREEN PHASE 1: EASY TRAINING (20 minutes)")
        
        while time.time() < phase1_end:
            # Collect experience
            experiences = self.collect_experience(self.easy_env, episodes=15, exploration=0.25)
            self.replay_buffer.extend(experiences)
            
            # Train on experience
            if len(self.replay_buffer) > 500:
                loss = self.train_on_batch(list(self.replay_buffer))
                
                # Evaluate periodically
                if self.stats['episodes'] % 50 == 0:
                    avg_reward, success_rate = self.evaluate_performance(self.easy_env, 10)
                    self.stats['recent_rewards'].append(avg_reward)
                    self.stats['success_history'].append(success_rate)
                    self.stats['reward_history'].append(avg_reward)
                    
                    remaining = phase1_end - time.time()
                    print(f"   CHART Episode {self.stats['episodes']:4d} | Success: {success_rate:.1%} | Reward: {avg_reward:6.1f} | Loss: {loss:.4f} | Time: {remaining/60:.1f}m")
        
        model1 = self.save_model("phase1_easy")
        
        # Phase 2: Medium training (20 minutes) 
        phase2_end = start_time + (40 * 60)
        print(f"\\nYELLOW PHASE 2: MEDIUM TRAINING (20 minutes)")
        
        while time.time() < phase2_end:
            experiences = self.collect_experience(self.medium_env, episodes=12, exploration=0.15)
            self.replay_buffer.extend(experiences)
            
            if len(self.replay_buffer) > 1000:
                loss = self.train_on_batch(list(self.replay_buffer))
                
                if self.stats['episodes'] % 40 == 0:
                    avg_reward, success_rate = self.evaluate_performance(self.medium_env, 10)
                    self.stats['recent_rewards'].append(avg_reward)
                    self.stats['success_history'].append(success_rate)
                    
                    remaining = phase2_end - time.time()
                    print(f"   CHART Episode {self.stats['episodes']:4d} | Success: {success_rate:.1%} | Reward: {avg_reward:6.1f} | Loss: {loss:.4f} | Time: {remaining/60:.1f}m")
        
        model2 = self.save_model("phase2_medium")
        
        # Phase 3: Hard training (20 minutes)
        print(f"\\nRED PHASE 3: HARD TRAINING (20 minutes)")
        
        while time.time() < end_time:
            experiences = self.collect_experience(self.hard_env, episodes=8, exploration=0.1)
            self.replay_buffer.extend(experiences)
            
            if len(self.replay_buffer) > 1500:
                loss = self.train_on_batch(list(self.replay_buffer))
                
                if self.stats['episodes'] % 30 == 0:
                    avg_reward, success_rate = self.evaluate_performance(self.hard_env, 8)
                    self.stats['recent_rewards'].append(avg_reward)
                    self.stats['success_history'].append(success_rate)
                    
                    remaining = end_time - time.time()
                    print(f"   CHART Episode {self.stats['episodes']:4d} | Success: {success_rate:.1%} | Reward: {avg_reward:6.1f} | Loss: {loss:.4f} | Time: {remaining/60:.1f}m")
        
        final_model = self.save_model("phase3_hard_FINAL")
        
        # Final evaluation
        print(f"\\nTARGET FINAL EVALUATION")
        print("=" * 50)
        
        easy_reward, easy_success = self.evaluate_performance(self.easy_env, 25)
        medium_reward, medium_success = self.evaluate_performance(self.medium_env, 25) 
        hard_reward, hard_success = self.evaluate_performance(self.hard_env, 25)
        
        print(f"GREEN Easy:   Success: {easy_success:.1%}, Reward: {easy_reward:.1f}")
        print(f"YELLOW Medium: Success: {medium_success:.1%}, Reward: {medium_reward:.1f}")
        print(f"RED Hard:     Success: {hard_success:.1%}, Reward: {hard_reward:.1f}")
        
        # Save results
        results = {
            'training_duration_hours': 1,
            'total_episodes': self.stats['episodes'],
            'total_successes': self.stats['successes'],
            'success_rate': self.stats['successes'] / max(1, self.stats['episodes']),
            'final_performance': {
                'easy': {'success_rate': easy_success, 'avg_reward': easy_reward},
                'medium': {'success_rate': medium_success, 'avg_reward': medium_reward},
                'hard': {'success_rate': hard_success, 'avg_reward': hard_reward}
            },
            'models': [model1, model2, final_model]
        }
        
        with open(f"improved_training_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json", 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\\nPARTY 1-HOUR TRAINING COMPLETE!")
        print(f"CHART Episodes: {self.stats['episodes']:,}")
        print(f"TROPHY Successes: {self.stats['successes']:,}")
        print(f"PERCENT Overall Success Rate: {self.stats['successes']/max(1, self.stats['episodes']):.1%}")
        print(f"DISK Best Model: {final_model}")
        
        return final_model, results

def main():
    """Run improved 1-hour training."""
    trainer = FocusedTrainer()
    
    try:
        model_file, results = trainer.train_1_hour()
        
        print(f"\\nCHECK TRAINING SUCCESSFUL!")
        print(f"HELICOPTER AI trained with improved methods!")
        print(f"FOLDER Model: {model_file}")
        print(f"CHART Results saved")
        
        print(f"\\nGAME USAGE INSTRUCTIONS:")
        print(f"1. The model {model_file} is ready to use")
        print(f"2. It will be automatically loaded by ai_bridge_server_trained.py")
        print(f"3. Run the server and test in your simulation!")
        print(f"4. This AI should now move toward targets correctly!")
        
    except KeyboardInterrupt:
        print(f"\\nWARNING Training interrupted")
        print(f"CHART Episodes: {trainer.stats['episodes']}")
        latest_model = trainer.save_model("interrupted")
        print(f"DISK Partial model saved: {latest_model}")

if __name__ == "__main__":
    main()
