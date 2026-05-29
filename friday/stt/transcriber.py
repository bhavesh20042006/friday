"""
FRIDAY Transcriber — Faster-Whisper speech-to-text engine.

Uses CTranslate2-optimized Whisper for 4x faster transcription than
the original OpenAI Whisper. Supports INT8 quantization and beam_size=1
for lowest-latency operation.
"""

from __future__ import annotations

import time

import numpy as np

from friday.config import get_settings
from friday.utils.events import event_bus
from friday.utils.logger import get_logger

log = get_logger("stt")


class Transcriber:
    """
    Speech-to-text engine using Faster-Whisper.

    Converts audio numpy arrays to text with near-zero latency.
    Optimized for real-time voice assistant usage.
    """

    def __init__(self):
        self._model = None
        self._initialized = False
        self._settings = get_settings()

    def _ensure_loaded(self):
        """Lazy-load the Faster-Whisper model."""
        if self._initialized:
            return

        model_size = self._settings.whisper_model
        device = self._settings.device

        log.info(f"Loading Faster-Whisper model: [bold]{model_size}[/] on [bold]{device}[/]")

        try:
            from faster_whisper import WhisperModel

            # Select compute type based on device
            if device == "cuda":
                compute_type = "float16"
            else:
                compute_type = "int8"

            self._model = WhisperModel(
                model_size,
                device=device,
                compute_type=compute_type,
                download_root=None,  # Uses default cache
            )

            self._initialized = True
            log.info(f"Whisper model loaded ✓ (compute_type={compute_type})")

        except Exception as e:
            log.error(f"Failed to load Whisper model: {e}")
            raise

    def transcribe(
        self,
        audio: np.ndarray,
        language: str | None = "en",
    ) -> str:
        """
        Transcribe audio to text.

        Args:
            audio: Float32 numpy array, 16kHz mono.
            language: Language code (e.g., 'en'). None = auto-detect.

        Returns:
            Transcribed text string.
        """
        self._ensure_loaded()

        start_time = time.time()

        # Ensure correct dtype and shape
        if audio.dtype != np.float32:
            audio = audio.astype(np.float32)

        # Transcribe with optimized settings
        segments, info = self._model.transcribe(
            audio,
            beam_size=1,            # Fastest possible
            language=language,
            vad_filter=True,        # Filter out non-speech
            vad_parameters=dict(
                min_silence_duration_ms=300,
            ),
            without_timestamps=True,
            condition_on_previous_text=False,  # Faster, avoids hallucinations
        )

        # Collect all segment texts
        text_parts = []
        for segment in segments:
            text_parts.append(segment.text.strip())

        full_text = " ".join(text_parts).strip()

        # Clean up common artifacts
        full_text = self._clean_text(full_text)

        elapsed = time.time() - start_time
        audio_duration = len(audio) / 16000

        log.info(
            f"Transcribed {audio_duration:.1f}s audio → "
            f"\"{full_text[:80]}{'...' if len(full_text) > 80 else ''}\" "
            f"({elapsed:.2f}s, {audio_duration/elapsed:.1f}x realtime)"
        )

        # Emit event
        event_bus.emit("transcription_complete", {
            "text": full_text,
            "duration": elapsed,
            "audio_duration": audio_duration,
            "language": info.language if info else "en",
        })

        return full_text

    @staticmethod
    def _clean_text(text: str) -> str:
        """Clean up common Whisper transcription artifacts."""
        if not text:
            return ""

        # Remove common filler/artifacts
        artifacts = [
            "(buzzing)", "(clicking)", "(static)", "(silence)",
            "(music)", "(applause)", "(laughter)", "[BLANK_AUDIO]",
            "you", "Thank you.", "Thanks for watching.",
            "Please subscribe.", "Like and subscribe.",
        ]

        cleaned = text
        for artifact in artifacts:
            if cleaned.strip() == artifact:
                return ""

        # Remove excessive whitespace
        cleaned = " ".join(cleaned.split())

        return cleaned
