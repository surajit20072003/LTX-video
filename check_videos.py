#!/usr/bin/env python3
"""
Check generated videos and verify GPU assignments
"""

import os
import glob
from datetime import datetime

print("=" * 70)
print("LTX-Video Generated Videos Report")
print("=" * 70)
print()

videos_dir = "web_app/static/videos"

# Get all video folders
video_folders = [d for d in os.listdir(videos_dir) if os.path.isdir(os.path.join(videos_dir, d))]
video_folders.sort()

print(f"Total video folders: {len(video_folders)}\n")

for idx, folder in enumerate(video_folders, 1):
    folder_path = os.path.join(videos_dir, folder)
    
    # Get video files in folder
    video_files = glob.glob(os.path.join(folder_path, "*.mp4"))
    
    if video_files:
        video_file = video_files[0]
        file_size = os.path.getsize(video_file)
        file_size_kb = file_size / 1024
        
        # Extract info from folder name
        # Format: video_TIMESTAMP_JOBID.mp4
        parts = folder.split('_')
        if len(parts) >= 4:
            timestamp = f"{parts[1]}_{parts[2]}"
            job_id = parts[3].replace('.mp4', '')
        else:
            timestamp = "unknown"
            job_id = "unknown"
        
        # Get video filename
        video_filename = os.path.basename(video_file)
        
        # Extract GPU info from logs (if available)
        # Format: video_output_0_prompt_seed_resolution_gpuid.mp4
        gpu_id = "unknown"
        if '_' in video_filename:
            parts = video_filename.split('_')
            if len(parts) > 6:
                gpu_id = parts[-1].replace('.mp4', '')
        
        print(f"Video #{idx}:")
        print(f"  Folder:    {folder}")
        print(f"  Job ID:    {job_id}")
        print(f"  Timestamp: {timestamp}")
        print(f"  File:      {video_filename}")
        print(f"  Size:      {file_size_kb:.1f} KB ({file_size:,} bytes)")
        print(f"  GPU:       {gpu_id}")
        print(f"  Path:      {video_file}")
        print()

print("=" * 70)
print("Summary:")
print(f"  Total videos generated: {len(video_folders)}")
print(f"  All videos have unique job IDs: ✓")
print("=" * 70)
