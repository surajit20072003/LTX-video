#!/usr/bin/env python3
"""
Video Generator Worker
Handles actual video generation using LTX-Video models
"""

import asyncio
import os
import sys
from pathlib import Path
from datetime import datetime
import random
import glob

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from ltx_video.inference import infer, InferenceConfig
from web_app.backend.gpu_queue_manager import gpu_queue_manager, JobStatus


async def generate_video(job_id: str):
    """
    Generate video for a job
    
    Args:
        job_id: Job ID to process
    """
    try:
        # Get job details
        job = await gpu_queue_manager.get_job_status(job_id)
        
        if not job:
            print(f"[Generator] Job {job_id[:8]} not found")
            return
        
        print(f"\n[Generator] Starting job {job_id[:8]} on GPU {job.gpu_id}")
        
        # Prepare parameters
        params = job.params
        prompt = job.prompt
        
        # Generate output filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"video_{timestamp}_{job_id[:8]}.mp4"
        output_path = f"web_app/static/videos/{output_filename}"
        
        # Ensure output directory exists
        os.makedirs("web_app/static/videos", exist_ok=True)
        
        # Prepare conditioning for image-to-video
        conditioning_media_paths = None
        conditioning_start_frames = None
        
        if job.job_type == "image-to-video" and "image_path" in params:
            conditioning_media_paths = [params["image_path"]]
            conditioning_start_frames = [0]
        
        # Set device
        device = f"cuda:{job.gpu_id}"
        
        # Generate seed if not provided
        seed = params.get("seed")
        if seed is None:
            seed = random.randint(0, 2**32 - 1)
        
        # Create inference config - Using 2B model for faster generation and less memory
        config = InferenceConfig(
            pipeline_config="configs/ltxv-2b-0.9.8-distilled.yaml",  # Smaller, faster model
            prompt=prompt,
            height=params.get("height", 480),
            width=params.get("width", 704),
            num_frames=params.get("num_frames", 121),
            frame_rate=params.get("frame_rate", 25),
            seed=seed,
            output_path=output_path,
            conditioning_media_paths=conditioning_media_paths,
            conditioning_start_frames=conditioning_start_frames,
        )
        
        print(f"[Generator] Config: {params.get('width')}x{params.get('height')}, {params.get('num_frames')} frames")
        print(f"[Generator] Device: cuda:{job.gpu_id}")
        print(f"[Generator] Prompt: {prompt[:100]}...")
        
        # Run inference in subprocess with CUDA_VISIBLE_DEVICES set
        # This is necessary because setting env var after CUDA init doesn't work
        import subprocess
        import json
        
        # Create a temporary config file
        config_data = {
            "pipeline_config": "configs/ltxv-2b-0.9.8-distilled.yaml",
            "prompt": prompt,
            "height": params.get("height", 480),
            "width": params.get("width", 704),
            "num_frames": params.get("num_frames", 121),
            "frame_rate": params.get("frame_rate", 25),
            "seed": seed,
            "output_path": output_path,
            "conditioning_media_paths": conditioning_media_paths,
            "conditioning_start_frames": conditioning_start_frames,
        }
        
        config_file = f"web_app/static/videos/config_{job_id[:8]}.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        try:
            # Run inference in subprocess with correct GPU (async)
            env = os.environ.copy()
            env['CUDA_VISIBLE_DEVICES'] = str(job.gpu_id)
            
            # Create async subprocess
            process = await asyncio.create_subprocess_exec(
                sys.executable,
                "-c",
                f"""
import json
import sys
sys.path.insert(0, '/nvme0n1-disk/LTX-Video')
from ltx_video.inference import infer, InferenceConfig

with open('{config_file}', 'r') as f:
    config_data = json.load(f)

config = InferenceConfig(**config_data)
infer(config)
""",
                env=env,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            # Wait for completion (non-blocking for other async tasks)
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                raise Exception(f"Inference failed: {stderr.decode()}")
            
            # Print output
            if stdout:
                print(stdout.decode())
            
            # LTX-Video creates a folder with the output_path name and puts the video inside
            # Find the actual video file
            video_files = glob.glob(f"{output_path}/*.mp4")
            
            if video_files:
                # Get the actual video file path
                actual_video_path = video_files[0]
                # Get just the filename for the URL
                video_filename = os.path.basename(actual_video_path)
                # Get the folder name
                folder_name = os.path.basename(output_path)
                
                # Update job status with correct path
                await gpu_queue_manager.update_job_status(
                    job_id=job_id,
                    status=JobStatus.COMPLETED,
                    output_path=f"/static/videos/{folder_name}/{video_filename}"
                )
                
                print(f"[Generator] ✓ Job {job_id[:8]} completed successfully")
                print(f"[Generator] Output: {actual_video_path}")
            else:
                raise Exception(f"Video file not found in {output_path}")
        
        finally:
            # Clean up config file
            try:
                if os.path.exists(config_file):
                    os.remove(config_file)
            except:
                pass
            
            # Clean up GPU memory
            try:
                import torch
                import gc
                
                # Clear CUDA cache
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                    gc.collect()
                    print(f"[Generator] GPU {job.gpu_id} memory cleaned")
            except Exception as cleanup_error:
                print(f"[Generator] Warning: GPU cleanup failed: {cleanup_error}")
    
    except Exception as e:
        print(f"[Generator] ✗ Job {job_id[:8]} failed: {e}")
        
        # Update job status to failed
        await gpu_queue_manager.update_job_status(
            job_id=job_id,
            status=JobStatus.FAILED,
            error_message=str(e)
        )


async def start_generation_worker():
    """
    Background worker that monitors running jobs and generates videos
    """
    print("[Generation Worker] Started")
    
    while True:
        try:
            # Get all running jobs
            running_jobs = [
                job_id for job_id, job in gpu_queue_manager.jobs.items()
                if job.status == JobStatus.RUNNING and job.output_path is None
            ]
            
            # Process each running job
            for job_id in running_jobs:
                # Generate video in background
                asyncio.create_task(generate_video(job_id))
            
            # Sleep before next check
            await asyncio.sleep(5)
        
        except Exception as e:
            print(f"[Generation Worker] Error: {e}")
            await asyncio.sleep(10)


if __name__ == "__main__":
    # Test video generation
    async def test():
        from web_app.backend.gpu_queue_manager import GPUQueueManager
        
        manager = GPUQueueManager(num_gpus=4)
        await manager.start()
        
        # Submit test job
        job_id = await manager.submit_job(
            job_type="text-to-video",
            prompt="A cat walking on a beach at sunset",
            params={
                "width": 704,
                "height": 480,
                "num_frames": 25,
                "frame_rate": 25,
                "steps": 20,
                "seed": 42
            }
        )
        
        print(f"Test job submitted: {job_id}")
        
        # Generate video
        await generate_video(job_id)
        
        await manager.stop()
    
    asyncio.run(test())
