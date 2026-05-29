"""
FRIDAY Web Server -- FastAPI backend for the HUD dashboard.

Exposes FRIDAY's brain, status, and IoT controls as REST endpoints
that the web dashboard connects to.
"""

from __future__ import annotations

import asyncio
import json
import time
import platform
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import base64, tempfile, os, subprocess

# ── Bootstrap ffmpeg into PATH (in case shell wasn't restarted after winget install) ──
def _ensure_ffmpeg_in_path():
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, timeout=3)
        return  # Already in PATH
    except FileNotFoundError:
        pass
    import glob, os
    patterns = [
        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\**\bin\ffmpeg.exe"),
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
    ]
    for pattern in patterns:
        matches = glob.glob(pattern, recursive=True)
        if matches:
            ffmpeg_dir = os.path.dirname(matches[0])
            os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ.get("PATH", "")
            return

_ensure_ffmpeg_in_path()

from friday.config import get_settings
from friday.utils.logger import get_logger
from friday.brain.graph import build_graph
from friday.brain.autonomous import start_autonomous_core, stop_autonomous_core

log = get_logger("server")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup logic
    log.info("FRIDAY Server initializing...")
    # Initialize the LangGraph
    app.state.brain = build_graph()
    
    # Start the Autonomous Background Core
    start_autonomous_core()
    
    yield
    
    # Shutdown logic
    log.info("FRIDAY Server shutting down...")
    stop_autonomous_core()

app = FastAPI(title="FRIDAY AI", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files
STATIC_DIR = Path(__file__).parent / "dashboard"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def root():
    """Serve the FRIDAY HUD dashboard."""
    index = STATIC_DIR / "index.html"
    if index.exists():
        return FileResponse(str(index))
    return {"error": "Dashboard not found. Run from the friday directory."}


@app.get("/api/status")
async def get_status():
    """Get FRIDAY system status."""
    from friday.config import get_settings
    settings = get_settings()

    status = {
        "online": True,
        "version": "0.1.0",
        "codename": "LIMITLESS",
        "llm": {
            "provider": settings.llm_provider,
            "model": settings.resolved_llm_model,
            "active": settings.has_llm_key,
        },
        "multi_ai": {
            "count": settings.multi_ai_count,
            "consensus": settings.multi_ai_count > 1,
        },
        "tts": {
            "engine": "Cartesia Sonic 3" if settings.has_cartesia else "pyttsx3",
            "premium": settings.has_cartesia,
        },
        "stt": {
            "model": f"Faster-Whisper ({settings.whisper_model})",
            "device": settings.device,
        },
        "safety_mode": settings.safety_mode.value,
        "iot": {
            "home_assistant": settings.has_home_assistant,
            "mqtt": settings.has_mqtt,
        },
        "tools_count": 40,
        "imports_count": 110,
    }
    return JSONResponse(status)


@app.get("/api/system")
async def get_system_info():
    """Get real-time system metrics."""
    import psutil

    cpu_percent = psutil.cpu_percent(interval=0.5)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    return JSONResponse({
        "cpu": {
            "percent": cpu_percent,
            "cores": psutil.cpu_count(),
            "freq": psutil.cpu_freq().current if psutil.cpu_freq() else 0,
        },
        "memory": {
            "total_gb": round(mem.total / (1024**3), 1),
            "used_gb": round(mem.used / (1024**3), 1),
            "percent": mem.percent,
        },
        "disk": {
            "total_gb": round(disk.total / (1024**3), 1),
            "used_gb": round(disk.used / (1024**3), 1),
            "percent": round(disk.percent, 1),
        },
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "hostname": platform.node(),
        },
        "uptime": time.time(),
    })


