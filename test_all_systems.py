#!/usr/bin/env python3
"""
🧪 QUICK SYSTEM VALIDATION
Test all components before running the full 3-hour training
"""

import sys
import time
import numpy as np
from pathlib import Path

def test_environment():
    """Test the training environment"""
    print("1. 🧪 Testing Training Environment...")
    
    try:
        sys.path.append('./training')
        from spacecraft_training_env import SpacecraftDockingEnv
        
        env = SpacecraftDockingEnv(env_id=0, enable_drift=True)
        obs, info = env.reset()
        
        print(f"   ✅ Environment created successfully")
        print(f"   ✅ Observation shape: {obs.shape}")
        print(f"   ✅ Action space: {env.action_space}")
        
        # Test a few steps with drift
        drift_triggered = False
        for i in range(50):  # Run for more steps to trigger drift
            action = env.action_space.sample()
            obs, reward, terminated, truncated, info = env.step(action)
            
            if info.get('drift_active', False):
                drift_triggered = True
                break
                
            if terminated or truncated:
                obs, info = env.reset()
        
        if drift_triggered:
            print("   ✅ Drift simulation working")
        else:
            print("   ⚠️ Drift not triggered in test (normal, random chance)")
        
        env.close()
        return True
        
    except Exception as e:
        print(f"   ❌ Environment test failed: {e}")
        return False

def test_ai_bridge():
    """Test the AI bridge server"""
    print("2. 🌉 Testing AI Bridge Server...")
    
    try:
        import asyncio
        import websockets
        import json
        import subprocess
        import signal
        import os
        
        # Start server in background
        server_process = subprocess.Popen(
            [sys.executable, "ai_bridge_server.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            preexec_fn=os.setsid if hasattr(os, 'setsid') else None
        )
        
        time.sleep(3)  # Give server time to start
        
        async def test_connection():
            try:
                # Test connection
                uri = "ws://localhost:5001"
                async with websockets.connect(uri) as websocket:
                    print("   ✅ WebSocket connection established")
                    
                    # Test ping
                    ping_msg = {"type": "ping", "timestamp": time.time()}
                    await websocket.send(json.dumps(ping_msg))
                    response = await websocket.recv()
                    data = json.loads(response)
                    
                    if data.get("type") == "pong":
                        print("   ✅ Ping/pong test passed")
                    
                    # Test AI command
                    state = {
                        "position": [10.0, 0.0, 0.0],
                        "velocity": [0.0, 0.0, 0.0],
                        "distance": 10.0,
                        "fuel": 1.0,
                        "connected": False,
                        "timestamp": time.time()
                    }
                    
                    command_msg = {"type": "state_update", "state": state}
                    await websocket.send(json.dumps(command_msg))
                    response = await websocket.recv()
                    data = json.loads(response)
                    
                    if data.get("type") == "control_command" and "thrust" in data.get("command", {}):
                        print("   ✅ AI control command test passed")
                        thrust = data["command"]["thrust"]
                        print(f"   ✅ Sample thrust command: [{thrust[0]:.3f}, {thrust[1]:.3f}, {thrust[2]:.3f}]")
                        return True
                    else:
                        print("   ❌ Invalid AI response")
                        return False
                        
            except Exception as e:
                print(f"   ❌ WebSocket test failed: {e}")
                return False
        
        # Run async test
        result = asyncio.run(test_connection())
        
        # Clean up server
        try:
            if hasattr(os, 'killpg'):
                os.killpg(os.getpgid(server_process.pid), signal.SIGTERM)
            else:
                server_process.terminate()
            server_process.wait(timeout=5)
        except:
            server_process.kill()
        
        return result
        
    except Exception as e:
        print(f"   ❌ AI Bridge test failed: {e}")
        return False

def test_training_setup():
    """Test training setup"""
    print("3. 🏋️ Testing Training Setup...")
    
    try:
        # Test imports
        from stable_baselines3 import PPO
        from stable_baselines3.common.vec_env import SubprocVecEnv
        import torch
        
        print("   ✅ Stable-Baselines3 imported")
        print("   ✅ PyTorch imported") 
        print(f"   ✅ PyTorch device: {torch.device('cuda' if torch.cuda.is_available() else 'cpu')}")
        
        # Test parallel environments
        sys.path.append('./training')
        from spacecraft_training_env import SpacecraftDockingEnv
        
        def make_env():
            return SpacecraftDockingEnv(env_id=0, enable_drift=True)
        
        # Quick test with 2 environments
        env_fns = [lambda: make_env() for _ in range(2)]
        vec_env = SubprocVecEnv(env_fns, start_method='spawn')
        
        obs = vec_env.reset()
        print(f"   ✅ Parallel environments created: {len(obs)} envs")
        
        actions = [vec_env.action_space.sample() for _ in range(2)]
        obs, rewards, dones, infos = vec_env.step(actions)
        
        print(f"   ✅ Parallel step test passed")
        print(f"   ✅ Sample rewards: {[f'{r:.2f}' for r in rewards]}")
        
        vec_env.close()
        return True
        
    except Exception as e:
        print(f"   ❌ Training setup test failed: {e}")
        return False

def test_file_structure():
    """Test that all required files exist"""
    print("4. 📁 Testing File Structure...")
    
    required_files = [
        "ai_bridge_server.py",
        "training/spacecraft_training_env.py",
        "training/train_spacecraft_ai.py",
        "training/requirements.txt",
        "start_training.py",
        "src/scenarios/SPADExScenario.ts",
        "src/ai/PythonAIBridge.ts"
    ]
    
    all_exist = True
    for file_path in required_files:
        if Path(file_path).exists():
            print(f"   ✅ {file_path}")
        else:
            print(f"   ❌ {file_path} - MISSING!")
            all_exist = False
    
    return all_exist

def main():
    """Run all system tests"""
    print("🚀" + "="*60)
    print("    SPACECRAFT AI SYSTEM VALIDATION")
    print("="*62)
    print("Testing all components before 3-hour training session...")
    print("="*62)
    
    tests = [
        ("File Structure", test_file_structure),
        ("Training Environment", test_environment), 
        ("AI Bridge Server", test_ai_bridge),
        ("Training Setup", test_training_setup)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n{test_name.upper()}")
        print("-" * len(test_name))
        
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"   ❌ Test crashed: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "="*62)
    print("VALIDATION SUMMARY")
    print("="*62)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name:.<30} {status}")
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 ALL SYSTEMS GO!")
        print("You can now run the 3-hour training session:")
        print("   python start_training.py")
        print("\nOr test individual components:")
        print("   python ai_bridge_server.py")
        print("   python training/train_spacecraft_ai.py")
    else:
        print("\n⚠️ Some tests failed. Please fix issues before training.")
        print("Check the error messages above for details.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
