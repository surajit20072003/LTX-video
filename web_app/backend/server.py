#!/usr/bin/env python3
"""
LTX-Video Web Server
FastAPI server with GPU queue management and two frontends
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import os
import shutil
from datetime import datetime
from pathlib import Path
import sys

# Add parent directory to path to import ltx_video
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from web_app.backend.gpu_queue_manager import gpu_queue_manager, JobStatus
from web_app.backend.video_generator import generate_video
import asyncio

# Initialize FastAPI app
app = FastAPI(
    title="LTX-Video Web Interface",
    description="Text-to-Video and Image-to-Video generation with GPU queue management",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="web_app/static"), name="static")
app.mount("/frontend", StaticFiles(directory="web_app/frontend"), name="frontend")

# Ensure directories exist
os.makedirs("web_app/static/videos", exist_ok=True)
os.makedirs("web_app/static/uploads", exist_ok=True)


# ============================================================================
# Request/Response Models
# ============================================================================

class TextToVideoRequest(BaseModel):
    prompt: str
    width: int = 704
    height: int = 480
    num_frames: int = 121
    frame_rate: int = 25
    steps: int = 30
    guidance_scale: float = 3.0
    seed: Optional[int] = None


class ImageToVideoRequest(BaseModel):
    prompt: str
    image_path: str
    width: int = 704
    height: int = 480
    num_frames: int = 121
    frame_rate: int = 25
    steps: int = 30
    guidance_scale: float = 3.0
    seed: Optional[int] = None


class JobResponse(BaseModel):
    success: bool
    job_id: str
    status: str
    message: str
    queue_position: Optional[int] = None
    gpu_id: Optional[int] = None


class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    job_type: str
    prompt: str
    gpu_id: Optional[int]
    queue_position: Optional[int]
    created_at: str
    started_at: Optional[str]
    completed_at: Optional[str]
    output_path: Optional[str]
    error_message: Optional[str]


# ============================================================================
# Startup/Shutdown Events
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Start GPU queue manager and generation worker"""
    print("\n" + "=" * 60)
    print("LTX-Video Web Server Starting...")
    print("=" * 60)
    await gpu_queue_manager.start()
    print("✓ GPU Queue Manager started")
    
    # Start background video generation worker
    asyncio.create_task(video_generation_worker())
    print("✓ Video Generation Worker started")
    print("=" * 60)


async def video_generation_worker():
    """Background worker that processes running jobs"""
    print("[Video Worker] Started monitoring for jobs...")
    processed_jobs = set()  # Track which jobs we've already started processing
    
    while True:
        try:
            # Get all running jobs that haven't been processed yet
            async with gpu_queue_manager.lock:
                running_jobs = [
                    job_id for job_id, job in gpu_queue_manager.jobs.items()
                    if job.status == JobStatus.RUNNING 
                    and job.output_path is None 
                    and job_id not in processed_jobs
                ]
            
            # Start generation for new running jobs
            for job_id in running_jobs:
                print(f"[Video Worker] Starting generation for job {job_id[:8]}")
                processed_jobs.add(job_id)
                asyncio.create_task(generate_video(job_id))
            
            # Sleep before next check
            await asyncio.sleep(2)
        
        except Exception as e:
            print(f"[Video Worker] Error: {e}")
            await asyncio.sleep(5)


@app.on_event("shutdown")
async def shutdown_event():
    """Stop GPU queue manager"""
    await gpu_queue_manager.stop()
    print("✓ GPU Queue Manager stopped")


# ============================================================================
# Web Pages
# ============================================================================

@app.get("/", response_class=HTMLResponse)
async def home():
    """Serve main landing page"""
    return FileResponse("web_app/frontend/index.html")


@app.get("/text-to-video", response_class=HTMLResponse)
async def text_to_video_page():
    """Serve text-to-video interface"""
    return FileResponse("web_app/frontend/text-to-video.html")


@app.get("/image-to-video", response_class=HTMLResponse)
async def image_to_video_page():
    """Serve image-to-video interface"""
    return FileResponse("web_app/frontend/image-to-video.html")


# ============================================================================
# API Endpoints
# ============================================================================

