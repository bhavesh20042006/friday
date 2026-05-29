"""
FRIDAY Multi-Modal Pre-Processing Node.

Handles decoding and parsing of incoming files, images, and audio before
the classifier and LLM see the prompt.
"""

from __future__ import annotations

import base64
import os
import tempfile
from pathlib import Path

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

from friday.brain.state import FridayStateSchema
from friday.utils.logger import get_logger

log = get_logger("brain")


def process_multimodal(state: FridayStateSchema) -> dict:
    """
    LangGraph node: Pre-process audio and documents into text.
    Images are passed through for the vision model.
    """
    user_text = state.get("user_text", "")
    files = state.get("files", [])
    audio_data = state.get("audio_data")

    # 1. Process Audio
    if audio_data:
        try:
            log.info("Processing incoming audio recording...")
            # Audio base64 usually looks like: data:audio/webm;codecs=opus;base64,GkXfo...
            if "," in audio_data:
                audio_data = audio_data.split(",")[1]
            
            audio_bytes = base64.b64decode(audio_data)
            
            # Save temporarily to send to Whisper
            with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
                tmp.write(audio_bytes)
                tmp_path = tmp.name

            # Use Groq Whisper API for lightning-fast transcription
            from friday.config import get_settings
            settings = get_settings()
            
            if settings.llm_provider == "groq" and settings.has_llm_key:
                from groq import Groq
                client = Groq(api_key=settings.groq_api_key)
                with open(tmp_path, "rb") as audio_file:
                    log.info("Sending to Groq Whisper API...")
                    transcription = client.audio.transcriptions.create(
                        file=("audio.webm", audio_file.read()),
                        model="whisper-large-v3",
                        response_format="text"
                    )
                
                if transcription:
                    log.info(f"Transcribed: '{transcription}'")
                    # If user typed nothing, replace user_text. Else append.
                    if not user_text:
                        user_text = transcription
                    else:
                        user_text += f"\n[Voice Transcription: {transcription}]"
            
            os.remove(tmp_path)
        except Exception as e:
            log.error(f"Failed to process audio: {e}")
            user_text += f"\n[Failed to transcribe audio attachment]"

    # 2. Process Documents
    new_files = []
    has_images = False
    for file_obj in files:
        name = file_obj.get("name", "unknown")
        mime = file_obj.get("type", "")
        b64_data = file_obj.get("data", "")
        
        if "," in b64_data:
            b64_data = b64_data.split(",")[1]

        if mime.startswith("image/"):
            has_images = True
            new_files.append(file_obj) # Pass image along for Vision LLM
            
        elif mime == "application/pdf":
            try:
                log.info(f"Extracting text from PDF: {name}")
                if fitz is None:
                    user_text += f"\n[Error: PyMuPDF not installed. Could not read {name}]"
                    continue
                
                pdf_bytes = base64.b64decode(b64_data)
                doc = fitz.open(stream=pdf_bytes, filetype="pdf")
                text = ""
                for page in doc:
                    text += page.get_text() + "\n"
                
                user_text += f"\n\n--- CONTENT OF {name} ---\n{text}\n--- END OF {name} ---\n"
            except Exception as e:
                log.error(f"Failed to parse PDF {name}: {e}")
                
        elif mime.startswith("text/") or name.endswith((".txt", ".md", ".json", ".csv")):
            try:
                log.info(f"Extracting text from document: {name}")
                text_bytes = base64.b64decode(b64_data)
                text = text_bytes.decode('utf-8')
                user_text += f"\n\n--- CONTENT OF {name} ---\n{text}\n--- END OF {name} ---\n"
            except Exception as e:
                log.error(f"Failed to parse text doc {name}: {e}")

    return {
        "user_text": user_text.strip(),
        "files": new_files # Contains only images now, text is in user_text
    }
