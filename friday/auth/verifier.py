"""
FRIDAY Voice Verifier — SpeechBrain ECAPA-TDNN speaker verification.

Compares incoming audio against stored voiceprint embeddings to verify
the speaker's identity. Only authorized speakers can interact with FRIDAY.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
import torchaudio

from friday.config import VOICEPRINT_DIR, get_settings
from friday.utils.events import event_bus
from friday.utils.logger import get_logger

log = get_logger("auth")


@dataclass
class VerificationResult:
    """Result of a speaker verification attempt."""
    is_verified: bool
    confidence: float        # Cosine similarity score
    speaker_id: str | None   # Matched speaker ID (if verified)
    threshold: float         # Threshold used for this verification


class VoiceVerifier:
    """
    Biometric voice verification using SpeechBrain ECAPA-TDNN.

    Computes speaker embeddings from audio and compares them against
    stored voiceprints using cosine similarity.
    """

    def __init__(self):
        self._classifier = None
        self._voiceprints: dict[str, torch.Tensor] = {}
        self._initialized = False
        self._settings = get_settings()

    def _ensure_loaded(self):
        """Lazy-load the SpeechBrain model and voiceprints."""
        if self._initialized:
            return

        log.info("Loading SpeechBrain ECAPA-TDNN model...")
        try:
            from speechbrain.inference.speaker import EncoderClassifier

            self._classifier = EncoderClassifier.from_hparams(
                source="speechbrain/spkrec-ecapa-voxceleb",
                savedir=str(VOICEPRINT_DIR / ".model_cache"),
                run_opts={"device": self._settings.device},
            )
            log.info("ECAPA-TDNN model loaded ✓")
        except Exception as e:
            log.error(f"Failed to load SpeechBrain model: {e}")
            raise

        # Load stored voiceprints
        self._load_voiceprints()
        self._initialized = True

    def _load_voiceprints(self):
        """Load all stored voiceprint embeddings from disk."""
        self._voiceprints.clear()

        for vp_file in VOICEPRINT_DIR.glob("*.pt"):
            speaker_id = vp_file.stem
            try:
                embedding = torch.load(vp_file, map_location="cpu", weights_only=True)
                self._voiceprints[speaker_id] = embedding
                log.info(f"Loaded voiceprint: {speaker_id}")
            except Exception as e:
                log.error(f"Failed to load voiceprint {vp_file}: {e}")

        if not self._voiceprints:
            log.warning("No voiceprints enrolled! Run 'friday enroll' first.")

    def _compute_embedding(self, audio: np.ndarray) -> torch.Tensor:
        """
        Compute speaker embedding from audio.

        Args:
            audio: Float32 numpy array, 16kHz mono.

        Returns:
            Speaker embedding tensor.
        """
        self._ensure_loaded()

        # Convert to torch tensor
        audio_tensor = torch.from_numpy(audio).float().unsqueeze(0)

        # Compute embedding
        with torch.no_grad():
            embedding = self._classifier.encode_batch(audio_tensor)

        return embedding.squeeze()

    def verify(self, audio: np.ndarray) -> VerificationResult:
        """
        Verify if the audio belongs to an enrolled speaker.

        Args:
            audio: Float32 numpy array, 16kHz mono.

        Returns:
            VerificationResult with verification status and confidence.
        """
        self._ensure_loaded()
        threshold = self._settings.auth_threshold

        if not self._voiceprints:
            log.warning("No voiceprints enrolled — cannot verify")
            return VerificationResult(
                is_verified=False,
                confidence=0.0,
                speaker_id=None,
                threshold=threshold,
            )

        # Compute embedding for input audio
        input_embedding = self._compute_embedding(audio)

        # Compare against all enrolled voiceprints
        best_score = -1.0
        best_speaker = None

        for speaker_id, stored_embedding in self._voiceprints.items():
            # Cosine similarity
            similarity = torch.nn.functional.cosine_similarity(
                input_embedding.unsqueeze(0),
                stored_embedding.unsqueeze(0),
            ).item()

            if similarity > best_score:
                best_score = similarity
                best_speaker = speaker_id

        is_verified = best_score >= threshold

        result = VerificationResult(
            is_verified=is_verified,
            confidence=best_score,
            speaker_id=best_speaker if is_verified else None,
            threshold=threshold,
        )

        # Emit events
        if is_verified:
            log.info(f"✅ Voice verified: [bold]{best_speaker}[/bold] (confidence: {best_score:.3f})")
            event_bus.emit("auth_success", {
                "speaker_id": best_speaker,
                "confidence": best_score,
            })
        else:
            log.warning(f"❌ Voice rejected (best match: {best_score:.3f}, threshold: {threshold})")
            event_bus.emit("auth_failure", {"confidence": best_score})

        return result

    @property
    def enrolled_speakers(self) -> list[str]:
        """List all enrolled speaker IDs."""
        self._ensure_loaded()
        return list(self._voiceprints.keys())

    @property
    def has_voiceprints(self) -> bool:
        """Check if any voiceprints are enrolled."""
        return len(list(VOICEPRINT_DIR.glob("*.pt"))) > 0
