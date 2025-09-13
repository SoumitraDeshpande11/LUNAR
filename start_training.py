#!/usr/bin/env python3
"""
🚀 SPACECRAFT AI TRAINING LAUNCHER
Complete setup and 3-hour training session
"""

import os
import sys
import subprocess
import time
from pathlib import Path
from datetime import datetime

def check_dependencies():
    """Check if required dependencies are installed"""
    print("🔍 Checking dependencies...")
    
    required_packages = [
        'torch',
        'stable_baselines3', 
        'gymnasium',
        'numpy',
        'websockets'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"   ✅ {package}")
        except ImportError:
            print(f"   ❌ {package}")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n❌ Missing dependencies: {', '.join(missing_packages)}")
        print("Installing missing packages...")
        
        # Install requirements
        requirements_path = Path("training/requirements.txt")
        if requirements_path.exists():
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(requirements_path)])
        else:
            # Fallback installation
            packages_to_install = ["torch", "stable-baselines3[extra]", "gymnasium", "websockets", "matplotlib"]
            subprocess.check_call([sys.executable, "-m", "pip", "install"] + packages_to_install)
        
        print("✅ Dependencies installed!")
    
    return len(missing_packages) == 0

def setup_directories():
    """Create necessary directories"""
    print("📁 Setting up directories...")
    
    dirs = [
        "training",
        "training/training_results", 
        "training/training_results/models",
        "training/training_results/logs",
        "tensorboard_logs"
    ]
    
    for dir_path in dirs:
        Path(dir_path).mkdir(exist_ok=True)
        print(f"   📁 {dir_path}")
    
    print("✅ Directories created!")

def test_training_environment():
    """Test the training environment before starting full training"""
    print("🧪 Testing training environment...")
    
    try:
        # Add training path
        training_path = Path("training").absolute()
        if str(training_path) not in sys.path:
            sys.path.insert(0, str(training_path))
        
        from spacecraft_training_env import SpacecraftDockingEnv
        
        # Quick test
        env = SpacecraftDockingEnv(env_id=0, enable_drift=True)
        obs, info = env.reset()
        
        for i in range(5):
            action = env.action_space.sample()
            obs, reward, terminated, truncated, info = env.step(action)
            
            if terminated or truncated:
                obs, info = env.reset()
        
        env.close()
        print("✅ Training environment test passed!")
        return True
        
    except Exception as e:
        print(f"❌ Training environment test failed: {e}")
        return False

def start_ai_bridge_server():
    """Start the AI bridge server in background"""
    print("🌉 Starting AI Bridge Server...")
    
    try:
        # Start server as background process
        server_process = subprocess.Popen(
            [sys.executable, "ai_bridge_server.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
        # Give server time to start
        time.sleep(3)
        
        # Check if server is still running
        if server_process.poll() is None:
            print("✅ AI Bridge Server started (PID: {})".format(server_process.pid))
            print("   WebSocket server: ws://localhost:5001")
            return server_process
        else:
            print("❌ AI Bridge Server failed to start")
            return None
            
    except Exception as e:
        print(f"❌ Failed to start AI Bridge Server: {e}")
        return None

def start_training():
    """Start the 3-hour training session"""
    print("🎯 Starting 3-hour training session...")
    print(f"   Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"   Estimated end time: {datetime.now().replace(hour=datetime.now().hour + 3).strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        # Change to training directory
        os.chdir("training")
        
        # Start training
        result = subprocess.run([sys.executable, "train_spacecraft_ai.py"], check=True)
        
        if result.returncode == 0:
            print("✅ Training completed successfully!")
            return True
        else:
            print("❌ Training failed")
            return False
            
    except KeyboardInterrupt:
        print("\n⚠️ Training interrupted by user")
        return False
    except Exception as e:
        print(f"❌ Training error: {e}")
        return False
    finally:
        # Return to original directory
        os.chdir("..")

def main():
    """Main launcher function"""
    print("🚀" + "="*70)
    print("    SPACECRAFT AI TRAINING LAUNCHER")
    print("="*72)
    print("This will:")
    print("1. Check and install dependencies")
    print("2. Set up training directories")
    print("3. Test the training environment")
    print("4. Start AI Bridge Server")
    print("5. Begin 3-hour training session")
    print("="*72)
    
    input("Press Enter to continue or Ctrl+C to cancel...")
    
    # Step 1: Check dependencies
    if not check_dependencies():
        print("❌ Dependency check failed. Please install requirements manually.")
        return False
    
    # Step 2: Setup directories
    setup_directories()
    
    # Step 3: Test environment
    if not test_training_environment():
        print("❌ Environment test failed. Please check the setup.")
        return False
    
    # Step 4: Start AI bridge server
    server_process = start_ai_bridge_server()
    
    try:
        # Step 5: Start training
        training_success = start_training()
        
        if training_success:
            print("\n🎉 TRAINING SESSION COMPLETED!")
            print("="*50)
            print("Results saved in:")
            print("   training/training_results/models/")
            print("   training/training_results/logs/")
            print("\nTo use your trained AI:")
            print("1. The AI Bridge Server should still be running")
            print("2. Start the simulation: npm run dev")
            print("3. Open SPADEx window and click 'Python AI'")
            print("\nNext steps:")
            print("- Test your AI with different scenarios")
            print("- Fine-tune training parameters")
            print("- Deploy to real spacecraft (kidding! 😄)")
        else:
            print("\n⚠️ Training session incomplete")
            print("Check the logs for details")
            
    finally:
        # Cleanup: Stop AI bridge server
        if server_process and server_process.poll() is None:
            print("\n🛑 Stopping AI Bridge Server...")
            server_process.terminate()
            time.sleep(2)
            if server_process.poll() is None:
                server_process.kill()
            print("✅ AI Bridge Server stopped")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️ Launcher interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Launcher error: {e}")
        sys.exit(1)
