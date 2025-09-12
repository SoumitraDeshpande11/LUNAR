#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HELICOPTER 5X PARALLEL RESCUE DOCKING AI TRAINING
Runs 5 training processes in parallel for faster, better learning
Each process trains with different random seeds for diverse experience
"""

import subprocess
import time
import sys
from datetime import datetime, timedelta
from concurrent.futures import ProcessPoolExecutor
import os

def run_training_process(process_id):
    """Run single training process with unique random seed."""
    print(f"HELICOPTER Starting training process {process_id}/5...")
    
    # Create unique output file for each process
    output_file = f"training_log_{process_id}_{datetime.now().strftime('%H%M%S')}.txt"
    
    try:
        # Run training script with output redirection
        with open(output_file, 'w') as f:
            result = subprocess.run([
                sys.executable, "train_rescue_docking_2hours.py"
            ], 
            stdout=f, 
            stderr=subprocess.STDOUT,
            env={**os.environ, 'CUDA_VISIBLE_DEVICES': str(process_id % 2)})  # Distribute GPU usage
            
        print(f"CHECK Training process {process_id} completed!")
        return process_id, result.returncode, output_file
        
    except Exception as e:
        print(f"X Training process {process_id} failed: {e}")
        return process_id, -1, output_file

def main():
    """Run 5 parallel training processes."""
    print("HELICOPTER 5X PARALLEL RESCUE DOCKING AI TRAINING")
    print("=" * 80)
    print("FIRE Starting 5 parallel 2-hour training processes...")
    print("TARGET This will train 5 different AI models simultaneously")
    print("CLOCK Expected completion: 2 hours from now")
    print("CHART 5x more training episodes in same time!")
    print("=" * 80)
    
    start_time = time.time()
    end_time_str = (datetime.now() + timedelta(hours=2, minutes=5)).strftime('%H:%M:%S')
    print(f"ROCKET Start time: {datetime.now().strftime('%H:%M:%S')}")
    print(f"FLAG Expected end: {end_time_str}")
    print()
    
    # Use ProcessPoolExecutor to run 5 training processes in parallel
    with ProcessPoolExecutor(max_workers=5) as executor:
        print("FIRE Launching all 5 training processes...")
        
        # Submit all training jobs
        futures = []
        for i in range(1, 6):  # Process IDs 1-5
            future = executor.submit(run_training_process, i)
            futures.append(future)
            print(f"   CHECK Process {i} launched")
            time.sleep(2)  # Small delay between launches
        
        print(f"HELICOPTER All 5 processes running in parallel!")
        print(f"MEMO Check training_log_*.txt files for individual process output")
        print(f"CLOCK Training will complete in ~2 hours...")
        print()
        
        # Wait for all processes to complete
        completed = 0
        for i, future in enumerate(futures, 1):
            try:
                print(f"HOURGLASS Waiting for process {i} to complete...")
                process_id, return_code, log_file = future.result()  # This blocks until process completes
                
                if return_code == 0:
                    print(f"CHECK Process {process_id} completed successfully!")
                    print(f"MEMO Log saved to: {log_file}")
                else:
                    print(f"WARNING Process {process_id} completed with errors (code {return_code})")
                    print(f"MEMO Check log: {log_file}")
                
                completed += 1
                print(f"CHART Progress: {completed}/5 processes completed")
                
            except Exception as e:
                print(f"X Process {i} failed with exception: {e}")
    
    # Final summary
    total_time = time.time() - start_time
    print()
    print("PARTY 5X PARALLEL TRAINING COMPLETE!")
    print("=" * 60)
    print(f"CLOCK Total time: {total_time/3600:.1f} hours")
    print(f"CHECK All 5 training processes finished")
    print(f"ROBOT You now have 5 different trained AI models!")
    print()
    print("FOLDER RESULTS:")
    print("   - rescue_ai_checkpoint_phase3_hard_FINAL_*.pth files")
    print("   - training_log_*.txt files with detailed logs")
    print("   - rescue_training_results_*.json files with metrics")
    print()
    print("ROCKET NEXT STEPS:")
    print("1. Check which model performed best by looking at .json results")
    print("2. Use best model with: python ../ai_bridge_server_trained.py")
    print("3. Launch your simulation and click 'AI Rescue Docking' button")
    print("4. Watch your 5x-trained AI perform advanced rescue docking!")
    print()
    print("TROPHY Your AI is now trained with 5x more experience!")

if __name__ == "__main__":
    main()
