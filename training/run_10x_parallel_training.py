#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HELICOPTER 10X PARALLEL 1-HOUR AI TRAINING
Run 10 improved training processes simultaneously for maximum learning
"""

import subprocess
import time
import sys
import os
from datetime import datetime, timedelta
from concurrent.futures import ProcessPoolExecutor
import multiprocessing

def run_single_training_process(process_id):
    """Run a single 1-hour training process with unique random seed."""
    print(f"HELICOPTER Starting training process {process_id}/10...")
    
    # Create unique output file for each process
    output_file = f"training_log_{process_id}_{datetime.now().strftime('%H%M%S')}.txt"
    
    try:
        # Set unique random seed for each process
        env = os.environ.copy()
        env['PYTHONHASHSEED'] = str(process_id * 12345)  # Unique seed per process
        
        # Run the improved training script
        with open(output_file, 'w', encoding='utf-8', errors='replace') as f:
            result = subprocess.run([
                sys.executable, "train_simple_1hour.py"
            ],
            stdout=f, 
            stderr=subprocess.STDOUT,
            env=env,
            cwd=os.getcwd())
            
        print(f"CHECK Training process {process_id} completed!")
        return process_id, result.returncode, output_file
        
    except Exception as e:
        print(f"X Training process {process_id} failed: {e}")
        return process_id, -1, output_file

def main():
    """Run 10 parallel 1-hour training processes."""
    print("HELICOPTER 10X PARALLEL AI TRAINING - 1 HOUR EACH")
    print("=" * 80)
    print("FIRE Starting 10 parallel 1-hour training processes...")
    print("TARGET This will train 10 different AI models simultaneously")
    print("CLOCK Expected completion: 1 hour from now")
    print("CHART 10x more training episodes in same time!")
    print("ROBOT Each process will create a unique AI model")
    print("=" * 80)
    
    # Get optimal number of CPU cores to use
    max_workers = min(10, multiprocessing.cpu_count())
    print(f"CPU Using {max_workers} CPU cores for parallel training")
    
    start_time = time.time()
    end_time_str = (datetime.now() + timedelta(hours=1, minutes=5)).strftime('%H:%M:%S')
    print(f"ROCKET Start time: {datetime.now().strftime('%H:%M:%S')}")
    print(f"FLAG Expected end: {end_time_str}")
    print()
    
    # Use ProcessPoolExecutor to run 10 training processes in parallel
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        print("FIRE Launching all 10 training processes...")
        
        # Submit all training jobs
        futures = []
        for i in range(1, 11):  # Process IDs 1-10
            future = executor.submit(run_single_training_process, i)
            futures.append((i, future))
            print(f"   CHECK Process {i} launched")
            time.sleep(1)  # Small delay between launches
        
        print(f"HELICOPTER All 10 processes running in parallel!")
        print(f"MEMO Check training_log_*.txt files for individual process output")
        print(f"CLOCK Training will complete in ~1 hour...")
        print(f"MEMORY Each process is training independently with different random seeds")
        print()
        
        # Wait for all processes to complete
        completed = 0
        successful_models = []
        
        for process_id, future in futures:
            try:
                print(f"HOURGLASS Waiting for process {process_id} to complete...")
                pid, return_code, log_file = future.result()  # Blocks until process completes
                
                if return_code == 0:
                    print(f"CHECK Process {pid} completed successfully!")
                    print(f"MEMO Log saved to: {log_file}")
                    successful_models.append(pid)
                else:
                    print(f"WARNING Process {pid} completed with errors (code {return_code})")
                    print(f"MEMO Check log: {log_file}")
                
                completed += 1
                print(f"CHART Progress: {completed}/10 processes completed")
                
            except Exception as e:
                print(f"X Process {process_id} failed with exception: {e}")
    
    # Final summary
    total_time = time.time() - start_time
    print()
    print("PARTY 10X PARALLEL TRAINING COMPLETE!")
    print("=" * 70)
    print(f"CLOCK Total time: {total_time/3600:.1f} hours")
    print(f"CHECK All 10 training processes finished")
    print(f"TROPHY Successful models: {len(successful_models)}/10")
    print(f"ROBOT You now have {len(successful_models)} different trained AI models!")
    print()
    print("FOLDER RESULTS:")
    print("   - improved_ai_model_phase3_hard_FINAL_*.pth files")
    print("   - training_log_*.txt files with detailed logs")
    print("   - improved_training_results_*.json files with metrics")
    print()
    print("ROCKET NEXT STEPS:")
    print("1. Check which model performed best by looking at .json results")
    print("2. The best model will be automatically loaded by ai_bridge_server_trained.py")
    print("3. Go back to main directory: cd ..")
    print("4. Start server: python ai_bridge_server_trained.py")
    print("5. Launch your simulation and click 'AI Rescue Docking' button")
    print("6. Watch your 10x-trained AI perform correct approach behavior!")
    print()
    if successful_models:
        print("SUCCESS The following training processes completed successfully:")
        for model_id in successful_models:
            print(f"   - Process {model_id}: Created improved AI model")
        print()
        print("TROPHY Your AI should now move toward targets correctly!")
        print("FIRE The improved reward system teaches proper approach behavior")
        print("CHART 10x more training episodes = much better performance!")
    else:
        print("WARNING No training processes completed successfully")
        print("MEMO Check the training_log_*.txt files for error details")
    
    print()
    print("HELICOPTER 10X PARALLEL TRAINING SESSION COMPLETE!")

if __name__ == "__main__":
    # Set multiprocessing start method for Windows compatibility
    if sys.platform.startswith('win'):
        multiprocessing.set_start_method('spawn', force=True)
    
    main()
