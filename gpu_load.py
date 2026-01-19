#!/usr/bin/env python3
"""
Simple GPU Load Monitor using nvidia-smi
Works without PyTorch/CUDA dependencies
"""

import subprocess
import time
import sys

def get_gpu_stats():
    """Get GPU statistics using nvidia-smi"""
    try:
        result = subprocess.run(
            ['nvidia-smi', '--query-gpu=index,name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw,power.limit',
             '--format=csv,noheader,nounits'],
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout.strip().split('\n')
    except Exception as e:
        print(f"Error: {e}", flush=True)
        return None

def display_stats(once=False, interval=1):
    """Display GPU statistics"""
    try:
        iteration = 0
        while True:
            if iteration > 0 and not once:
                print("\n" + "=" * 100, flush=True)
            
            print("=" * 100, flush=True)
            print("GPU LOAD MONITOR".center(100), flush=True)
            print("=" * 100, flush=True)
            
            stats = get_gpu_stats()
            if stats:
                for line in stats:
                    if line.strip():
                        parts = [p.strip() for p in line.split(',')]
                        if len(parts) >= 6:
                            idx, name, util, mem_used, mem_total, temp = parts[:6]
                            power_draw = parts[6] if len(parts) > 6 else "N/A"
                            power_limit = parts[7] if len(parts) > 7 else "N/A"
                            
                            mem_pct = (float(mem_used) / float(mem_total)) * 100
                            
                            print(f"\nGPU {idx}: {name}", flush=True)
                            print(f"  ├─ Utilization:  {util}%", flush=True)
                            print(f"  ├─ Memory:       {mem_used} MB / {mem_total} MB ({mem_pct:.1f}%)", flush=True)
                            print(f"  ├─ Temperature:  {temp}°C", flush=True)
                            print(f"  └─ Power:        {power_draw} W / {power_limit} W", flush=True)
            else:
                print("\nNo GPU data available", flush=True)
            
            if once:
                break
            
            print("\n" + "=" * 100, flush=True)
            print(f"Refreshing every {interval}s... Press Ctrl+C to exit", flush=True)
            
            iteration += 1
            time.sleep(interval)
            
    except KeyboardInterrupt:
        print("\n\nStopped.", flush=True)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='GPU Load Monitor')
    parser.add_argument('-i', '--interval', type=float, default=1.0, help='Refresh interval (seconds)')
    parser.add_argument('-o', '--once', action='store_true', help='Display once and exit')
    args = parser.parse_args()
    
    display_stats(once=args.once, interval=args.interval)
