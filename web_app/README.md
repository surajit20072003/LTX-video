# LTX-Video Web Application

Complete web interface for LTX-Video with GPU queue management.

## Features

- 🎬 **Text-to-Video Generation** - Create videos from text prompts
- 🖼️ **Image-to-Video Generation** - Animate images with AI
- ⚡ **Smart GPU Queue** - Automatic GPU assignment across 4 GPUs
- 📊 **Real-time Status** - Live queue and GPU monitoring
- 🎯 **High Quality** - Up to 1080p video generation

## Directory Structure

```
web_app/
├── backend/
│   ├── gpu_queue_manager.py  # GPU queue management system
│   ├── server.py              # FastAPI web server
│   └── video_generator.py     # Video generation worker
├── frontend/
│   ├── css/
│   │   └── style.css          # Global styles
│   ├── js/
│   │   ├── app.js             # Shared utilities
│   │   ├── text-to-video.js   # Text-to-video logic
│   │   └── image-to-video.js  # Image-to-video logic
│   ├── index.html             # Landing page
│   ├── text-to-video.html     # Text-to-video interface
│   └── image-to-video.html    # Image-to-video interface
└── static/
    ├── videos/                # Generated videos
    └── uploads/               # Uploaded images
```

## Installation

1. Ensure LTX-Video is installed:
```bash
cd /nvme0n1-disk/LTX-Video
source ~/miniconda3/bin/activate ltx
```

2. Install additional dependencies:
```bash
pip install fastapi uvicorn python-multipart
```

## Usage

### Start the Server

```bash
cd /nvme0n1-disk/LTX-Video
python web_app/backend/server.py
```

The server will start on `http://localhost:8000`

### Access the Interface

- **Main Page**: http://localhost:8000
- **Text-to-Video**: http://localhost:8000/text-to-video
- **Image-to-Video**: http://localhost:8000/image-to-video
- **API Docs**: http://localhost:8000/docs

## How It Works

### GPU Queue System

1. **Job Submission**: When you submit a generation request, it's added to the queue
2. **GPU Check**: System checks all 4 GPUs for availability (< 10% memory usage = free)
3. **Assignment**: If a GPU is free, job starts immediately. Otherwise, it's queued
4. **Processing**: Background worker monitors queue and assigns jobs as GPUs become free
5. **Completion**: Video is saved and made available for download

### API Endpoints

- `POST /api/generate/text-to-video` - Submit text-to-video job
- `POST /api/generate/image-to-video` - Submit image-to-video job
- `GET /api/job/{job_id}` - Get job status
- `GET /api/queue/status` - Get queue and GPU status
- `GET /api/jobs/history` - Get job history

## Configuration

Edit `web_app/backend/gpu_queue_manager.py` to adjust:
- Number of GPUs: `num_gpus=4`
- Memory threshold: `memory_threshold_percent=10.0`

Edit `web_app/backend/server.py` to change:
- Server port: `port=8000`

Edit `web_app/backend/video_generator.py`:
```python
pipeline_config="configs/ltxv-2b-0.9.8-distilled.yaml"  # 2B model (faster, less memory)
# or
pipeline_config="configs/ltxv-13b-0.9.8-distilled.yaml"  # 13B model (better quality, more memory)
```

## Tips

- **Faster Generation**: Use 480p resolution and fewer frames
- **Better Quality**: Use 1080p and more inference steps (40-50)
- **Frame Count**: Must be 8n+1 (9, 17, 25, 33, 41, 49, 57, 65, 73, 81, 89, 97, 105, 113, 121, etc.)
- **Prompts**: Be detailed and descriptive for best results

## Troubleshooting

### Server won't start
```bash
# Check if port 8000 is in use
lsof -i :8000

# Kill process if needed
kill -9 <PID>
```

### GPU not detected
```bash
# Check GPU availability
nvidia-smi

# Verify CUDA
python -c "import torch; print(torch.cuda.is_available())"
```

### Generation fails
- Check GPU memory: `nvidia-smi`
- Check server logs for errors
- Ensure model files are downloaded
- Verify input parameters are valid

## Development

### Run in development mode
```bash
uvicorn web_app.backend.server:app --reload --host 0.0.0.0 --port 8000
```

### Test GPU queue manager
```bash
python web_app/backend/gpu_queue_manager.py
```

## License

Same as LTX-Video project
