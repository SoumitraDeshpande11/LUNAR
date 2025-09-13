#!/usr/bin/env python3
"""
Debug satellite movement to see why distance is increasing
"""

import asyncio
import json
import websockets
import time
import numpy as np

async def debug_satellite_movement():
    """Debug the AI movement behavior"""
    print("🔍 DEBUGGING SATELLITE MOVEMENT")
    print("=" * 60)
    
    # Test scenario - satellites getting closer
    initial_state = {
        'type': 'state_update',
        'state': {
            'position': [10.0, 3.0, 1.0],  # Chaser position
            'velocity': [0.2, -0.1, 0.05], # Chaser velocity (moving toward target)
            'distance': 12.0,
            'fuel': 0.9,
            'connected': False,
            'scenario': {
                'type': 'rescue_docking',
                'both_moving': True
            },
            'target': {
                'position': [0.0, 0.0, 0.0],    # Target at origin
                'velocity': [-0.05, 0.02, 0.0], # Target moving slowly toward chaser
                'is_moving': True
            },
            'chaser': {
                'position': [10.0, 3.0, 1.0],
                'velocity': [0.2, -0.1, 0.05]
            }
        }
    }
    
    try:
        async with websockets.connect('ws://localhost:5001') as websocket:
            print("✅ Connected to AI server!")
            print(f"\n🎯 Initial State:")
            print(f"   Chaser Position: {initial_state['state']['position']}")
            print(f"   Target Position: {initial_state['state']['target']['position']}")
            print(f"   Distance: {initial_state['state']['distance']:.1f}m")
            print(f"   Chaser Velocity: {initial_state['state']['velocity']}")
            print(f"   Target Velocity: {initial_state['state']['target']['velocity']}")
            
            # Test AI response
            await websocket.send(json.dumps(initial_state))
            ai_response = await websocket.recv()
            ai_data = json.loads(ai_response)
            
            command = ai_data['command']
            print(f"\n🚁 AI Response:")
            print(f"   Status: {command['status']}")
            print(f"   Thrust: {command['thrust']}")
            print(f"   Model: {'Trained' if command.get('debug', {}).get('trained_model', False) else 'Physics'}")
            
            # Analyze the thrust direction
            thrust = np.array(command['thrust'])
            position = np.array(initial_state['state']['position'])
            target_pos = np.array(initial_state['state']['target']['position'])
            
            # Direction from chaser to target
            to_target = target_pos - position
            to_target_unit = to_target / (np.linalg.norm(to_target) + 1e-6)
            
            # Thrust direction analysis
            thrust_magnitude = np.linalg.norm(thrust)
            if thrust_magnitude > 1e-6:
                thrust_unit = thrust / thrust_magnitude
                dot_product = np.dot(thrust_unit, to_target_unit)
                
                print(f"\n📐 Movement Analysis:")
                print(f"   Vector to target: {to_target}")
                print(f"   Thrust direction: {thrust}")
                print(f"   Thrust toward target: {dot_product:.3f} (1.0=perfect, -1.0=away)")
                
                if dot_product > 0.5:
                    print(f"   ✅ Thrust is pointing toward target!")
                elif dot_product > -0.5:
                    print(f"   ⚠️ Thrust is perpendicular to target direction")
                else:
                    print(f"   ❌ Thrust is pointing AWAY from target!")
            else:
                print(f"   ℹ️ No thrust applied")
            
            # Test multiple scenarios to see pattern
            print(f"\n🔄 Testing multiple distances...")
            
            test_distances = [15.0, 10.0, 5.0, 2.0]
            for dist in test_distances:
                test_state = initial_state.copy()
                # Update position based on distance
                direction = np.array([1.0, 0.5, 0.2])  # Some direction
                direction = direction / np.linalg.norm(direction)
                test_state['state']['position'] = list(direction * dist)
                test_state['state']['distance'] = dist
                
                await websocket.send(json.dumps(test_state))
                response = await websocket.recv()
                response_data = json.loads(response)
                
                cmd = response_data['command']
                thrust_vec = np.array(cmd['thrust'])
                pos_vec = np.array(test_state['state']['position'])
                
                # Check if thrust points toward origin (target)
                thrust_mag = np.linalg.norm(thrust_vec)
                if thrust_mag > 1e-6:
                    thrust_toward_origin = np.dot(thrust_vec, -pos_vec / np.linalg.norm(pos_vec))
                    print(f"   Distance {dist:4.1f}m: Thrust toward target = {thrust_toward_origin:6.3f}")
                else:
                    print(f"   Distance {dist:4.1f}m: No thrust")
                
                time.sleep(0.2)
            
    except Exception as e:
        print(f"❌ Debug failed: {e}")
        return False
    
    return True

if __name__ == "__main__":
    asyncio.run(debug_satellite_movement())
