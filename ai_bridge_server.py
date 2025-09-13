#!/usr/bin/env python3
"""
🚀 AI BRIDGE SERVER - Real-time control of spacecraft simulation
WebSocket server that receives sim state and returns AI thrust commands
"""

import asyncio
import json
import numpy as np
import torch
import torch.nn as nn
import websockets
import time
from datetime import datetime
from typing import Dict, Any, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SpacecraftDockingAI(nn.Module):
    """Enhanced AI for real-time spacecraft docking control"""
    
    def __init__(self):
        super().__init__()
        # Enhanced network architecture for better control
        self.control_net = nn.Sequential(
            nn.Linear(10, 512),    # Input: [pos_x, pos_y, pos_z, vel_x, vel_y, vel_z, distance, speed, fuel, connected]
            nn.ReLU(),
            nn.Dropout(0.05),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Dropout(0.05),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 3),      # Output: [thrust_x, thrust_y, thrust_z]
            nn.Tanh()
        )
        
        # Initialize weights for stable control
        self.apply(self._init_weights)
        
        # Mission state tracking
        self.is_docked = False
        self.docking_counter = 0
        self.docking_threshold_steps = 15
        self.mission_start_time = time.time()
        
        logger.info(f"🤖 AI initialized with {sum(p.numel() for p in self.parameters()):,} parameters")
    
    def _init_weights(self, m):
        if isinstance(m, nn.Linear):
            nn.init.xavier_uniform_(m.weight, gain=0.02)  # Very conservative gains
            if m.bias is not None:
                nn.init.constant_(m.bias, 0.0)
    
    def forward(self, obs_tensor):
        return self.control_net(obs_tensor)
    
    def get_control_command(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main AI control logic - returns thrust commands for spacecraft
        Enhanced to handle mutual docking scenarios where both satellites move
        
        Args:
            state: {
                'position': [x, y, z],      # Relative position to target
                'velocity': [vx, vy, vz],   # Spacecraft velocity
                'distance': float,          # Distance to target
                'fuel': float,              # Fuel remaining (0-1)
                'connected': bool,          # Whether physically connected to target
                'timestamp': float,         # Simulation timestamp
                # Enhanced mutual docking fields:
                'chaser': {'position': [x,y,z], 'velocity': [vx,vy,vz]} (optional)
                'target': {'position': [x,y,z], 'velocity': [vx,vy,vz], 'is_moving': bool} (optional)
                'scenario': {'type': str, 'meeting_point': [x,y,z], 'both_moving': bool} (optional)
            }
        
        Returns:
            {
                'thrust': [tx, ty, tz],     # Thrust commands
                'status': str,              # Status message
                'docked': bool,             # Whether successfully docked
                'mission_complete': bool    # Whether mission is complete
            }
        """
        try:
            # Parse enhanced state with mutual docking support
            pos = np.array(state['position'], dtype=np.float32)
            vel = np.array(state['velocity'], dtype=np.float32)
            distance = float(state['distance'])
            fuel = float(state['fuel'])
            connected = bool(state['connected'])
            speed = np.linalg.norm(vel)
            
            # Extract mutual docking information if available
            is_mutual_docking = False
            is_rescue_scenario = False
            target_velocity = np.zeros(3)
            target_moving = False
            meeting_point = None
            
            if 'scenario' in state and state['scenario']:
                scenario = state['scenario']
                is_mutual_docking = scenario.get('both_moving', False)
                is_rescue_scenario = scenario.get('type') == 'rescue_docking'
                if scenario.get('meeting_point'):
                    meeting_point = np.array(scenario['meeting_point'], dtype=np.float32)
            
            if 'target' in state and state['target']:
                target_info = state['target']
                if 'velocity' in target_info:
                    target_velocity = np.array(target_info['velocity'], dtype=np.float32)
                target_moving = target_info.get('is_moving', False)
            
            # Check docking success criteria
            docking_criteria = {
                'distance_ok': bool(distance < 1.5),
                'speed_ok': bool(speed < 0.15),
                'connected': bool(connected)
            }
            
            # Update docking state
            if all(docking_criteria.values()):
                self.docking_counter += 1
                if self.docking_counter >= self.docking_threshold_steps:
                    self.is_docked = True
            else:
                self.docking_counter = 0
                if distance > 3.0:  # Reset if we drift too far
                    self.is_docked = False
            
            # If successfully docked, maintain position
            if self.is_docked:
                return {
                    'thrust': [0.0, 0.0, 0.0],
                    'status': f'🎉 DOCKING COMPLETE! Stable connection ({self.docking_counter} frames)',
                    'docked': True,
                    'mission_complete': True,
                    'debug': {
                        'distance': float(distance),
                        'speed': float(speed),
                        'connected': connected,
                        'criteria': docking_criteria
                    }
                }
            
            # Create observation tensor
            obs = np.array([
                pos[0], pos[1], pos[2],
                vel[0], vel[1], vel[2],
                distance, speed, fuel,
                1.0 if connected else 0.0
            ], dtype=np.float32)
            
            # Get neural network prediction
            with torch.no_grad():
                obs_tensor = torch.FloatTensor(obs).unsqueeze(0)
                nn_thrust = self.forward(obs_tensor).squeeze().numpy()
            
            # Enhanced physics-based guidance with mutual docking support
            # Position control - stronger when far, gentler when close
            position_gain = 0.12 if distance > 10.0 else 0.06 if distance > 3.0 else 0.02
            position_control = -pos * position_gain
            
            # Enhanced velocity damping for mutual docking and rescue scenarios
            if (is_mutual_docking or is_rescue_scenario) and target_moving:
                # Account for target satellite movement in relative velocity
                relative_velocity = vel - target_velocity
                
                if is_rescue_scenario:
                    # More aggressive control for rescue scenarios
                    velocity_gain = 1.2 if distance > 8.0 else 1.8 if distance > 3.0 else 2.2
                    velocity_damping = -relative_velocity * velocity_gain
                    
                    # Enhanced meeting point guidance for rescue scenarios
                    # Calculate where both satellites should meet (midpoint)
                    if 'chaser' in state and 'target' in state:
                        chaser_pos = np.array(state['chaser']['position'])
                        target_pos = np.array(state['target']['position'])
                        meeting_point = (chaser_pos + target_pos) * 0.5
                        meeting_direction = meeting_point - chaser_pos
                        if np.linalg.norm(meeting_direction) > 0.1:
                            meeting_direction = meeting_direction / np.linalg.norm(meeting_direction)
                            meeting_guidance = meeting_direction * (position_gain * 0.8)
                            position_control += meeting_guidance
                else:
                    # Standard mutual docking control
                    velocity_gain = 0.9 if distance > 5.0 else 1.4 if distance > 2.0 else 1.8
                    velocity_damping = -relative_velocity * velocity_gain
                
                # Add interceptor guidance for moving target
                if distance > 3.0 and np.linalg.norm(target_velocity) > 0.01:
                    # Predict target position for intercept
                    time_to_intercept = distance / max(speed, 0.1)
                    predicted_target_pos = pos + target_velocity * time_to_intercept
                    intercept_strength = 0.8 if is_rescue_scenario else 0.5
                    intercept_guidance = -predicted_target_pos * (position_gain * intercept_strength)
                    position_control += intercept_guidance
            else:
                # Standard velocity damping for stationary target
                velocity_gain = 0.8 if distance > 5.0 else 1.2 if distance > 2.0 else 1.5
                velocity_damping = -vel * velocity_gain
            
            # Combine physics and neural guidance
            physics_thrust = position_control + velocity_damping
            
            # Intelligent blending based on distance with scenario awareness
            scenario_info = ""
            if is_rescue_scenario:
                scenario_info = " [RESCUE]"
            elif is_mutual_docking and target_moving:
                scenario_info = " [Target Moving]"
            
            if distance > 15.0:
                # Long range: balanced approach
                thrust = 0.6 * physics_thrust + 0.4 * nn_thrust
                if is_rescue_scenario:
                    status = f"🚁 AI rescue recovery: {distance:.1f}m - Bringing satellites together"
                else:
                    status = f"🚀 AI long-range approach: {distance:.1f}m{scenario_info}"
            elif distance > 5.0:
                # Medium range: trust physics more
                thrust = 0.8 * physics_thrust + 0.2 * nn_thrust
                if is_rescue_scenario:
                    status = f"🚁 AI rescue approach: {distance:.1f}m - Recovery in progress"
                elif is_mutual_docking and target_moving:
                    target_speed = np.linalg.norm(target_velocity)
                    status = f"🎯 AI intercept approach: {distance:.1f}m, target: {target_speed:.2f}m/s"
                else:
                    status = f"🎯 AI precision approach: {distance:.1f}m, {speed:.3f}m/s"
            elif distance > 2.0:
                # Close range: very gentle
                thrust = 0.9 * physics_thrust + 0.1 * nn_thrust
                thrust *= 0.6  # Reduce magnitude
                if is_rescue_scenario:
                    status = f"🚁 AI rescue close approach: {distance:.2f}m - Almost there!"
                else:
                    status = f"🔧 AI close approach: {distance:.2f}m{scenario_info}"
            else:
                # Final docking: ultra-gentle
                thrust = 0.95 * physics_thrust + 0.05 * nn_thrust
                thrust *= 0.3  # Very gentle
                if is_rescue_scenario:
                    status = f"🚁 AI rescue docking: {distance:.2f}m - Final recovery!"
                elif is_mutual_docking:
                    status = f"🤝 AI mutual docking: {distance:.2f}m (both satellites)"
                else:
                    status = f"🎯 AI final docking: {distance:.2f}m, {speed:.3f}m/s"
            
            # Safety limits based on distance
            if distance > 5.0:
                max_thrust = 0.2
            elif distance > 2.0:
                max_thrust = 0.1
            else:
                max_thrust = 0.04  # Very gentle for final approach
            
            thrust = np.clip(thrust, -max_thrust, max_thrust)
            
            # Emergency braking if approaching too fast
            if distance < 5.0 and speed > 0.4:
                brake_direction = -vel / (speed + 1e-6)
                brake_magnitude = min(0.15, speed * 0.3)
                thrust = brake_direction * brake_magnitude
                status = f"⚠️ AI emergency braking: {speed:.3f}m/s"
            
            # Fuel conservation
            if fuel < 0.4:
                thrust *= 0.6
                status += " [Fuel conserving]"
            elif fuel < 0.2:
                thrust *= 0.3
                status += " [Critical fuel]"
            
            # Connection feedback
            if connected and distance < 2.0:
                status += " [Contact detected - stabilizing]"
            
            return {
                'thrust': [float(x) for x in thrust],
                'status': status,
                'docked': False,
                'mission_complete': False,
                'debug': {
                    'distance': float(distance),
                    'speed': float(speed),
                    'connected': connected,
                    'fuel': float(fuel),
                    'nn_thrust': [float(x) for x in nn_thrust],
                    'physics_thrust': [float(x) for x in physics_thrust],
                    'criteria': docking_criteria,
                    # Enhanced mutual docking debug info
                    'mutual_docking': is_mutual_docking,
                    'target_moving': target_moving,
                    'target_velocity': [float(x) for x in target_velocity] if target_moving else None,
                    'relative_velocity': [float(x) for x in (vel - target_velocity)] if target_moving else [float(x) for x in vel]
                }
            }
            
        except Exception as e:
            logger.error(f"AI control error: {e}")
            return {
                'thrust': [0.0, 0.0, 0.0],
                'status': f'⚠️ AI ERROR: {str(e)}',
                'docked': False,
                'mission_complete': False
            }

class AIBridgeServer:
    """WebSocket server for AI-simulation bridge"""
    
    def __init__(self, host='localhost', port=5001):
        self.host = host
        self.port = port
        self.ai = SpacecraftDockingAI()
        self.clients = set()
        self.stats = {
            'connections': 0,
            'commands_sent': 0,
            'start_time': datetime.now()
        }
        
    async def handle_client(self, websocket):
        """Handle individual client connections"""
        client_addr = websocket.remote_address
        logger.info(f"🔗 Client connected: {client_addr}")
        self.clients.add(websocket)
        self.stats['connections'] += 1
        
        try:
            async for message in websocket:
                try:
                    # Parse incoming state data
                    data = json.loads(message)
                    
                    if data.get('type') == 'state_update':
                        # Get AI control command
                        ai_response = self.ai.get_control_command(data['state'])
                        
                        # Send response back to simulation
                        response = {
                            'type': 'control_command',
                            'command': ai_response,
                            'timestamp': time.time()
                        }
                        
                        await websocket.send(json.dumps(response))
                        self.stats['commands_sent'] += 1
                        
                        # Log occasionally
                        if self.stats['commands_sent'] % 100 == 0:
                            logger.info(f"📊 Commands sent: {self.stats['commands_sent']}, Status: {ai_response['status']}")
                    
                    elif data.get('type') == 'reset':
                        # Reset AI state for new mission
                        self.ai.is_docked = False
                        self.ai.docking_counter = 0
                        self.ai.mission_start_time = time.time()
                        logger.info("🔄 AI state reset for new mission")
                        
                        response = {
                            'type': 'reset_ack',
                            'status': 'AI reset complete'
                        }
                        await websocket.send(json.dumps(response))
                    
                    elif data.get('type') == 'ping':
                        # Health check
                        # Convert datetime to string for JSON serialization
                        stats_copy = self.stats.copy()
                        if 'start_time' in stats_copy:
                            stats_copy['start_time'] = stats_copy['start_time'].isoformat()
                        
                        response = {
                            'type': 'pong',
                            'status': 'AI Bridge Server Online',
                            'stats': stats_copy
                        }
                        await websocket.send(json.dumps(response))
                        
                except json.JSONDecodeError:
                    logger.error(f"Invalid JSON from {client_addr}")
                except Exception as e:
                    logger.error(f"Error processing message from {client_addr}: {e}")
                    
        except websockets.exceptions.ConnectionClosedError:
            logger.info(f"🔌 Client disconnected: {client_addr}")
        except Exception as e:
            logger.error(f"Connection error with {client_addr}: {e}")
        finally:
            self.clients.discard(websocket)
    
    async def start_server(self):
        """Start the WebSocket server"""
        logger.info(f"🚀 Starting AI Bridge Server on {self.host}:{self.port}")
        logger.info("🤖 AI ready for spacecraft control")
        logger.info("📡 Waiting for simulation connection...")
        
        server = await websockets.serve(self.handle_client, self.host, self.port)
        logger.info(f"✅ Server running on ws://{self.host}:{self.port}")
        
        return server

async def main():
    """Main server entry point"""
    server_instance = AIBridgeServer()
    server = await server_instance.start_server()
    
    try:
        # Keep server running
        await server.wait_closed()
    except KeyboardInterrupt:
        logger.info("🛑 Server shutting down...")
        server.close()
        await server.wait_closed()
        logger.info("✅ Server shutdown complete")

if __name__ == "__main__":
    print("🚀 SPACECRAFT AI BRIDGE SERVER")
    print("=" * 50)
    print("Real-time AI control for spacecraft docking simulation")
    print("WebSocket server: ws://localhost:5001")
    print("Press Ctrl+C to stop")
    print("=" * 50)
    
    asyncio.run(main())
