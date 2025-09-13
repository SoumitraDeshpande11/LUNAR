#!/usr/bin/env python3
"""
Simple AI test to debug the issue
"""

import asyncio
import json
import websockets
import time

async def simple_test():
    """Simple test to see what's happening"""
    
    try:
        uri = "ws://localhost:5001"
        async with websockets.connect(uri) as websocket:
            print("✅ Connected to AI Bridge Server!")
            
            # Test simple state
            print("Sending simple state...")
            state = {
                "position": [5.0, 0.0, 0.0],
                "velocity": [0.0, 0.0, 0.0],
                "distance": 5.0,
                "fuel": 1.0,
                "connected": False,
                "timestamp": time.time()
            }
            
            command_msg = {"type": "state_update", "state": state}
            print(f"Sending: {command_msg}")
            
            await websocket.send(json.dumps(command_msg))
            print("✅ Message sent, waiting for response...")
            
            # Add timeout to prevent hanging
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                print(f"✅ Got response: {response}")
                data = json.loads(response)
                print(f"✅ Parsed JSON: {data}")
            except asyncio.TimeoutError:
                print("❌ Timeout waiting for response")
                
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(simple_test())
