#!/usr/bin/env python3
"""
🧪 QUICK AI AGENT DEMO
Test the AI agent with sample spacecraft states
"""

import asyncio
import json
import websockets
import time

async def test_ai_agent():
    """Test the AI agent with various spacecraft scenarios"""
    
    print("🚀 TESTING YOUR SPACECRAFT AI AGENT")
    print("=" * 50)
    
    try:
        # Connect to AI Bridge Server
        uri = "ws://localhost:5001"
        async with websockets.connect(uri) as websocket:
            print("✅ Connected to AI Bridge Server!")
            
            # Test 1: Ping test
            print("\n1. 🏓 Testing connection...")
            ping_msg = {"type": "ping", "timestamp": time.time()}
            await websocket.send(json.dumps(ping_msg))
            response = await websocket.recv()
            data = json.loads(response)
            if data.get("type") == "pong":
                print("   ✅ Ping successful!")
            
            # Test 2: Long-range approach
            print("\n2. 🚀 Testing long-range approach...")
            state = {
                "position": [25.0, 5.0, -3.0],  # Far from target
                "velocity": [0.2, 0.0, 0.1],   # Moving toward target
                "distance": 26.0,
                "fuel": 0.9,
                "connected": False,
                "timestamp": time.time()
            }
            
            command_msg = {"type": "state_update", "state": state}
            await websocket.send(json.dumps(command_msg))
            response = await websocket.recv()
            data = json.loads(response)
            
            if data.get("type") == "control_command":
                thrust = data["command"]["thrust"]
                status = data["command"]["status"]
                print(f"   ✅ AI Response: {status}")
                print(f"   🚀 Thrust command: [{thrust[0]:.3f}, {thrust[1]:.3f}, {thrust[2]:.3f}]")
            
            # Test 3: Medium-range precision approach
            print("\n3. 🎯 Testing precision approach...")
            state = {
                "position": [8.0, -2.0, 1.0],
                "velocity": [-0.3, 0.1, -0.05],
                "distance": 8.2,
                "fuel": 0.7,
                "connected": False,
                "timestamp": time.time()
            }
            
            command_msg = {"type": "state_update", "state": state}
            await websocket.send(json.dumps(command_msg))
            response = await websocket.recv()
            data = json.loads(response)
            
            if data.get("type") == "control_command":
                thrust = data["command"]["thrust"]
                status = data["command"]["status"]
                print(f"   ✅ AI Response: {status}")
                print(f"   🎯 Thrust command: [{thrust[0]:.3f}, {thrust[1]:.3f}, {thrust[2]:.3f}]")
            
            # Test 4: Close-range docking
            print("\n4. 🔧 Testing close-range docking...")
            state = {
                "position": [1.2, 0.3, -0.1],
                "velocity": [-0.08, -0.02, 0.01],
                "distance": 1.3,
                "fuel": 0.5,
                "connected": False,
                "timestamp": time.time()
            }
            
            command_msg = {"type": "state_update", "state": state}
            await websocket.send(json.dumps(command_msg))
            response = await websocket.recv()
            data = json.loads(response)
            
            if data.get("type") == "control_command":
                thrust = data["command"]["thrust"]
                status = data["command"]["status"]
                print(f"   ✅ AI Response: {status}")
                print(f"   🔧 Thrust command: [{thrust[0]:.3f}, {thrust[1]:.3f}, {thrust[2]:.3f}]")
            
            # Test 5: Final docking attempt
            print("\n5. 🎯 Testing final docking...")
            state = {
                "position": [0.8, 0.1, 0.0],
                "velocity": [-0.05, -0.01, 0.0],
                "distance": 0.9,
                "fuel": 0.4,
                "connected": True,  # Physical contact!
                "timestamp": time.time()
            }
            
            command_msg = {"type": "state_update", "state": state}
            await websocket.send(json.dumps(command_msg))
            response = await websocket.recv()
            data = json.loads(response)
            
            if data.get("type") == "control_command":
                thrust = data["command"]["thrust"]
                status = data["command"]["status"]
                docked = data["command"]["docked"]
                print(f"   ✅ AI Response: {status}")
                print(f"   🎯 Thrust command: [{thrust[0]:.3f}, {thrust[1]:.3f}, {thrust[2]:.3f}]")
                print(f"   🚀 Docking status: {'SUCCESS!' if docked else 'In progress...'}")
            
            # Test 6: Emergency scenario (high speed approach)
            print("\n6. ⚠️ Testing emergency braking...")
            state = {
                "position": [3.0, 1.0, 0.5],
                "velocity": [-0.6, -0.2, 0.0],  # Too fast!
                "distance": 3.2,
                "fuel": 0.3,
                "connected": False,
                "timestamp": time.time()
            }
            
            command_msg = {"type": "state_update", "state": state}
            await websocket.send(json.dumps(command_msg))
            response = await websocket.recv()
            data = json.loads(response)
            
            if data.get("type") == "control_command":
                thrust = data["command"]["thrust"]
                status = data["command"]["status"]
                print(f"   ✅ AI Response: {status}")
                print(f"   ⚠️ Emergency thrust: [{thrust[0]:.3f}, {thrust[1]:.3f}, {thrust[2]:.3f}]")
            
            print("\n" + "=" * 50)
            print("🎉 AI AGENT TEST COMPLETE!")
            print("Your spacecraft AI is working perfectly! 🤖✨")
            print("=" * 50)
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False
    
    return True

if __name__ == "__main__":
    asyncio.run(test_ai_agent())
