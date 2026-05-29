"""
FRIDAY Audio Listener — Continuous microphone capture with VAD.

Uses sounddevice for low-latency mic access and Silero VAD to detect
speech boundaries. Yields complete utterances as numpy arrays.

State Machine:
    IDLE → LISTENING → RECORDING → PROCESSING
      ↑                                  │
      └──────────────────────────────────┘
"""

from __future__ import annotations

import queue
import threading
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Generator

import numpy as np
import sounddevice as sd

from friday.audio.vad import FRAME_SIZE, SAMPLE_RATE, VoiceActivityDetector
from friday.utils.events import event_bus
from friday.utils.logger import get_logger

log = get_logger("audio")


def auto_select_mic(test_duration: float = 0.5) -> int | None:
    """
    Return the best microphone device index.
    Checks FRIDAY_MIC_DEVICE config first, then scans if not set.
    """
    import numpy as np

    # Check config first (set by setup or .env)
    try:
        from friday.config import get_settings
        cfg = get_settings()
        if cfg.mic_device >= 0:
            dev = sd.query_devices(cfg.mic_device)
            log.info(f"Using configured mic: [{cfg.mic_device}] {dev['name']}")
            return cfg.mic_device
    except Exception:
        pass

    # Scan all input devices and pick the one with best signal
    best_idx, best_peak = None, -1.0
    devices = sd.query_devices()
    for i, d in enumerate(devices):
        if d['max_input_channels'] < 1:
            continue
        try:
            SR = 16000
            audio = sd.rec(
                int(SR * test_duration), samplerate=SR,
                channels=1, dtype='float32', device=i
            )
            sd.wait()
            peak = float(np.abs(audio[:, 0]).max())
            if peak > best_peak:
                best_peak = peak
                best_idx  = i
        except Exception:
            continue
    if best_idx is not None and best_peak > 0.005:
        log.info(f"Auto-selected mic: [{best_idx}] {devices[best_idx]['name']} (peak={best_peak:.4f})")
        return best_idx
    log.warning("No mic with good signal found — using system default")
    return None


class ListenerState(Enum):
    """Audio listener state machine states."""
    IDLE = auto()
    LISTENING = auto()
    RECORDING = auto()
    PROCESSING = auto()


@dataclass
class Utterance:
    """A complete speech utterance captured from the microphone."""
    audio: np.ndarray          # Float32, 16kHz mono
    duration: float            # Duration in seconds
    timestamp: float           # When recording started (time.time())
    peak_amplitude: float      # Max amplitude in the utterance


