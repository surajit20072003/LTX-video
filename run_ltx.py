#!/usr/bin/env python3
"""
LTX-Video Generation Script
Simple script to generate videos using LTX-Video model
"""

import argparse
import os
import time
from datetime import datetime
from ltx_video.inference import infer, InferenceConfig


def main():
    parser = argparse.ArgumentParser(description="Generate videos using LTX-Video")
    
    # Basic arguments
    parser.add_argument(
        "--prompt",
        type=str,
        required=True,
        help="Text prompt for video generation"
    )
    
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output video path (default: outputs/video_TIMESTAMP.mp4)"
    )
    
    # Video parameters
    parser.add_argument(
        "--width",
        type=int,
        default=704,
        help="Video width (default: 704)"
    )
    
    parser.add_argument(
        "--height",
        type=int,
        default=480,
        help="Video height (default: 480)"
    )
    
    parser.add_argument(
        "--num_frames",
        type=int,
        default=121,
        help="Number of frames (default: 121, must be 8n+1)"
    )
    
    parser.add_argument(
        "--frame_rate",
        type=int,
        default=25,
        help="Frames per second (default: 25)"
    )
    
    # Generation parameters
    parser.add_argument(
        "--steps",
        type=int,
        default=30,
        help="Number of inference steps (default: 30)"
    )
    
    parser.add_argument(
        "--guidance_scale",
        type=float,
        default=3.0,
        help="Guidance scale (default: 3.0)"
    )
    
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducibility (default: 42)"
    )
    
    # Model configuration
    parser.add_argument(
        "--model_config",
        type=str,
        default="configs/ltxv-13b-0.9.8-distilled.yaml",
        help="Path to model config file (default: configs/ltxv-13b-0.9.8-distilled.yaml)"
    )
    
    # Image-to-video
    parser.add_argument(
        "--image",
        type=str,
        default=None,
        help="Input image path for image-to-video generation"
    )
    
    # GPU selection
    parser.add_argument(
        "--device",
        type=str,
        default="cuda:0",
        help="Device to use (default: cuda:0)"
    )
    
    args = parser.parse_args()
    
    # Create output directory
    os.makedirs("outputs", exist_ok=True)
    
    # Generate output filename if not provided
    if args.output is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        args.output = f"outputs/video_{timestamp}.mp4"
    
    # Prepare conditioning media if image is provided
    conditioning_media_paths = []
    conditioning_start_frames = []
    if args.image:
        conditioning_media_paths = [args.image]
        conditioning_start_frames = [0]
    
    print("=" * 60)
    print("LTX-Video Generation")
    print("=" * 60)
    print(f"Prompt: {args.prompt}")
    print(f"Resolution: {args.width}x{args.height}")
    print(f"Frames: {args.num_frames} @ {args.frame_rate} FPS")
    print(f"Steps: {args.steps}")
    print(f"Guidance Scale: {args.guidance_scale}")
    print(f"Seed: {args.seed}")
    print(f"Model Config: {args.model_config}")
    if args.image:
        print(f"Input Image: {args.image}")
    print(f"Output: {args.output}")
    print(f"Device: {args.device}")
    print("=" * 60)
    print("\nGenerating video... This may take several minutes.")
    print()
    
    # Create inference config
    config = InferenceConfig(
        pipeline_config=args.model_config,
        prompt=args.prompt,
        height=args.height,
        width=args.width,
        num_frames=args.num_frames,
        frame_rate=args.frame_rate,
        seed=args.seed,
        output_path=args.output,
        conditioning_media_paths=conditioning_media_paths if conditioning_media_paths else None,
        conditioning_start_frames=conditioning_start_frames if conditioning_start_frames else None,
    )
    
    # Run inference with timer
    try:
        start_time = time.time()
        infer(config=config)
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        # Format time nicely
        minutes = int(elapsed_time // 60)
        seconds = int(elapsed_time % 60)
        
        print("\n" + "=" * 60)
        print(f"✓ Video generated successfully!")
        print(f"✓ Saved to: {args.output}")
        print(f"✓ Generation time: {minutes}m {seconds}s ({elapsed_time:.2f}s total)")
        print("=" * 60)
    except Exception as e:
        print(f"\n✗ Error during generation: {e}")
        raise


if __name__ == "__main__":
    main()
