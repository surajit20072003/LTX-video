#!/usr/bin/env python3
"""
Example client to use LTX-Video FastAPI server
"""

import requests
import json
import time

# Server URL
SERVER_URL = "http://localhost:8000"


def generate_video(prompt, num_frames=121, width=704, height=480, image=None):
    """Generate video using the API"""
    
    url = f"{SERVER_URL}/generate"
    
    payload = {
        "prompt": prompt,
        "width": width,
        "height": height,
        "num_frames": num_frames,
        "frame_rate": 25,
        "seed": 42
    }
    
    if image:
        payload["image"] = image
    
    print(f"\n🎬 Generating video...")
    print(f"Prompt: {prompt}")
    print(f"Frames: {num_frames}")
    
    start_time = time.time()
    response = requests.post(url, json=payload)
    end_time = time.time()
    
    if response.status_code == 200:
        result = response.json()
        print(f"\n✓ Success!")
        print(f"Output: {result['output_path']}")
        print(f"Generation time: {result['generation_time']:.2f}s")
        print(f"Total request time: {end_time - start_time:.2f}s")
        return result
    else:
        print(f"\n✗ Error: {response.status_code}")
        print(response.text)
        return None


def check_health():
    """Check server health"""
    response = requests.get(f"{SERVER_URL}/health")
    if response.status_code == 200:
        data = response.json()
        print(f"\n✓ Server is healthy")
        print(f"Model loaded: {data['model_loaded']}")
        return True
    return False


if __name__ == "__main__":
    # Check server health
    print("Checking server health...")
    if not check_health():
        print("❌ Server is not running!")
        print("Start the server with: python server.py")
        exit(1)
    
    # Example 1: Text-to-video
    print("\n" + "=" * 60)
    print("Example 1: Text-to-Video")
    print("=" * 60)
    generate_video(
        prompt="A cat walking on a beach at sunset",
        num_frames=121
    )
    
    # Example 2: Longer video
    print("\n" + "=" * 60)
    print("Example 2: 10 Second Video")
    print("=" * 60)
    generate_video(
        prompt="Ocean waves crashing on rocks",
        num_frames=257
    )
    
    # Example 3: Image-to-video (if you have an image)
    # print("\n" + "=" * 60)
    # print("Example 3: Image-to-Video")
    # print("=" * 60)
    # generate_video(
    #     prompt="Person speaking naturally",
    #     num_frames=121,
    #     image="/path/to/your/image.jpg"
    # )
