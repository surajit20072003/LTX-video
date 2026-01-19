# LTX-Video FastAPI Server

## Why Use the Server?

**Problem**: Every time you run `run_ltx.py`, the model loads from scratch (~30-40 seconds)

**Solution**: FastAPI server keeps the model loaded in memory

**Result**: 
- First request: ~50 seconds (includes model loading)
- Subsequent requests: **~10-15 seconds** (no model loading!)

---

## Quick Start

### 1. Start the Server

```bash
# Activate conda environment
source ~/miniconda3/bin/activate ltx

# Start server (keeps running)
python server.py
```

Server will run on: `http://localhost:8000`

API docs: `http://localhost:8000/docs` (interactive Swagger UI)

### 2. Generate Videos

**Option A: Using Python Client**

```bash
# In a new terminal
source ~/miniconda3/bin/activate ltx
python client_example.py
```

**Option B: Using curl**

```bash
curl -X POST "http://localhost:8000/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "A cat walking on a beach at sunset",
    "num_frames": 121,
    "width": 704,
    "height": 480
  }'
```

**Option C: Using Python requests**

```python
import requests

response = requests.post("http://localhost:8000/generate", json={
    "prompt": "Ocean waves crashing on rocks",
    "num_frames": 257,  # 10 seconds
    "width": 704,
    "height": 480
})

result = response.json()
print(f"Video saved to: {result['output_path']}")
print(f"Generation time: {result['generation_time']}s")
```

---

## API Endpoints

### POST /generate

Generate a video from text prompt

**Request Body:**
```json
{
  "prompt": "Your text prompt",
  "width": 704,
  "height": 480,
  "num_frames": 121,
  "frame_rate": 25,
  "seed": 42,
  "image": null,
  "output": null
}
```

**Response:**
```json
{
  "success": true,
  "output_path": "outputs/video_20260116_083000.mp4",
  "generation_time": 12.5,
  "message": "Video generated in 0m 12s"
}
```

### GET /health

Check server health

**Response:**
```json
{
  "status": "healthy",
  "model_loaded": true,
  "timestamp": "2026-01-16T08:30:00"
}
```

### GET /models

List available model configs

---

## Image-to-Video

```python
import requests

response = requests.post("http://localhost:8000/generate", json={
    "prompt": "Person speaking naturally",
    "num_frames": 121,
    "image": "/nvme0n1-disk/LTX-Video/WhatsApp Image 2026-01-16 at 1.48.38 AM.jpeg",
    "width": 640,
    "height": 640
})
```

---

## Performance Comparison

| Method | First Run | Subsequent Runs |
|--------|-----------|-----------------|
| `run_ltx.py` | ~50s | ~50s (reloads model every time) |
| **FastAPI Server** | ~50s | **~10-15s** (model stays loaded) |

**Speedup**: **3-5x faster** for repeated generations!

---

## Tips

1. **Keep server running**: Don't stop the server between requests
2. **Multiple requests**: You can send multiple requests in parallel
3. **Different GPUs**: Modify `server.py` to use different GPU with `--device cuda:1`
4. **Production**: Use `gunicorn` or `uvicorn` with workers for production

---

## Stopping the Server

Press `Ctrl+C` in the terminal where server is running

---

## Troubleshooting

**Server not starting?**
```bash
# Check if port 8000 is already in use
lsof -i :8000

# Use different port
# Edit server.py, change port=8000 to port=8001
```

**CUDA out of memory?**
- Reduce `num_frames` or resolution
- Restart the server to clear GPU memory

---

## Advanced: Multiple Workers

For handling multiple concurrent requests:

```bash
uvicorn server:app --host 0.0.0.0 --port 8000 --workers 3
```

**Note**: Each worker loads the model separately, so 3 workers = 3x VRAM usage!

---

**Enjoy 3-5x faster video generation!** 🚀
