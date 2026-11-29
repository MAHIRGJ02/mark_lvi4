"""
voice_input.py — Speech Recognition Input for F.A.I.T.H.

Uses sounddevice (already bundled) to capture microphone audio into 16-bit PCM,
then converts to speech_recognition.AudioData and queries speech recognition.
Safely runs in a background thread so the user interface never hangs.
"""

from __future__ import annotations

import threading
from typing import Callable, Optional
import numpy as np

_HAS_DEPS = False
try:
    import sounddevice as sd
    import speech_recognition as sr
    _HAS_DEPS = True
except Exception as e:
    print(f"[voice_input] Voice input dependencies not fully available: {e}")
    _HAS_DEPS = False


def is_mic_available() -> bool:
    """Check if microphone recording is supported on this machine."""
    if not _HAS_DEPS:
        return False
    try:
        devices = sd.query_devices()
        input_devs = [d for d in devices if d.get("max_input_channels", 0) > 0]
        return len(input_devs) > 0
    except Exception:
        return False


def listen_once(
    duration: float = 4.0,
    sample_rate: int = 16000,
    on_result: Optional[Callable[[str], None]] = None,
    on_error: Optional[Callable[[str], None]] = None,
    on_status: Optional[Callable[[str], None]] = None,
) -> None:
    """
    Record audio for `duration` seconds and transcribe speech in a background thread.
    - on_status: Called with status updates ('Listening...', 'Transcribing...')
    - on_result: Called with transcribed string on success
    - on_error: Called with error message on failure
    """
    if not is_mic_available():
        if on_error:
            on_error("Microphone is not available or input device was not found.")
        return

    def _worker():
        try:
            if on_status:
                on_status("Listening to microphone...")

            # Capture mono 16-bit audio
            rec = sd.rec(
                int(duration * sample_rate),
                samplerate=sample_rate,
                channels=1,
                dtype="int16",
            )
            sd.wait()

            if on_status:
                on_status("Processing audio...")

            audio_bytes = rec.tobytes()
            recognizer = sr.Recognizer()
            audio_data = sr.AudioData(audio_bytes, sample_rate, 2)

            text = recognizer.recognize_google(audio_data)
            clean_text = text.strip()

            if clean_text:
                if on_result:
                    on_result(clean_text)
            else:
                if on_error:
                    on_error("No speech detected.")

        except sr.UnknownValueError:
            if on_error:
                on_error("Could not understand audio. Please speak clearly.")
        except sr.RequestError as req_err:
            if on_error:
                on_error(f"Speech recognition service unavailable ({req_err}).")
        except Exception as exc:
            if on_error:
                on_error(f"Audio capture error: {exc}")

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()
