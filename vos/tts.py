#!/usr/bin/env python3
"""VoS TTS — Text-to-Speech via Piper.

Piper is a fast, local neural TTS engine that runs fully offline.
https://github.com/rhasspy/piper

Usage:
    from vos.tts import speak
    speak("Hello, I am AURA.")
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from aura.config import voice_config


def _find_piper() -> str | None:
    """Locate the piper binary on PATH."""
    return shutil.which("piper")


def _find_aplay() -> str | None:
    """Locate aplay (ALSA) or paplay (PulseAudio) for playback."""
    for player in ("paplay", "aplay"):
        path = shutil.which(player)
        if path:
            return path
    return None


def speak(text: str, *, model: str | None = None, output_file: str | None = None) -> bool:
    """Synthesise *text* to speech and play it through the speakers.

    Args:
        text: The text to speak.
        model: Path to a Piper ONNX voice model.  Defaults to config value.
        output_file: If set, write the WAV here instead of playing it.

    Returns:
        True if speech was produced successfully, False otherwise.
    """
    if not voice_config.tts_enabled:
        return False

    piper_bin = _find_piper()
    if piper_bin is None:
        print("[VoS/TTS] Piper not found on PATH. Install piper for TTS.", file=sys.stderr)
        return False

    model = model or voice_config.tts_model
    if not model:
        print("[VoS/TTS] No TTS model configured. Set AURA_TTS_MODEL.", file=sys.stderr)
        return False

    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as wav:
            wav_path = wav.name

        cmd = [piper_bin, "--model", model, "--output_file", wav_path]
        subprocess.run(
            cmd,
            input=text.encode(),
            check=True,
            capture_output=True,
        )

        if output_file:
            Path(wav_path).rename(output_file)
            return True

        # Play the audio
        player = _find_aplay()
        if player is None:
            print("[VoS/TTS] No audio player found (install alsa-utils or pulseaudio).", file=sys.stderr)
            return False

        subprocess.run([player, wav_path], check=True, capture_output=True)
        return True

    except subprocess.CalledProcessError as exc:
        print(f"[VoS/TTS] Error: {exc}", file=sys.stderr)
        return False
    except FileNotFoundError as exc:
        print(f"[VoS/TTS] Binary not found: {exc}", file=sys.stderr)
        return False
    finally:
        # Clean up temp file
        try:
            Path(wav_path).unlink(missing_ok=True)
        except (NameError, OSError):
            pass
