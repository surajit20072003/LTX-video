#!/usr/bin/env python3
"""
LTX-Video Persistent Server v4 - With Custom Model Caching
Intercepts model loading to cache models in memory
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
import functools

app = FastAPI(title="LTX-Video Persistent API v4", version="4.0.0")

device = "cuda:0"
model_config_path = "configs/ltxv-2b-0.9.8-distilled.yaml"

# Global cache for models
_MODEL_CACHE = {}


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


def patch_model_loading():
    """Monkey-patch model loading functions to use cache"""
    
    # Patch VAE loading
    from ltx_video.models.autoencoders.causal_video_autoencoder import CausalVideoAutoencoder
    original_vae_from_pretrained = CausalVideoAutoencoder.from_pretrained
    
    @functools.wraps(original_vae_from_pretrained)
    def cached_vae_from_pretrained(pretrained_model_name_or_path, *args, **kwargs):
        cache_key = f"vae_{pretrained_model_name_or_path}"
        if cache_key not in _MODEL_CACHE:
            print(f"[CACHE] Loading VAE for first time...")
            _MODEL_CACHE[cache_key] = original_vae_from_pretrained(pretrained_model_name_or_path, *args, **kwargs)
        else:
            print(f"[CACHE] Using cached VAE ✓")
        return _MODEL_CACHE[cache_key]
    
    CausalVideoAutoencoder.from_pretrained = staticmethod(cached_vae_from_pretrained)
    
    # Patch Transformer loading
    from ltx_video.models.transformers.transformer3d import Transformer3DModel
    original_transformer_from_pretrained = Transformer3DModel.from_pretrained
    
    @functools.wraps(original_transformer_from_pretrained)
    def cached_transformer_from_pretrained(pretrained_model_name_or_path, *args, **kwargs):
        cache_key = f"transformer_{pretrained_model_name_or_path}"
        if cache_key not in _MODEL_CACHE:
            print(f"[CACHE] Loading Transformer for first time...")
            _MODEL_CACHE[cache_key] = original_transformer_from_pretrained(pretrained_model_name_or_path, *args, **kwargs)
        else:
            print(f"[CACHE] Using cached Transformer ✓")
        return _MODEL_CACHE[cache_key]
    
    Transformer3DModel.from_pretrained = staticmethod(cached_transformer_from_pretrained)
    
    # Patch T5 Text Encoder loading
    from transformers import T5EncoderModel
    original_t5_from_pretrained = T5EncoderModel.from_pretrained
    
    @functools.wraps(original_t5_from_pretrained)
    def cached_t5_from_pretrained(pretrained_model_name_or_path, *args, **kwargs):
        cache_key = f"t5_{pretrained_model_name_or_path}"
        if cache_key not in _MODEL_CACHE:
            print(f"[CACHE] Loading T5 Encoder for first time...")
            _MODEL_CACHE[cache_key] = original_t5_from_pretrained(pretrained_model_name_or_path, *args, **kwargs)
        else:
            print(f"[CACHE] Using cached T5 Encoder ✓")
        return _MODEL_CACHE[cache_key]
    
    T5EncoderModel.from_pretrained = staticmethod(cached_t5_from_pretrained)
    
    # Patch Scheduler loading
    from ltx_video.schedulers.rf import RectifiedFlowScheduler
    original_scheduler_from_pretrained = RectifiedFlowScheduler.from_pretrained
    
    @functools.wraps(original_scheduler_from_pretrained)
    def cached_scheduler_from_pretrained(pretrained_model_name_or_path, *args, **kwargs):
        cache_key = f"scheduler_{pretrained_model_name_or_path}"
        if cache_key not in _MODEL_CACHE:
            print(f"[CACHE] Loading Scheduler for first time...")
            _MODEL_CACHE[cache_key] = original_scheduler_from_pretrained(pretrained_model_name_or_path, *args, **kwargs)
        else:
            print(f"[CACHE] Using cached Scheduler ✓")
        return _MODEL_CACHE[cache_key]
    
    RectifiedFlowScheduler.from_pretrained = staticmethod(cached_scheduler_from_pretrained)
    
    print("\n[CACHE] Model loading functions patched for caching!")


def warmup_model():
    """Pre-load models by running a dummy inference"""
    print("\n" + "=" * 60)
    print("Warming up model (loading into cache)...")
    print("This takes ~30-40 seconds but only happens once!")
    print("=" * 60)
    
    from ltx_video.inference import infer
    
    warmup_output = "outputs/warmup_delete_me.mp4"
    os.makedirs("outputs", exist_ok=True)
    
    config = InferenceConfig(
        pipeline_config=model_config_path,
        prompt="warmup",
        height=256,
        width=256,
        num_frames=9,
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
        print("\n✓ Models loaded and cached!")
        print(f"✓ Cached models: {len(_MODEL_CACHE)}")
        print("=" * 60)
    except Exception as e:
        print(f"Warmup error: {e}")


@app.on_event("startup")
async def startup_event():
    """Patch model loading and warm up"""
    print("\n" + "=" * 60)
    print("LTX-Video Persistent Server v4 Starting...")
    print("=" * 60)
    
    # Apply monkey patches
    patch_model_loading()
    
    # Warm up to load models into cache
    warmup_model()
    
    print("\n" + "=" * 60)
    print("✓ Server Ready!")
    print("Models are cached - subsequent generations will be FAST!")
    print("=" * 60)


@app.get("/")
async def root():
    """Health check"""
    return {
        "status": "running",
        "cached_models": len(_MODEL_CACHE),
        "device": device
    }


@app.post("/generate", response_model=VideoResponse)
async def generate_video(request: VideoRequest):
    """Generate video using cached models"""
    
    try:
        from ltx_video.inference import infer
        
        os.makedirs("outputs", exist_ok=True)
        
        if request.output is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"outputs/video_{timestamp}.mp4"
        else:
            output_path = request.output
        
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
        
        start_time = time.time()
        infer(config=config)
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        torch.cuda.empty_cache()
        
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
    print("LTX-Video Persistent Server v4")
    print("=" * 60)
    print("Features:")
    print("- Monkey-patches model loading for caching")
    print("- Models load once, stay in memory")
    print("- FAST subsequent generations!")
    print("=" * 60)
    print("\nServer: http://0.0.0.0:8002")
    print("Docs: http://0.0.0.0:8002/docs")
    print("=" * 60)
    
    uvicorn.run(app, host="0.0.0.0", port=8002, log_level="info")
