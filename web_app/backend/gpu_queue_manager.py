#!/usr/bin/env python3
"""
GPU Queue Manager for LTX-Video
Automatically detects free GPUs and assigns jobs or queues them
"""

import asyncio
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, List
import uuid
import json


class JobStatus(Enum):
    """Job status enumeration"""
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class GPUStatus(Enum):
    """GPU status enumeration"""
    FREE = "free"
    BUSY = "busy"
    ERROR = "error"


@dataclass
class Job:
    """Represents a video generation job"""
    job_id: str
    job_type: str  # "text-to-video" or "image-to-video"
    prompt: str
    params: Dict
    status: JobStatus = JobStatus.QUEUED
    gpu_id: Optional[int] = None
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    output_path: Optional[str] = None
    error_message: Optional[str] = None
    queue_position: Optional[int] = None


@dataclass
class GPUInfo:
    """GPU information"""
    gpu_id: int
    status: GPUStatus
    memory_used_mb: float
    memory_total_mb: float
    memory_percent: float
    current_job: Optional[str] = None  # job_id if busy


class GPUQueueManager:
    """
    Manages GPU allocation and job queueing
    Supports 4 GPUs with automatic availability detection
    """
    
    def __init__(self, num_gpus: int = 4, memory_threshold_percent: float = 10.0):
        """
        Initialize GPU Queue Manager
        
        Args:
            num_gpus: Number of GPUs available (default: 4)
            memory_threshold_percent: GPU is considered free if memory usage < this % (default: 10%)
        """
        self.num_gpus = num_gpus
        self.memory_threshold_percent = memory_threshold_percent
        
        # Job tracking
        self.jobs: Dict[str, Job] = {}
        self.job_queue: List[str] = []  # List of job_ids in queue
        self.gpu_assignments: Dict[int, Optional[str]] = {i: None for i in range(num_gpus)}
        
        # Thread safety
        self.lock = asyncio.Lock()
        
        # Background worker
        self.worker_task: Optional[asyncio.Task] = None
        self.running = False
        
        print(f"[GPU Queue Manager] Initialized with {num_gpus} GPUs")
        print(f"[GPU Queue Manager] Memory threshold: {memory_threshold_percent}%")
    
    def get_gpu_status(self) -> List[GPUInfo]:
        """
        Get current status of all GPUs using nvidia-smi
        
        Returns:
            List of GPUInfo objects
        """
        gpu_infos = []
        
        try:
            # Query nvidia-smi for GPU memory usage
            cmd = [
                "nvidia-smi",
                "--query-gpu=index,memory.used,memory.total",
                "--format=csv,noheader,nounits"
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            
            if result.returncode != 0:
                print(f"[GPU Status] Error querying nvidia-smi: {result.stderr}")
                return [GPUInfo(i, GPUStatus.ERROR, 0, 0, 0) for i in range(self.num_gpus)]
            
            lines = result.stdout.strip().split('\n')
            
            for line in lines[:self.num_gpus]:
                parts = line.split(',')
                if len(parts) >= 3:
                    gpu_id = int(parts[0].strip())
                    memory_used = float(parts[1].strip())
                    memory_total = float(parts[2].strip())
                    memory_percent = (memory_used / memory_total * 100) if memory_total > 0 else 0
                    
                    # Determine status
                    if memory_percent < self.memory_threshold_percent:
                        status = GPUStatus.FREE
                    else:
                        status = GPUStatus.BUSY
                    
                    current_job = self.gpu_assignments.get(gpu_id)
                    
                    gpu_infos.append(GPUInfo(
                        gpu_id=gpu_id,
                        status=status,
                        memory_used_mb=memory_used,
                        memory_total_mb=memory_total,
                        memory_percent=memory_percent,
                        current_job=current_job
                    ))
        
        except Exception as e:
            print(f"[GPU Status] Exception: {e}")
            return [GPUInfo(i, GPUStatus.ERROR, 0, 0, 0) for i in range(self.num_gpus)]
        
        return gpu_infos
    
    def find_free_gpu(self) -> Optional[int]:
        """
        Find a free GPU based on actual memory usage
        
        Returns:
            GPU ID if free GPU found, None otherwise
        """
        gpu_infos = self.get_gpu_status()
        
        # A GPU is free if:
        # 1. Memory usage is below threshold (< 10%)
        # 2. No job is currently assigned to it
        free_gpus = []
        for g in gpu_infos:
            if g.status == GPUStatus.FREE and self.gpu_assignments.get(g.gpu_id) is None:
                free_gpus.append(g)
        
        if not free_gpus:
            return None
        
        # Return GPU with lowest memory usage
        free_gpus.sort(key=lambda x: x.memory_percent)
        return free_gpus[0].gpu_id
    
    async def submit_job(self, job_type: str, prompt: str, params: Dict) -> str:
        """
        Submit a new job
        
        Args:
            job_type: "text-to-video" or "image-to-video"
            prompt: Text prompt
            params: Generation parameters
        
        Returns:
            job_id
        """
        async with self.lock:
            job_id = str(uuid.uuid4())
            
            job = Job(
                job_id=job_id,
                job_type=job_type,
                prompt=prompt,
                params=params,
                status=JobStatus.QUEUED
            )
            
            self.jobs[job_id] = job
            
            # Try to assign to free GPU immediately
            free_gpu = self.find_free_gpu()
            
            if free_gpu is not None:
                # Assign immediately
                job.gpu_id = free_gpu
                job.status = JobStatus.RUNNING
                job.started_at = datetime.now()
                self.gpu_assignments[free_gpu] = job_id
                print(f"[Job {job_id[:8]}] Assigned to GPU {free_gpu} immediately")
            else:
                # Add to queue
                self.job_queue.append(job_id)
                job.queue_position = len(self.job_queue)
                print(f"[Job {job_id[:8]}] Added to queue at position {job.queue_position}")
            
            return job_id
    
    async def get_job_status(self, job_id: str) -> Optional[Job]:
        """Get job status"""
        return self.jobs.get(job_id)
    
    async def update_job_status(self, job_id: str, status: JobStatus, 
                               output_path: Optional[str] = None,
                               error_message: Optional[str] = None):
        """
        Update job status
        
        Args:
            job_id: Job ID
            status: New status
            output_path: Output video path (if completed)
            error_message: Error message (if failed)
        """
        async with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return
            
            job.status = status
            
            if status == JobStatus.COMPLETED:
                job.completed_at = datetime.now()
                job.output_path = output_path
                # Free up GPU
                if job.gpu_id is not None:
                    self.gpu_assignments[job.gpu_id] = None
                    print(f"[Job {job_id[:8]}] Completed, GPU {job.gpu_id} freed")
            
            elif status == JobStatus.FAILED:
                job.completed_at = datetime.now()
                job.error_message = error_message
                # Free up GPU
                if job.gpu_id is not None:
                    self.gpu_assignments[job.gpu_id] = None
                    print(f"[Job {job_id[:8]}] Failed, GPU {job.gpu_id} freed")
    
    async def process_queue(self):
        """Background worker to process queued jobs"""
        while self.running:
            try:
                async with self.lock:
                    if self.job_queue:
                        # Check for free GPU
                        free_gpu = self.find_free_gpu()
                        
                        if free_gpu is not None:
                            # Get next job from queue
                            job_id = self.job_queue.pop(0)
                            job = self.jobs.get(job_id)
                            
                            if job and job.status == JobStatus.QUEUED:
                                # Assign to GPU
                                job.gpu_id = free_gpu
                                job.status = JobStatus.RUNNING
                                job.started_at = datetime.now()
                                job.queue_position = None
                                self.gpu_assignments[free_gpu] = job_id
                                
                                print(f"[Queue] Assigned job {job_id[:8]} to GPU {free_gpu}")
                        
                        # Update queue positions
                        for idx, job_id in enumerate(self.job_queue):
                            job = self.jobs.get(job_id)
                            if job:
                                job.queue_position = idx + 1
                
                # Sleep before next check
                await asyncio.sleep(2)  # Check every 2 seconds
            
            except Exception as e:
                print(f"[Queue Worker] Error: {e}")
                await asyncio.sleep(5)
    
    async def start(self):
        """Start the queue manager"""
        self.running = True
        self.worker_task = asyncio.create_task(self.process_queue())
        print("[GPU Queue Manager] Started background worker")
    
    async def stop(self):
        """Stop the queue manager"""
        self.running = False
        if self.worker_task:
            self.worker_task.cancel()
            try:
                await self.worker_task
            except asyncio.CancelledError:
                pass
        print("[GPU Queue Manager] Stopped")
    
    def get_queue_status(self) -> Dict:
        """
        Get current queue status
        
        Returns:
            Dictionary with queue and GPU information
        """
        gpu_infos = self.get_gpu_status()
        
        return {
            "gpus": [
                {
                    "gpu_id": g.gpu_id,
                    "status": g.status.value,
                    "memory_used_mb": g.memory_used_mb,
                    "memory_total_mb": g.memory_total_mb,
                    "memory_percent": round(g.memory_percent, 2),
                    "current_job": g.current_job[:8] if g.current_job else None
                }
                for g in gpu_infos
            ],
            "queue_length": len(self.job_queue),
            "total_jobs": len(self.jobs),
            "running_jobs": sum(1 for j in self.jobs.values() if j.status == JobStatus.RUNNING),
            "completed_jobs": sum(1 for j in self.jobs.values() if j.status == JobStatus.COMPLETED),
            "failed_jobs": sum(1 for j in self.jobs.values() if j.status == JobStatus.FAILED)
        }
    
    def get_job_history(self, limit: int = 20) -> List[Dict]:
        """
        Get recent job history
        
        Args:
            limit: Maximum number of jobs to return
        
        Returns:
            List of job dictionaries
        """
        jobs = sorted(self.jobs.values(), key=lambda x: x.created_at, reverse=True)[:limit]
        
        return [
            {
                "job_id": j.job_id,
                "job_type": j.job_type,
                "prompt": j.prompt[:100] + "..." if len(j.prompt) > 100 else j.prompt,
                "status": j.status.value,
                "gpu_id": j.gpu_id,
                "created_at": j.created_at.isoformat(),
                "started_at": j.started_at.isoformat() if j.started_at else None,
                "completed_at": j.completed_at.isoformat() if j.completed_at else None,
                "output_path": j.output_path,
                "queue_position": j.queue_position
            }
            for j in jobs
        ]


# Global instance
gpu_queue_manager = GPUQueueManager(num_gpus=4)


if __name__ == "__main__":
    # Test the GPU queue manager
    async def test():
        manager = GPUQueueManager(num_gpus=4)
        await manager.start()
        
        print("\n=== GPU Status ===")
        status = manager.get_queue_status()
        print(json.dumps(status, indent=2))
        
        print("\n=== Submitting test jobs ===")
        job1 = await manager.submit_job("text-to-video", "Test prompt 1", {})
        job2 = await manager.submit_job("text-to-video", "Test prompt 2", {})
        
        print(f"\nJob 1: {job1}")
        print(f"Job 2: {job2}")
        
        await asyncio.sleep(2)
        
        print("\n=== Queue Status ===")
        status = manager.get_queue_status()
        print(json.dumps(status, indent=2))
        
        await manager.stop()
    
    asyncio.run(test())