@app.post("/api/chat")
async def chat(request: dict):
    """Send a message to FRIDAY's brain and get a response."""
    from friday.brain.graph import get_brain

    user_text = request.get("message", "")
    if not user_text:
        return JSONResponse({"error": "Empty message"}, status_code=400)

    brain = get_brain()

    thread_id = request.get("thread_id", f"web-{int(time.time())}")
    human_approved = request.get("human_approved", None)

    try:
        files = request.get("files", [])
        audio_data = request.get("audio", None)
        
        state = await asyncio.to_thread(
            brain.invoke,
            {
                "user_text": user_text, 
                "audio_verified": True,
                "files": files,
                "audio_data": audio_data,
                "human_approved": human_approved
            },
            config={"configurable": {"thread_id": thread_id}}
        )

        # Check if the execution was flagged as risky or blocked and wasn't pre-approved
        safety_verdict = state.get("safety_verdict", "safe")
        if safety_verdict in ("risky", "blocked") and human_approved is None:
            log.warning(f"Safety gate triggered in server for thread {thread_id} ({safety_verdict}) — returning approval request")
            return JSONResponse({
                "status": "needs_approval",
                "verdict": safety_verdict,
                "reasons": state.get("risk_reasons", []),
                "task": user_text,
                "code": state.get("generated_code", "") or user_text,
                "thread_id": thread_id,
            })

        return JSONResponse({
            "response": state.get("response_text", ""),
            "intent": state.get("intent", ""),
            "confidence": state.get("intent_confidence", 0),
            "safety_verdict": safety_verdict,
            "execution_result": state.get("execution_result", ""),
            "emotional_state": state.get("emotional_state", "Focused"),
            "thread_id": thread_id,
        })

    except Exception as e:
        log.error(f"Chat endpoint error: {e}", exc_info=True)
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/transcribe")
async def transcribe_audio(request: dict):
    """
    Transcribe browser-recorded audio (base64 webm/ogg) to text using Faster-Whisper.
    The browser's MediaRecorder sends audio/webm — we convert to WAV then run STT.
    """
    audio_b64 = request.get("audio", "")
    if not audio_b64:
        return JSONResponse({"error": "No audio data provided"}, status_code=400)

    try:
        # Strip data URI prefix if present (data:audio/webm;base64,...)
        if "," in audio_b64:
            audio_b64 = audio_b64.split(",", 1)[1]

        audio_bytes = base64.b64decode(audio_b64)

        # Write to temp webm file
        with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp_in:
            tmp_in.write(audio_bytes)
            tmp_in_path = tmp_in.name

        tmp_out_path = tmp_in_path.replace(".webm", ".wav")

        # Convert webm -> wav using ffmpeg (best) or pydub fallback
        converted = False
        try:
            result = subprocess.run(
                ["ffmpeg", "-y", "-i", tmp_in_path,
                 "-ar", "16000", "-ac", "1", "-f", "wav", tmp_out_path],
                capture_output=True, timeout=15
            )
            converted = result.returncode == 0
        except Exception:
            pass

        if not converted:
            # Fallback: try pydub
            try:
                from pydub import AudioSegment
                seg = AudioSegment.from_file(tmp_in_path)
                seg = seg.set_frame_rate(16000).set_channels(1).set_sample_width(2)
                seg.export(tmp_out_path, format="wav")
                converted = True
            except Exception as e:
                log.error(f"Audio conversion failed: {e}")
                return JSONResponse({"error": f"Audio conversion failed. Install ffmpeg: {e}"}, status_code=500)

        # Run Faster-Whisper STT
        import numpy as np
        import wave
        with wave.open(tmp_out_path, 'rb') as wf:
            frames = wf.readframes(wf.getnframes())
            audio_np = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0

        from friday.stt.transcriber import Transcriber
        transcriber = Transcriber()
        text = transcriber.transcribe(audio_np)

        # Cleanup
        for p in [tmp_in_path, tmp_out_path]:
            try: os.unlink(p)
            except Exception: pass

        if not text:
            return JSONResponse({"text": "", "warning": "No speech detected. Speak clearly into your mic."})

        log.info(f"Browser voice transcribed: '{text}'")
        return JSONResponse({"text": text})

    except Exception as e:
        log.error(f"Transcription error: {e}", exc_info=True)
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/speak")
async def speak(request: dict):
    """Convert text to speech using Cartesia."""
    from friday.tts.synthesizer import Synthesizer

    text = request.get("text", "")
    if not text:
        return JSONResponse({"error": "Empty text"}, status_code=400)

    synth = Synthesizer()
    synth.speak(text)

    return JSONResponse({"status": "spoken", "text": text})


def start_server(host: str = "127.0.0.1", port: int = 5000):
    """Start the FRIDAY web server."""
    import uvicorn
    uvicorn.run(
        "friday.server:app", 
        host=host, 
        port=port,
        reload=False,
        log_level="info",
        timeout_keep_alive=120,  # Keep connections alive for 120s (AI responses can be slow)
    )
