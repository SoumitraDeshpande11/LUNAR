#!/usr/bin/env python3
"""
Quick test to verify trained AI server is working properly
"""

import asyncio
import json
import websockets
import time

async def test_ai_server():
    """Test connection to trained AI server"""
    print("🚁 TESTING TRAINED AI SERVER")
    print("=" * 50)
    
    try:
        # Connect to AI server
        print("🔗 Connecting to ws://localhost:5001...")
        async with websockets.connect('ws://localhost:5001') as websocket:
            print("✅ Connected successfully!")
            
            # Test 1: Ping test
            print("\n📡 Testing ping...")
            ping_msg = {
                'type': 'ping',
                'timestamp': time.time()
            }
            await websocket.send(json.dumps(ping_msg))
            
            response = await websocket.recv()
            ping_response = json.loads(response)
            print(f"✅ Ping response: {ping_response['status']}")
            print(f"🤖 Has trained model: {ping_response['has_trained_model']}")
            
            # Test 2: State update for rescue docking scenario
            print("\n🚁 Testing rescue docking AI...")
            test_state = {
                'type': 'state_update',
                'state': {
                    'position': [15.0, 5.0, 2.0],
                    'velocity': [0.1, -0.05, 0.02],
                    'distance': 18.5,
                    'fuel': 0.85,
                    'connected': False,
                    'scenario': {
                        'type': 'rescue_docking',
                        'both_moving': True
                    },
                    'target': {
                        'position': [-2.0, 1.0, -0.5],
                        'velocity': [-0.08, 0.03, 0.01],
                        'is_moving': True
                    },
                    'chaser': {
                        'position': [15.0, 5.0, 2.0],
                        'velocity': [0.1, -0.05, 0.02]
                    }
                }
            }
            
            await websocket.send(json.dumps(test_state))
            
            ai_response = await websocket.recv()
            ai_data = json.loads(ai_response)
            
            command = ai_data['command']
            print(f"✅ AI Response received!")
            print(f"🎯 Status: {command['status']}")
            print(f"🚀 Thrust: {command['thrust']}")
            print(f"🤖 Using trained model: {command.get('debug', {}).get('trained_model', 'Unknown')}")
            print(f"📊 Distance: {command.get('debug', {}).get('distance', 'Unknown'):.1f}m")
            
            # Test 3: Reset test
            print("\n🔄 Testing AI reset...")
            reset_msg = {
                'type': 'reset'
            }
            await websocket.send(json.dumps(reset_msg))
            
            reset_response = await websocket.recv()
            reset_data = json.loads(reset_response)
            print(f"✅ Reset response: {reset_data['status']}")
            
            print("\n🎉 ALL TESTS PASSED!")
            print("🚁 Your trained AI server is working perfectly!")
            print("🎮 Ready for simulation connection!")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("Testing trained AI bridge server...")
    success = asyncio.run(test_ai_server())
    if success:
        print("\n✅ Server test SUCCESSFUL - Ready for simulation!")
    else:
        print("\n❌ Server test FAILED - Check server status")