@app.post("/api/generate/text-to-video", response_model=JobResponse)
async def generate_text_to_video(request: TextToVideoRequest):
    """
    Generate video from text prompt
    """
    try:
        # Submit job to queue
        job_id = await gpu_queue_manager.submit_job(
            job_type="text-to-video",
            prompt=request.prompt,
            params={
                "width": request.width,
                "height": request.height,
                "num_frames": request.num_frames,
                "frame_rate": request.frame_rate,
                "steps": request.steps,
                "guidance_scale": request.guidance_scale,
                "seed": request.seed
            }
        )
        
        # Get job status
        job = await gpu_queue_manager.get_job_status(job_id)
        
        if job.status == JobStatus.RUNNING:
            message = f"Job assigned to GPU {job.gpu_id}"
        else:
            message = f"Job queued at position {job.queue_position}"
        
        return JobResponse(
            success=True,
            job_id=job_id,
            status=job.status.value,
            message=message,
            queue_position=job.queue_position,
            gpu_id=job.gpu_id
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate/image-to-video")
async def generate_image_to_video(
    prompt: str = Form(...),
    width: int = Form(704),
    height: int = Form(480),
    num_frames: int = Form(121),
    frame_rate: int = Form(25),
    steps: int = Form(30),
    guidance_scale: float = Form(3.0),
    seed: Optional[int] = Form(None),
    image: UploadFile = File(...)
):
    """
    Generate video from image + text prompt
    """
    try:
        # Save uploaded image
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        image_filename = f"upload_{timestamp}_{image.filename}"
        image_path = f"web_app/static/uploads/{image_filename}"
        
        with open(image_path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)
        
        # Submit job to queue
        job_id = await gpu_queue_manager.submit_job(
            job_type="image-to-video",
            prompt=prompt,
            params={
                "image_path": image_path,
                "width": width,
                "height": height,
                "num_frames": num_frames,
                "frame_rate": frame_rate,
                "steps": steps,
                "guidance_scale": guidance_scale,
                "seed": seed
            }
        )
        
        # Get job status
        job = await gpu_queue_manager.get_job_status(job_id)
        
        if job.status == JobStatus.RUNNING:
            message = f"Job assigned to GPU {job.gpu_id}"
        else:
            message = f"Job queued at position {job.queue_position}"
        
        return JSONResponse({
            "success": True,
            "job_id": job_id,
            "status": job.status.value,
            "message": message,
            "queue_position": job.queue_position,
            "gpu_id": job.gpu_id
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/job/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """
    Get status of a specific job
    """
    job = await gpu_queue_manager.get_job_status(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return JobStatusResponse(
        job_id=job.job_id,
        status=job.status.value,
        job_type=job.job_type,
        prompt=job.prompt,
        gpu_id=job.gpu_id,
        queue_position=job.queue_position,
        created_at=job.created_at.isoformat(),
        started_at=job.started_at.isoformat() if job.started_at else None,
        completed_at=job.completed_at.isoformat() if job.completed_at else None,
        output_path=job.output_path,
        error_message=job.error_message
    )


@app.get("/gallery", response_class=HTMLResponse)
async def gallery_page():
    """Serve gallery page"""
    return FileResponse("web_app/frontend/gallery.html")


@app.get("/api/videos/list")
async def list_videos():
    """List all generated videos"""
    import glob
    from pathlib import Path
    
    videos = []
    video_dir = Path("web_app/static/videos")
    
    if not video_dir.exists():
        return {"videos": [], "total": 0}
    
    # Find all .mp4 files
    for video_folder in sorted(video_dir.glob("video_*"), reverse=True):
        if video_folder.is_dir():
            mp4_files = list(video_folder.glob("*.mp4"))
            if mp4_files:
                video_file = mp4_files[0]
                folder_name = video_folder.name
                parts = folder_name.split('_')
                stat = video_file.stat()
                job_id_part = parts[-1] if len(parts) >= 4 else "unknown"
                job = None
                for j_id, j in gpu_queue_manager.jobs.items():
                    if j_id.startswith(job_id_part):
                        job = j
                        break
                
                video_info = {
                    "url": f"/static/videos/{video_folder.name}/{video_file.name}",
                    "filename": video_file.name,
                    "size": stat.st_size,
                    "created_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                    "job_id": job.job_id if job else job_id_part,
                    "prompt": job.prompt if job else "Unknown",
                    "width": job.params.get("width", 704) if job else 704,
                    "height": job.params.get("height", 480) if job else 480,
                    "num_frames": job.params.get("num_frames", 121) if job else 121,
                }
                videos.append(video_info)
    
    return {"videos": videos, "total": len(videos)}


@app.get("/api/queue/status")
async def get_queue_status():
    """
    Get current queue and GPU status
    """
    return gpu_queue_manager.get_queue_status()


@app.get("/api/jobs/history")
async def get_job_history(limit: int = 20):
    """
    Get job history
    """
    return gpu_queue_manager.get_job_history(limit=limit)


@app.get("/api/video/{filename}")
async def get_video(filename: str):
    """
    Serve generated video file
    """
    video_path = f"web_app/static/videos/{filename}"
    
    if not os.path.exists(video_path):
        raise HTTPException(status_code=404, detail="Video not found")
    
    return FileResponse(video_path, media_type="video/mp4")


# ============================================================================
# Health Check
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    status = gpu_queue_manager.get_queue_status()
    return {
        "status": "healthy",
        "queue_manager": "running",
        "gpus": status["gpus"],
        "queue_length": status["queue_length"]
    }


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("LTX-Video Web Interface")
    print("=" * 60)
    print("Features:")
    print("  - Text-to-Video generation")
    print("  - Image+Text-to-Video generation")
    print("  - Automatic GPU queue management (4 GPUs)")
    print("  - Real-time status updates")
    print("=" * 60)
    print("\nServer URLs:")
    print("  Main Page:        http://localhost:8000")
    print("  Text-to-Video:    http://localhost:8000/text-to-video")
    print("  Image-to-Video:   http://localhost:8000/image-to-video")
    print("  API Docs:         http://localhost:8000/docs")
    print("=" * 60)
    print()
    
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
