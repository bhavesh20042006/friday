#!/bin/bash

# FRIDAY VPS Deployment Script
# Use this script to deploy FRIDAY directly on an Ubuntu/Debian Linux VPS.

echo "Starting FRIDAY deployment setup..."

# 1. Update system and install dependencies
sudo apt-get update
sudo apt-get install -y python3.10 python3.10-venv python3-pip build-essential \
    libgl1-mesa-glx libglib2.0-0 nmap curl

# 2. Set up Python Virtual Environment
echo "Setting up Python Virtual Environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
fi

source venv/bin/activate

# 3. Install Python requirements
echo "Installing FRIDAY dependencies..."
# Fallback install if requirements.txt doesn't exist yet
pip install --upgrade pip
pip install fastapi uvicorn smolagents langchain langchain-core litellm textblob nltk PyPDF2 cryptography plotly networkx yfinance wikipedia opencv-python python-dotenv requests beautifulsoup4 arxiv paho-mqtt tinytuya

# 4. Set up systemd service
echo "Configuring systemd service..."
sudo cp friday.service /etc/systemd/system/friday.service

# Reload systemd, enable and start FRIDAY
sudo systemctl daemon-reload
sudo systemctl enable friday.service
sudo systemctl restart friday.service

echo "Deployment complete! FRIDAY is now running autonomously in the background."
echo "Check status with: sudo systemctl status friday.service"
echo "View logs with: sudo journalctl -u friday.service -f"
