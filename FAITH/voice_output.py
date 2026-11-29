"""
voice_output.py — Text-to-Speech Output for F.A.I.T.H.

Uses native Windows SAPI (Speech API) via win32com or system speech.
Runs asynchronously so the user interface never freezes during speech.
"""

from __future__ import annotations

import platform
import threading
from typing import Callable, Optional

_speaker = None
_speaker_lock = threading.Lock()
_is_available = False

try:
    if platform.system() == "Windows":
        import win32com.client
        # SAPI.SpVoice is built into every Windows installation
        _speaker = win32com.client.Dispatch("SAPI.SpVoice")
        _is_available = True
    else:
        # Cross-platform fallback if available
        import pyttsx3
        _speaker = pyttsx3.init()
        _is_available = True
except Exception as e:
    print(f"[voice_output] Voice synthesis initialization warning: {e}")
    _speaker = None
    _is_available = False


def is_voice_available() -> bool:
    """Return True if TTS engine is ready."""
    return _is_available and (_speaker is not None)


def speak(text: str, on_done: Optional[Callable[[], None]] = None) -> None:
    """
    Speak the provided text asynchronously without blocking the UI thread.
    Calls on_done() when finished, if provided.
    """
    if not text or not is_voice_available():
        if on_done:
            on_done()
        return

    def _worker():
        with _speaker_lock:
            try:
                if platform.system() == "Windows":
                    # SVSFlagsAsync = 1, SVSFPurgeBeforeSpeak = 2
                    # Synchronous speak in worker thread so on_done fires exactly when complete
                    # Flag 0 = Synchronous within worker thread
                    _speaker.Speak(text, 0)
                else:
                    _speaker.say(text)
                    _speaker.runAndWait()
            except Exception as exc:
                print(f"[voice_output] Speech playback error: {exc}")
            finally:
                if on_done:
                    on_done()

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()


def stop() -> None:
    """Stop any currently playing speech immediately."""
    if not is_voice_available():
        return
    with _speaker_lock:
        try:
            if platform.system() == "Windows":
                # Flag 2 = SVSFPurgeBeforeSpeak (clears queued audio)
                _speaker.Speak("", 2)
            else:
                _speaker.stop()
        except Exception:
            pass
