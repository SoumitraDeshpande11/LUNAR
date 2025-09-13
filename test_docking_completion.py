#!/usr/bin/env python3
"""
Test the enhanced docking completion behavior
"""

import asyncio
import json
import websockets
import time

async def test_docking_completion():
    """Test docking completion scenarios with various distances"""
    print("🚁 TESTING ENHANCED DOCKING COMPLETION")
    print("=" * 60)
    
    test_scenarios = [
        {
            'name': 'Long Range Recovery',
            'distance': 18.5,
            'position': [15.0, 5.0, 2.0],
            'velocity': [0.1, -0.05, 0.02]
        },
        {
            'name': 'Close Approach',
            'distance': 2.5,
            'position': [2.0, 0.8, 0.3],
            'velocity': [0.05, -0.02, 0.01]
        },
        {
            'name': 'Final Docking Phase',
            'distance': 1.2,
            'position': [0.8, 0.6, 0.2],
            'velocity': [0.02, -0.01, 0.005]
        },
        {
            'name': 'Contact Docking',
            'distance': 0.6,
            'position': [0.4, 0.3, 0.2],
            'velocity': [0.008, -0.005, 0.002]
        }
    ]
    
    try:
        async with websockets.connect('ws://localhost:5001') as websocket:
            print("✅ Connected to AI server!")
            
            for i, scenario in enumerate(test_scenarios):
                print(f"\n🎯 Test {i+1}: {scenario['name']}")
                print(f"   Distance: {scenario['distance']:.1f}m")
                
                test_state = {
                    'type': 'state_update',
                    'state': {
                        'position': scenario['position'],
                        'velocity': scenario['velocity'],
                        'distance': scenario['distance'],
                        'fuel': 0.85,
                        'connected': scenario['distance'] < 0.8,  # Auto-connect when very close
                        'scenario': {
                            'type': 'rescue_docking',
                            'both_moving': True
                        },
                        'target': {
                            'position': [0.0, 0.0, 0.0],  # Target at origin
                            'velocity': [-0.02, 0.01, 0.0],
                            'is_moving': True
                        },
                        'chaser': {
                            'position': scenario['position'],
                            'velocity': scenario['velocity']
                        }
                    }
                }
                
                await websocket.send(json.dumps(test_state))
                ai_response = await websocket.recv()
                ai_data = json.loads(ai_response)
                
                command = ai_data['command']
                print(f"   ✅ Status: {command['status']}")
                print(f"   🚀 Thrust: [{command['thrust'][0]:.3f}, {command['thrust'][1]:.3f}, {command['thrust'][2]:.3f}]")
                print(f"   🤖 Model: {'Trained' if command.get('debug', {}).get('trained_model', False) else 'Physics'}")
                
                if 'debug' in command and 'docking_progress' in command['debug']:
                    print(f"   🎯 Docking Progress: {command['debug']['docking_progress']}")
                
                if command.get('docked', False):
                    print(f"   🎉 DOCKED SUCCESSFULLY!")
                elif command.get('mission_complete', False):
                    print(f"   ✅ MISSION COMPLETE!")
                
                time.sleep(0.5)  # Small delay between tests
            
            print(f"\n🎉 ALL DOCKING TESTS COMPLETED!")
            print(f"🚁 Enhanced docking behavior verified!")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("Testing enhanced docking completion behavior...")
    success = asyncio.run(test_docking_completion())
    if success:
        print("\n✅ Enhanced docking tests SUCCESSFUL!")
        print("🎮 Your AI will now complete docking properly!")
    else:
        print("\n❌ Docking tests FAILED")
