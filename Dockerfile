# F.R.I.D.A.Y. Cloud Deployment Image
# Allows FRIDAY to run autonomously 24/7 on AWS/GCP/DigitalOcean

FROM python:3.10-slim

WORKDIR /app

# Install system dependencies (OpenCV, cryptography, etc)
RUN apt-get update && apt-get install -y \
    build-essential \
    libgl1-mesa-glx \
    libglib2.0-0 \
    nmap \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements if we had them, but we will just copy everything
COPY . /app/

# Install python dependencies
RUN pip install --no-cache-dir -r requirements.txt || true
# Fallback install core packages if requirements.txt is missing/incomplete
RUN pip install fastapi uvicorn smolagents langchain langchain-core litellm \
    textblob nltk PyPDF2 cryptography plotly networkx yfinance wikipedia \
    opencv-python python-dotenv requests beautifulsoup4 arxiv paho-mqtt tinytuya

# Expose the HUD port
EXPOSE 5000

# Start the server (which will now include the autonomous background thread)
CMD ["python", "-m", "friday", "dashboard", "--port", "5000", "--host", "0.0.0.0"]
