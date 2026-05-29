"""
FRIDAY Voice Activity Detection — Silero VAD wrapper.

Uses Silero VAD (loaded via torch.hub) for high-accuracy, low-latency
speech detection. Processes 30ms audio frames and returns a boolean
indicating whether speech is present.
"""

from __future__ import annotations

import numpy as np
import torch

from friday.utils.logger import get_logger

log = get_logger("audio")

# ── Constants ──────────────────────────────────────────────────────
SAMPLE_RATE = 16000
FRAME_DURATION_MS = 32          # 32ms = 512 samples (Silero VAD v5 minimum: sr/chunk >= 31.25)
FRAME_SIZE = int(SAMPLE_RATE * FRAME_DURATION_MS / 1000)  # 512 samples


class VoiceActivityDetector:
    """
    Wraps Silero VAD for frame-level speech detection.

    The model runs entirely locally — no API calls, no data leaves the machine.
    """

    def __init__(self, threshold: float = 0.3):
        """
        Args:
            threshold: Probability threshold for speech detection (0.0 - 1.0).
                       Lower = more sensitive (catches quiet/far speech).
                       Higher = fewer false positives. Default 0.3 suits most laptop mics.
        """
        self.threshold = threshold
        self._model = None
        self._initialized = False

    def _ensure_loaded(self):
        """Lazy-load the Silero VAD model on first use."""
        if self._initialized:
            return

        log.info("Loading Silero VAD model...")
        try:
            self._model, _utils = torch.hub.load(
                repo_or_dir="snakers4/silero-vad",
                model="silero_vad",
                force_reload=False,
                trust_repo=True,
            )
            self._model.eval()
            self._initialized = True
            log.info("Silero VAD model loaded ✓")
        except Exception as e:
            log.error(f"Failed to load Silero VAD: {e}")
            raise

    def is_speech(self, audio_chunk: np.ndarray) -> bool:
        """
        Check if an audio chunk contains speech.

        Args:
            audio_chunk: Audio data as float32 numpy array, 16kHz mono.
                         Should be ~30ms (480 samples) for optimal accuracy.

        Returns:
            True if speech is detected above the threshold.
        """
        self._ensure_loaded()

        # Convert to torch tensor
        if isinstance(audio_chunk, np.ndarray):
            audio_tensor = torch.from_numpy(audio_chunk).float()
        else:
            audio_tensor = audio_chunk.float()

        # Ensure 1D
        if audio_tensor.dim() > 1:
            audio_tensor = audio_tensor.squeeze()

        # Normalize to [-1, 1] if needed
        max_val = audio_tensor.abs().max()
        if max_val > 1.0:
            audio_tensor = audio_tensor / max_val

        # Run inference
        with torch.no_grad():
            speech_prob = self._model(audio_tensor, SAMPLE_RATE).item()

        return speech_prob >= self.threshold

    def get_speech_probability(self, audio_chunk: np.ndarray) -> float:
        """
        Get the raw speech probability for an audio chunk.

        Args:
            audio_chunk: Audio data as float32 numpy array.

        Returns:
            Probability between 0.0 and 1.0.
        """
        self._ensure_loaded()

        if isinstance(audio_chunk, np.ndarray):
            audio_tensor = torch.from_numpy(audio_chunk).float()
        else:
            audio_tensor = audio_chunk.float()

        if audio_tensor.dim() > 1:
            audio_tensor = audio_tensor.squeeze()

        max_val = audio_tensor.abs().max()
        if max_val > 1.0:
            audio_tensor = audio_tensor / max_val

        with torch.no_grad():
            return self._model(audio_tensor, SAMPLE_RATE).item()

    def reset(self):
        """Reset the VAD model's internal state (between utterances)."""
        if self._model is not None:
            self._model.reset_states()
