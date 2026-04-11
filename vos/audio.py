#!/usr/bin/env python3
"""VoS audio pipeline — coordinates TTS output and STT input.

Provides a high-level API that the chat loop and TUI can use without
worrying about low-level audio details.
"""

from __future__ import annotations

import sys

from aura.config import voice_config
from vos.stt import listen
from vos.tts import speak


class AudioPipeline:
    """Manages the bidirectional voice pipeline for AURA."""

    def __init__(self) -> None:
        self.tts_available = voice_config.tts_enabled
        self.stt_available = voice_config.stt_enabled

    # ------------------------------------------------------------------
    # TTS
    # ------------------------------------------------------------------

    def say(self, text: str) -> None:
        """Speak *text* aloud.  Silent no-op if TTS is disabled or unavailable."""
        if not self.tts_available:
            return
        ok = speak(text)
        if not ok:
            # Disable TTS for the rest of the session to avoid repeated errors.
            print("[VoS] TTS failed — disabling voice output for this session.", file=sys.stderr)
            self.tts_available = False

    # ------------------------------------------------------------------
    # STT
    # ------------------------------------------------------------------

    def hear(self, duration: int = 5) -> str:
        """Listen on the microphone and return transcribed text.

        Returns empty string if STT is disabled or unavailable.
        """
        if not self.stt_available:
            return ""
        text = listen(duration=duration)
        if text == "" and self.stt_available:
            # Don't disable — user might just be silent.
            pass
        return text

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------

    def status(self) -> dict[str, bool]:
        """Return current voice pipeline status."""
        return {
            "tts_enabled": self.tts_available,
            "stt_enabled": self.stt_available,
        }
