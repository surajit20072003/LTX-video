# LTX-Video Setup - Quick Start Guide

## Setup Complete! ✓

LTX-Video has been installed with Python 3.10 in a conda environment.

## How to Use

### 1. Activate the Environment

```bash
source ~/miniconda3/bin/activate ltx
cd /nvme0n1-disk/LTX-Video
```

### 2. Generate a Video

#### Basic Text-to-Video:
```bash
python run_ltx.py --prompt "A cat walking on a beach at sunset"
```

#### With Custom Parameters:
```bash
python run_ltx.py \
  --prompt "A drone shot of a futuristic city at night with neon lights" \
  --width 704 \
  --height 480 \
  --num_frames 121 \
  --steps 30 \
  --seed 42 \
  --output outputs/my_video.mp4
```

#### Image-to-Video:
```bash
python run_ltx.py \
  --prompt "The person starts walking forward" \
  --image /path/to/your/image.jpg \
  --num_frames 121
```

### 3. Available Options

- `--prompt`: Text description of the video (required)
- `--output`: Output video path (default: outputs/video_TIMESTAMP.mp4)
- `--width`: Video width (default: 704)
- `--height`: Video height (default: 480)
- `--num_frames`: Number of frames, must be 8n+1 (default: 121)
- `--fps`: Frames per second (default: 25)
- `--steps`: Inference steps, more = better quality but slower (default: 30)
- `--guidance_scale`: How closely to follow the prompt (default: 3.0)
- `--seed`: Random seed for reproducibility (default: 42)
- `--image`: Input image for image-to-video generation
- `--device`: GPU device (default: cuda:0, can use cuda:1, cuda:2 for other GPUs)
- `--model_config`: Model config file (default: configs/ltxv-13b-0.9.8-distilled.yaml)

### 4. Example Prompts

**Good prompts are detailed and descriptive:**

```bash
# Cinematic shot
python run_ltx.py --prompt "A cinematic drone shot flying over a misty mountain range at sunrise, golden light breaking through clouds, camera slowly panning right"

# Action scene
python run_ltx.py --prompt "A skateboarder performing a kickflip in slow motion, urban skate park background, afternoon sunlight, camera follows the board"

# Nature scene
python run_ltx.py --prompt "Ocean waves crashing on a rocky shore, seagulls flying overhead, dramatic cloudy sky, camera static wide shot"
```

## GPU Information

Your system has **3x NVIDIA A100-SXM4-40GB GPUs** available.

- Use `--device cuda:0` for GPU 0 (default)
- Use `--device cuda:1` for GPU 1
- Use `--device cuda:2` for GPU 2

## Model Information

**Default Model**: ltxv-13b-0.9.8-distilled (13B parameters, distilled for faster inference)

The model weights will automatically download from Hugging Face on first run (~19GB).

## Output Location

Generated videos are saved to `/nvme0n1-disk/LTX-Video/outputs/`

## Tips

1. **Faster Generation**: Use fewer `--steps` (e.g., 20) for quicker results
2. **Better Quality**: Use more `--steps` (e.g., 40-50) for higher quality
3. **Frame Count**: Must be `8n + 1` (e.g., 25, 33, 41, 49, 57, 65, 73, 81, 89, 97, 105, 113, 121, etc.)
4. **Resolution**: Keep under 720x1280 for best results
5. **Prompt Writing**: Be specific about camera movement, lighting, and actions

## Troubleshooting

If you get CUDA errors, check GPU availability:
```bash
source ~/miniconda3/bin/activate ltx
python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}'); print(f'GPU count: {torch.cuda.device_count()}')"
```

## Alternative: Using the Original Script

You can also use the original inference script:
```bash
python inference.py \
  --prompt "Your prompt here" \
  --height 480 \
  --width 704 \
  --num_frames 121 \
  --seed 42 \
  --pipeline_config configs/ltxv-13b-0.9.8-distilled.yaml
```

---

**Enjoy creating videos with LTX-Video!** 🎬
