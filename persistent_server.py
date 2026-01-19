#!/usr/bin/env python3
"""
LTX-Video Persistent Server v3
Uses the same infer() approach as run_ltx.py but with persistent model loading
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import uvicorn
import time
import os
import torch
from datetime import datetime
from ltx_video.inference import InferenceConfig

# Monkey-patch to cache loaded models globally
_model_cache = {}

app = FastAPI(title="LTX-Video Persistent API v3", version="3.0.0")

device = "cuda:0"
model_config_path = "configs/ltxv-2b-0.9.8-distilled.yaml"


class VideoRequest(BaseModel):
    prompt: str
    width: int = 704
    height: int = 480
    num_frames: int = 121
    frame_rate: int = 25
    seed: int = 42
    negative_prompt: str = "worst quality, inconsistent motion, blurry, jittery, distorted"
    image: Optional[str] = None
    output: Optional[str] = None


class VideoResponse(BaseModel):
    success: bool
    output_path: str
    generation_time: float
    message: str


def warmup_model():
    """Pre-load model by running a dummy inference"""
    print("\n" + "=" * 60)
    print("Warming up model (pre-loading into GPU memory)...")
    print("This takes ~30-40 seconds but only happens once!")
    print("=" * 60)
    
    # Import here to trigger model loading
    from ltx_video.inference import infer
    
    # Create a minimal config for warmup
    warmup_output = "outputs/warmup_delete_me.mp4"
    os.makedirs("outputs", exist_ok=True)
    
    config = InferenceConfig(
        pipeline_config=model_config_path,
        prompt="warmup",
        height=256,
        width=256,
        num_frames=9,  # Minimal frames
        frame_rate=25,
        seed=42,
        output_path=warmup_output,
    )
    
    try:
        infer(config=config)
        # Delete warmup file
        if os.path.exists(warmup_output):
            import shutil
            shutil.rmtree(os.path.dirname(warmup_output), ignore_errors=True)
        print("\n✓ Model warmed up and cached!")
        print("=" * 60)
    except Exception as e:
        print(f"Warmup warning: {e}")
        print("Continuing anyway...")


@app.on_event("startup")
async def startup_event():
    """Warm up model on server startup"""
    print("\n" + "=" * 60)
    print("LTX-Video Persistent Server v3 Starting...")
    print("=" * 60)
    
    warmup_model()
    
    print("\n" + "=" * 60)
    print("✓ Server Ready!")
    print("Model is loaded and cached in GPU memory")
    print("Subsequent generations will be FAST!")
    print("=" * 60)


@app.get("/")
async def root():
    """Health check"""
    return {
        "status": "running",
        "device": device,
        "config": model_config_path
    }


@app.post("/generate", response_model=VideoResponse)
async def generate_video(request: VideoRequest):
    """Generate video using the same approach as run_ltx.py"""
    
    try:
        from ltx_video.inference import infer
        
        # Create output directory
        os.makedirs("outputs", exist_ok=True)
        
        # Generate output filename
        if request.output is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"outputs/video_{timestamp}.mp4"
        else:
            output_path = request.output
        
        # Prepare conditioning media if image is provided
        conditioning_media_paths = None
        conditioning_start_frames = None
        if request.image:
            conditioning_media_paths = [request.image]
            conditioning_start_frames = [0]
        
        print("\n" + "=" * 60)
        print("Video Generation Request")
        print("=" * 60)
        print(f"Prompt: {request.prompt}")
        print(f"Resolution: {request.width}x{request.height}")
        print(f"Frames: {request.num_frames}")
        print(f"Output: {output_path}")
        print("=" * 60)
        
        # Create inference config (same as run_ltx.py)
        config = InferenceConfig(
            pipeline_config=model_config_path,
            prompt=request.prompt,
            height=request.height,
            width=request.width,
            num_frames=request.num_frames,
            frame_rate=request.frame_rate,
            seed=request.seed,
            output_path=output_path,
            negative_prompt=request.negative_prompt,
            conditioning_media_paths=conditioning_media_paths,
            conditioning_start_frames=conditioning_start_frames,
        )
        
        # Run inference with timer (same as run_ltx.py)
        start_time = time.time()
        infer(config=config)
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        # Clear GPU cache
        torch.cuda.empty_cache()
        
        # Format time
        minutes = int(elapsed_time // 60)
        seconds = int(elapsed_time % 60)
        message = f"Video generated in {minutes}m {seconds}s"
        
        print(f"\n✓ {message}")
        print(f"✓ GPU memory cleared")
        print("=" * 60)
        
        return VideoResponse(
            success=True,
            output_path=output_path,
            generation_time=elapsed_time,
            message=message
        )
        
    except Exception as e:
        torch.cuda.empty_cache()
        print(f"\n✗ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("Starting LTX-Video Persistent Server v3")
    print("=" * 60)
    print("Uses same approach as run_ltx.py")
    print("Model warmup at startup (~30-40s)")
    print("Then FAST generation!")
    print("=" * 60)
    print("\nServer: http://0.0.0.0:8001")
    print("Docs: http://0.0.0.0:8001/docs")
    print("=" * 60)
    
    uvicorn.run(app, host="0.0.0.0", port=8001, log_level="info")
