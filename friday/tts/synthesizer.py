"""
FRIDAY Synthesizer — Text-to-Speech using Cartesia Sonic 3.

Converts FRIDAY's text responses into ultra-realistic speech audio.
Falls back to pyttsx3 offline TTS if Cartesia is not configured.
"""

from __future__ import annotations

import io

import numpy as np

from friday.config import get_settings
from friday.utils.events import event_bus
from friday.utils.logger import get_logger

log = get_logger("tts")


class Synthesizer:
    """
    Text-to-Speech engine with Cartesia Sonic 3 primary and pyttsx3 fallback.
    """

    def __init__(self):
        self._settings = get_settings()
        self._cartesia_client = None
        self._fallback_engine = None
        self._use_cartesia = self._settings.has_cartesia
        self._initialized = False

    def _ensure_loaded(self):
        """Lazy-load the TTS engine."""
        if self._initialized:
            return

        if self._use_cartesia:
            try:
                from cartesia import Cartesia
                self._cartesia_client = Cartesia(api_key=self._settings.cartesia_api_key)
                log.info("Cartesia Sonic 3 TTS loaded ✓")
                self._initialized = True
                return
            except Exception as e:
                log.warning(f"Cartesia init failed: {e} — falling back to pyttsx3")
                self._use_cartesia = False

        # Fallback to pyttsx3
        try:
            import pyttsx3
            self._fallback_engine = pyttsx3.init()
            self._fallback_engine.setProperty("rate", 175)
            self._fallback_engine.setProperty("volume", 0.9)

            # Try to set a better voice
            voices = self._fallback_engine.getProperty("voices")
            for voice in voices:
                if "zira" in voice.name.lower() or "david" in voice.name.lower():
                    self._fallback_engine.setProperty("voice", voice.id)
                    break

            log.info("pyttsx3 fallback TTS loaded ✓")
        except Exception as e:
            log.error(f"Failed to initialize any TTS engine: {e}")

        self._initialized = True

    def speak(self, text: str) -> bytes | None:
        """
        Convert text to speech audio.

        Args:
            text: The text to synthesize.

        Returns:
            WAV audio bytes if using Cartesia, or None if using pyttsx3
            (which plays directly).
        """
        self._ensure_loaded()

        if not text or not text.strip():
            return None

        log.info(f"Synthesizing: \"{text[:60]}...\"")

        if self._use_cartesia and self._cartesia_client:
            return self._speak_cartesia(text)
        else:
            self._speak_fallback(text)
            return None

    def _speak_cartesia(self, text: str) -> bytes:
        """Synthesize using Cartesia Sonic 3."""
        try:
            audio_data = self._cartesia_client.tts.bytes(
                model_id="sonic-2",  # Use latest available
                transcript=text,
                voice={
                    "mode": "id",
                    "id": self._settings.voice_id,
                },
                language="en",
                output_format={
                    "container": "wav",
                    "sample_rate": 44100,
                    "encoding": "pcm_f32le",
                },
            )

            log.info(f"Cartesia TTS: {len(audio_data)} bytes generated")
            event_bus.emit("tts_complete", {
                "text": text,
                "engine": "cartesia",
                "size_bytes": len(audio_data),
            })

            return audio_data

        except Exception as e:
            log.error(f"Cartesia TTS error: {e}")
            # Fallback
            self._speak_fallback(text)
            return None

    def _speak_fallback(self, text: str):
        """Synthesize using pyttsx3 (plays directly, no bytes returned)."""
        if self._fallback_engine is None:
            log.error("No TTS engine available!")
            return

        try:
            self._fallback_engine.say(text)
            self._fallback_engine.runAndWait()
            log.info("pyttsx3 TTS: playback complete")
            event_bus.emit("tts_complete", {
                "text": text,
                "engine": "pyttsx3",
            })
        except Exception as e:
            log.error(f"pyttsx3 TTS error: {e}")

    def speak_streaming(self, text: str):
        """
        Stream TTS audio for lowest time-to-first-audio.
        Only available with Cartesia.
        """
        if not self._use_cartesia or not self._cartesia_client:
            self._speak_fallback(text)
            return

        self._ensure_loaded()

        try:
            output = self._cartesia_client.tts.sse(
                model_id="sonic-2",
                transcript=text,
                voice={
                    "mode": "id",
                    "id": self._settings.voice_id,
                },
                language="en",
                output_format={
                    "container": "raw",
                    "sample_rate": 44100,
                    "encoding": "pcm_f32le",
                },
            )

            for event in output:
                if hasattr(event, "audio"):
                    yield event.audio

        except Exception as e:
            log.error(f"Streaming TTS error: {e}")
