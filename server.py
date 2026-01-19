#!/usr/bin/env python3
"""
LTX-Video FastAPI Server
Keeps model loaded in memory for faster generation
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import time
import os
from datetime import datetime
from ltx_video.inference import infer, InferenceConfig

app = FastAPI(title="LTX-Video API", version="1.0.0")

# Global variable to track if model is loaded
model_loaded = False
model_config_path = "configs/ltxv-2b-0.9.8-distilled.yaml"


class VideoRequest(BaseModel):
    prompt: str
    width: int = 704
    height: int = 480
    num_frames: int = 121
    frame_rate: int = 25
    seed: int = 42
    image: Optional[str] = None
    output: Optional[str] = None


class VideoResponse(BaseModel):
    success: bool
    output_path: str
    generation_time: float
    message: str


@app.on_event("startup")
async def startup_event():
    """Load model on server startup"""
    global model_loaded
    print("=" * 60)
    print("LTX-Video FastAPI Server Starting...")
    print("=" * 60)
    print(f"Model config: {model_config_path}")
    print("Model will be loaded on first request")
    print("=" * 60)


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "running",
        "model_loaded": model_loaded,
        "model_config": model_config_path
    }


@app.get("/health")
async def health():
    """Detailed health check"""
    return {
        "status": "healthy",
        "model_loaded": model_loaded,
        "timestamp": datetime.now().isoformat()
    }


@app.post("/generate", response_model=VideoResponse)
async def generate_video(request: VideoRequest):
    """Generate video from prompt"""
    global model_loaded
    
    try:
        import torch
        
        # Create output directory
        os.makedirs("outputs", exist_ok=True)
        
        # Generate output filename if not provided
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
        print("New Video Generation Request")
        print("=" * 60)
        print(f"Prompt: {request.prompt}")
        print(f"Resolution: {request.width}x{request.height}")
        print(f"Frames: {request.num_frames} @ {request.frame_rate} FPS")
        print(f"Seed: {request.seed}")
        if request.image:
            print(f"Input Image: {request.image}")
        print(f"Output: {output_path}")
        print("=" * 60)
        
        # Create inference config
        config = InferenceConfig(
            pipeline_config=model_config_path,
            prompt=request.prompt,
            height=request.height,
            width=request.width,
            num_frames=request.num_frames,
            frame_rate=request.frame_rate,
            seed=request.seed,
            output_path=output_path,
            conditioning_media_paths=conditioning_media_paths,
            conditioning_start_frames=conditioning_start_frames,
        )
        
        # Run inference with timer
        start_time = time.time()
        infer(config=config)
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        # Clear GPU cache after generation
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            print("\n✓ GPU memory cleared")
        
        # Mark model as loaded after first successful inference
        if not model_loaded:
            model_loaded = True
            print("✓ Model loaded and cached in memory!")
        
        # Format time
        minutes = int(elapsed_time // 60)
        seconds = int(elapsed_time % 60)
        
        message = f"Video generated in {minutes}m {seconds}s"
        print(f"\n✓ {message}")
        print("=" * 60)
        
        return VideoResponse(
            success=True,
            output_path=output_path,
            generation_time=elapsed_time,
            message=message
        )
        
    except Exception as e:
        # Clear GPU cache on error too
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        print(f"\n✗ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/models")
async def list_models():
    """List available model configs"""
    configs_dir = "configs"
    if os.path.exists(configs_dir):
        configs = [f for f in os.listdir(configs_dir) if f.endswith('.yaml')]
        return {"available_models": configs}
    return {"available_models": []}


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("Starting LTX-Video FastAPI Server")
    print("=" * 60)
    print("Server will run on: http://0.0.0.0:8000")
    print("API docs: http://0.0.0.0:8000/docs")
    print("=" * 60)
    print("\nPress Ctrl+C to stop the server\n")
    
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