class AudioListener:
    """
    Continuous microphone capture with voice activity detection.

    Listens to the microphone, detects when someone starts speaking,
    records until they stop, and yields the complete utterance.
    """

    def __init__(
        self,
        silence_timeout_ms: int = 700,
        min_utterance_ms: int = 300,
        max_utterance_s: float = 30.0,
        vad_threshold: float = 0.3,
        device: int | None = None,
    ):
        """
        Args:
            silence_timeout_ms: How long silence must last to end an utterance.
            min_utterance_ms: Minimum utterance length to avoid false triggers.
            max_utterance_s: Maximum utterance length (safety cutoff).
            vad_threshold: VAD speech probability threshold (0.3 = good for laptop/headset mics).
            device: sounddevice device index. None = auto-detect best mic.
        """
        self.silence_timeout_ms = silence_timeout_ms
        self.min_utterance_ms = min_utterance_ms
        self.max_utterance_s = max_utterance_s
        self._device = device  # None = will auto-detect on first listen()

        self._vad = VoiceActivityDetector(threshold=vad_threshold)
        self._audio_queue: queue.Queue[np.ndarray] = queue.Queue()
        self._state = ListenerState.IDLE
        self._running = False
        self._stream: sd.InputStream | None = None

    @property
    def state(self) -> ListenerState:
        return self._state

    def _audio_callback(self, indata: np.ndarray, frames: int, time_info, status):
        """Called by sounddevice for each audio block."""
        if status:
            log.warning(f"Audio status: {status}")
        # Copy the audio data into the queue
        self._audio_queue.put(indata[:, 0].copy())  # Mono channel

    def listen(self) -> Generator[Utterance, None, None]:
        """
        Generator that yields complete utterances from the microphone.

        Usage:
            listener = AudioListener()
            for utterance in listener.listen():
                print(f"Got {utterance.duration:.1f}s of audio")
        """
        self._running = True
        self._state = ListenerState.LISTENING

        # Auto-detect best mic if not explicitly set
        if self._device is None:
            log.info("Auto-detecting best microphone...")
            self._device = auto_select_mic()

        dev_name = sd.query_devices(self._device)['name'] if self._device is not None else "System Default"
        log.info(f"Microphone active: [{self._device}] {dev_name} at {SAMPLE_RATE}Hz")
        log.info(f"   Silence timeout: {self.silence_timeout_ms}ms | Max duration: {self.max_utterance_s}s")

        try:
            self._stream = sd.InputStream(
                samplerate=SAMPLE_RATE,
                channels=1,
                dtype="float32",
                blocksize=FRAME_SIZE,
                callback=self._audio_callback,
                device=self._device,
            )
            self._stream.start()

            # Buffers
            utterance_buffer: list[np.ndarray] = []
            speech_started_at: float | None = None
            last_speech_at: float = 0.0
            frames_since_speech: int = 0
            silence_frames_needed = int(
                (self.silence_timeout_ms / 1000.0) * SAMPLE_RATE / FRAME_SIZE
            )

            while self._running:
                try:
                    audio_chunk = self._audio_queue.get(timeout=0.1)
                except queue.Empty:
                    continue

                is_speech = self._vad.is_speech(audio_chunk)

                if self._state == ListenerState.LISTENING:
                    if is_speech:
                        # Speech started!
                        self._state = ListenerState.RECORDING
                        speech_started_at = time.time()
                        last_speech_at = time.time()
                        frames_since_speech = 0
                        utterance_buffer = [audio_chunk]
                        log.debug("Speech detected — recording...")

                elif self._state == ListenerState.RECORDING:
                    utterance_buffer.append(audio_chunk)

                    if is_speech:
                        last_speech_at = time.time()
                        frames_since_speech = 0
                    else:
                        frames_since_speech += 1

                    # Check if silence timeout reached
                    if frames_since_speech >= silence_frames_needed:
                        # End of utterance
                        self._state = ListenerState.PROCESSING

                        audio_data = np.concatenate(utterance_buffer)
                        duration = len(audio_data) / SAMPLE_RATE

                        # Check minimum length
                        if duration >= (self.min_utterance_ms / 1000.0):
                            utterance = Utterance(
                                audio=audio_data,
                                duration=duration,
                                timestamp=speech_started_at,
                                peak_amplitude=float(np.abs(audio_data).max()),
                            )
                            log.info(f"Utterance captured: {duration:.1f}s, peak={utterance.peak_amplitude:.3f}")
                            yield utterance
                        else:
                            log.debug(f"Utterance too short ({duration:.1f}s), discarding")

                        # Reset
                        utterance_buffer.clear()
                        self._vad.reset()
                        self._state = ListenerState.LISTENING

                    # Safety cutoff for very long utterances
                    elif (time.time() - speech_started_at) > self.max_utterance_s:
                        log.warning(f"Utterance exceeded {self.max_utterance_s}s, force-cutting")
                        self._state = ListenerState.PROCESSING

                        audio_data = np.concatenate(utterance_buffer)
                        utterance = Utterance(
                            audio=audio_data,
                            duration=len(audio_data) / SAMPLE_RATE,
                            timestamp=speech_started_at,
                            peak_amplitude=float(np.abs(audio_data).max()),
                        )
                        yield utterance

                        utterance_buffer.clear()
                        self._vad.reset()
                        self._state = ListenerState.LISTENING

        except KeyboardInterrupt:
            log.info("Listener interrupted by user")
        except Exception as e:
            log.error(f"Listener error: {e}")
            raise
        finally:
            self.stop()

    def stop(self):
        """Stop listening and clean up resources."""
        self._running = False
        self._state = ListenerState.IDLE

        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None

        log.info("🎙️  Microphone stopped")

    def pause(self):
        """Temporarily pause listening (e.g., while TTS is playing)."""
        if self._stream and self._stream.active:
            self._stream.stop()
            log.debug("Listener paused")

    def resume(self):
        """Resume listening after pause."""
        if self._stream and not self._stream.active:
            self._stream.start()
            log.debug("Listener resumed")
