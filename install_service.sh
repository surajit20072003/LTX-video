#!/bin/bash
# Install LTX-Video Web Service

echo "Installing LTX-Video Web Service..."

# Create logs directory
mkdir -p /nvme0n1-disk/LTX-Video/logs

# Copy service file to systemd
sudo cp ltx-video-web.service /etc/systemd/system/

# Reload systemd
sudo systemctl daemon-reload

# Enable service (start on boot)
sudo systemctl enable ltx-video-web.service

# Start service
sudo systemctl start ltx-video-web.service

echo ""
echo "✓ Service installed and started!"
echo ""
echo "Useful commands:"
echo "  sudo systemctl status ltx-video-web    # Check status"
echo "  sudo systemctl stop ltx-video-web      # Stop service"
echo "  sudo systemctl start ltx-video-web     # Start service"
echo "  sudo systemctl restart ltx-video-web   # Restart service"
echo "  sudo journalctl -u ltx-video-web -f    # View live logs"
echo "  tail -f logs/ltx-video-web.log         # View application logs"
echo ""
