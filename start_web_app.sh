#!/bin/bash
# LTX-Video Web Application Startup Script

echo "=========================================="
echo "LTX-Video Web Application"
echo "=========================================="
echo ""

# Activate conda environment
echo "Activating conda environment..."
source ~/miniconda3/bin/activate ltx

# Check if we're in the right directory
if [ ! -d "web_app" ]; then
    echo "Error: web_app directory not found!"
    echo "Please run this script from /nvme0n1-disk/LTX-Video"
    exit 1
fi

# Install dependencies if needed
echo "Checking dependencies..."
pip install -q fastapi uvicorn python-multipart 2>/dev/null

# Check GPU availability
echo ""
echo "Checking GPU availability..."
nvidia-smi --query-gpu=index,name,memory.total --format=csv,noheader

echo ""
echo "=========================================="
echo "Starting LTX-Video Web Server..."
echo "=========================================="
echo ""
echo "Server will be available at:"
echo "  Main Page:        http://localhost:8000"
echo "  Text-to-Video:    http://localhost:8000/text-to-video"
echo "  Image-to-Video:   http://localhost:8000/image-to-video"
echo "  API Docs:         http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop the server"
echo "=========================================="
echo ""

# Start the server
python web_app/backend/server.py
