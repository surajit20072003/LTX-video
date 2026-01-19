#!/usr/bin/env python3
"""
Test GPU 1 video generation directly
"""

import os
import sys
from pathlib import Path

# Force GPU 1
os.environ['CUDA_VISIBLE_DEVICES'] = '1'

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from ltx_video.inference import infer, InferenceConfig

print("=" * 70)
print("Testing GPU 1 Video Generation")
print("=" * 70)
print(f"CUDA_VISIBLE_DEVICES: {os.environ.get('CUDA_VISIBLE_DEVICES')}")
print()

# Create output directory
os.makedirs("test_outputs", exist_ok=True)

# Create config
config = InferenceConfig(
    pipeline_config="configs/ltxv-2b-0.9.8-distilled.yaml",
    prompt="a beautiful sunset over mountains",
    height=480,
    width=704,
    num_frames=25,  # Shorter for quick test
    frame_rate=25,
    seed=42,
    output_path="test_outputs/gpu1_test.mp4",
)

print("Starting generation on GPU 1...")
print(f"Prompt: {config.prompt}")
print(f"Resolution: {config.width}x{config.height}")
print(f"Frames: {config.num_frames}")
print()

try:
    infer(config)
    print("\n" + "=" * 70)
    print("✓ SUCCESS! GPU 1 video generated successfully!")
    print("=" * 70)
    
    # Check output
    import glob
    videos = glob.glob("test_outputs/gpu1_test.mp4/*.mp4")
    if videos:
        print(f"\nVideo file: {videos[0]}")
        file_size = os.path.getsize(videos[0]) / 1024
        print(f"File size: {file_size:.1f} KB")
    
except Exception as e:
    print("\n" + "=" * 70)
    print(f"✗ FAILED: {e}")
    print("=" * 70)
    raise
