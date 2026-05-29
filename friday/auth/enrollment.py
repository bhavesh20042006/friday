"""
FRIDAY Voice Enrollment — Interactive CLI for recording and storing voiceprints.

Guides the user through recording multiple voice samples, computes
ECAPA-TDNN embeddings, averages them for robustness, and saves the
voiceprint to disk.
"""

from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import sounddevice as sd
import torch

from friday.audio.vad import SAMPLE_RATE
from friday.config import VOICEPRINT_DIR
from friday.utils.logger import get_logger, console

log = get_logger("auth")

# ── Enrollment phrases for natural variation ───────────────────────
ENROLLMENT_PHRASES = [
    "Hello FRIDAY, this is my voice",
    "I am the authorized user of this system",
    "The quick brown fox jumps over the lazy dog",
    "Please verify my identity and grant me access",
    "FRIDAY, execute my commands and follow my instructions",
]


class VoiceEnroller:
    """
    Interactive voice enrollment system.

    Records multiple voice samples, extracts speaker embeddings,
    and saves an averaged voiceprint for robust verification.
    """

    def __init__(self, num_samples: int = 5, sample_duration: float = 4.0):
        """
        Args:
            num_samples: Number of voice samples to record.
            sample_duration: Duration of each recording in seconds.
        """
        self.num_samples = min(num_samples, len(ENROLLMENT_PHRASES))
        self.sample_duration = sample_duration
        self._classifier = None

    def _load_model(self):
        """Load the SpeechBrain model for embedding extraction."""
        if self._classifier is not None:
            return

        log.info("Loading SpeechBrain model for enrollment...")
        from speechbrain.inference.speaker import EncoderClassifier

        self._classifier = EncoderClassifier.from_hparams(
            source="speechbrain/spkrec-ecapa-voxceleb",
            savedir=str(VOICEPRINT_DIR / ".model_cache"),
        )
        log.info("Model loaded ✓")

    def _record_sample(self, sample_num: int) -> np.ndarray:
        """Record a single voice sample from the microphone."""
        phrase = ENROLLMENT_PHRASES[sample_num - 1]

        console.print()
        console.print(f"  [bold cyan]Sample {sample_num}/{self.num_samples}[/]")
        console.print(f"  [dim]Please say:[/] [bold yellow]\"{phrase}\"[/]")
        console.print()

        # Countdown
        for i in range(3, 0, -1):
            console.print(f"  Recording in [bold red]{i}[/]...", end="\r")
            time.sleep(1)

        console.print(f"  [bold green]🔴 RECORDING...[/]              ")

        # Record
        audio = sd.rec(
            int(self.sample_duration * SAMPLE_RATE),
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="float32",
        )
        sd.wait()

        console.print(f"  [bold green]✓ Sample recorded ({self.sample_duration}s)[/]")

        return audio.squeeze()

    def enroll(self, speaker_id: str = "primary") -> Path:
        """
        Run the full enrollment process.

        Args:
            speaker_id: Identifier for this speaker (default: "primary").

        Returns:
            Path to the saved voiceprint file.
        """
        self._load_model()

        console.print()
        console.print("[bold bright_cyan]╔══════════════════════════════════════════╗[/]")
        console.print("[bold bright_cyan]║     FRIDAY — Voice Enrollment Setup      ║[/]")
        console.print("[bold bright_cyan]╚══════════════════════════════════════════╝[/]")
        console.print()
        console.print(f"  Speaker ID: [bold]{speaker_id}[/]")
        console.print(f"  Samples to record: [bold]{self.num_samples}[/]")
        console.print(f"  Duration per sample: [bold]{self.sample_duration}s[/]")
        console.print()
        console.print("  [dim]Speak clearly into your microphone. Try to match")
        console.print("  your normal speaking voice for best results.[/]")
        console.print()

        input("  Press ENTER when ready to begin... ")

        embeddings = []
        for i in range(1, self.num_samples + 1):
            audio = self._record_sample(i)

            # Compute embedding
            audio_tensor = torch.from_numpy(audio).float().unsqueeze(0)
            with torch.no_grad():
                embedding = self._classifier.encode_batch(audio_tensor)
            embeddings.append(embedding.squeeze())

            console.print(f"  [dim]Embedding computed (dim={embedding.shape[-1]})[/]")

            if i < self.num_samples:
                time.sleep(1)  # Brief pause between samples

        # Average all embeddings for robust voiceprint
        avg_embedding = torch.stack(embeddings).mean(dim=0)

        # Normalize
        avg_embedding = avg_embedding / avg_embedding.norm()

        # Save voiceprint
        vp_path = VOICEPRINT_DIR / f"{speaker_id}.pt"
        torch.save(avg_embedding, vp_path)

        console.print()
        console.print(f"  [bold green]✅ Voiceprint saved: {vp_path}[/]")
        console.print(f"  [dim]Embedding dimension: {avg_embedding.shape[-1]}[/]")
        console.print(f"  [dim]Averaged from {self.num_samples} samples[/]")
        console.print()

        log.info(f"Enrolled speaker '{speaker_id}' with {self.num_samples} samples")

        return vp_path

    def re_enroll(self, speaker_id: str = "primary") -> Path:
        """Re-enroll a speaker by overwriting their existing voiceprint."""
        vp_path = VOICEPRINT_DIR / f"{speaker_id}.pt"
        if vp_path.exists():
            console.print(f"  [yellow]⚠ Existing voiceprint for '{speaker_id}' will be overwritten[/]")
            confirm = input("  Continue? [y/N] ").strip().lower()
            if confirm != "y":
                console.print("  [dim]Enrollment cancelled[/]")
                return vp_path

        return self.enroll(speaker_id)

    @staticmethod
    def list_enrolled() -> list[str]:
        """List all enrolled speaker IDs."""
        speakers = [f.stem for f in VOICEPRINT_DIR.glob("*.pt")]
        return speakers
