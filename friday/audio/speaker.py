"""
FRIDAY Audio Speaker — audio playback for TTS output.

Handles playing back synthesized speech audio through the system speakers.
Supports queue-based playback so responses don't overlap.
"""

from __future__ import annotations

import io
import queue
import threading
import time

import numpy as np
import sounddevice as sd

from friday.utils.logger import get_logger

log = get_logger("audio")


class AudioSpeaker:
    """
    Audio playback engine for FRIDAY's voice output.

    Plays audio through the default output device. Supports:
    - Direct playback of numpy arrays
    - WAV byte playback (from Cartesia)
    - Queue-based sequential playback
    - Non-blocking operation
    """

    def __init__(self, sample_rate: int = 44100):
        """
        Args:
            sample_rate: Output sample rate (must match TTS output).
        """
        self.sample_rate = sample_rate
        self._playback_queue: queue.Queue = queue.Queue()
        self._is_playing = False
        self._stop_event = threading.Event()
        self._playback_thread: threading.Thread | None = None

    @property
    def is_playing(self) -> bool:
        return self._is_playing

    def play(self, audio_data: np.ndarray | bytes, sample_rate: int | None = None, blocking: bool = False):
        """
        Play audio data.

        Args:
            audio_data: Audio as numpy array (float32) or raw WAV bytes.
            sample_rate: Override sample rate for this playback.
            blocking: If True, wait for playback to complete.
        """
        sr = sample_rate or self.sample_rate

        # Convert bytes to numpy if needed
        if isinstance(audio_data, bytes):
            audio_data = self._bytes_to_numpy(audio_data)

        if blocking:
            self._play_sync(audio_data, sr)
        else:
            self._playback_queue.put((audio_data, sr))
            self._ensure_playback_thread()

    def _bytes_to_numpy(self, wav_bytes: bytes) -> np.ndarray:
        """Convert WAV bytes to numpy array."""
        import wave

        with io.BytesIO(wav_bytes) as buf:
            try:
                with wave.open(buf, "rb") as wf:
                    frames = wf.readframes(wf.getnframes())
                    dtype = np.int16 if wf.getsampwidth() == 2 else np.float32
                    audio = np.frombuffer(frames, dtype=dtype)
                    if dtype == np.int16:
                        audio = audio.astype(np.float32) / 32768.0
                    self.sample_rate = wf.getframerate()
                    return audio
            except wave.Error:
                # Raw PCM float32
                return np.frombuffer(wav_bytes, dtype=np.float32)

    def _play_sync(self, audio: np.ndarray, sample_rate: int):
        """Synchronous playback."""
        self._is_playing = True
        try:
            sd.play(audio, samplerate=sample_rate)
            sd.wait()
            log.debug(f"Played {len(audio)/sample_rate:.1f}s of audio")
        except Exception as e:
            log.error(f"Playback error: {e}")
        finally:
            self._is_playing = False

    def _ensure_playback_thread(self):
        """Start the background playback thread if not running."""
        if self._playback_thread is None or not self._playback_thread.is_alive():
            self._stop_event.clear()
            self._playback_thread = threading.Thread(
                target=self._playback_loop, daemon=True, name="friday-speaker"
            )
            self._playback_thread.start()

    def _playback_loop(self):
        """Background thread that processes the playback queue."""
        while not self._stop_event.is_set():
            try:
                audio, sr = self._playback_queue.get(timeout=0.5)
                self._play_sync(audio, sr)
                self._playback_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                log.error(f"Playback loop error: {e}")

    def stop(self):
        """Stop all playback and clear the queue."""
        self._stop_event.set()
        sd.stop()
        self._is_playing = False

        # Drain the queue
        while not self._playback_queue.empty():
            try:
                self._playback_queue.get_nowait()
            except queue.Empty:
                break

        if self._playback_thread is not None:
            self._playback_thread.join(timeout=2.0)
            self._playback_thread = None

        log.debug("Speaker stopped")

    def wait(self):
        """Wait for all queued audio to finish playing."""
        self._playback_queue.join()
