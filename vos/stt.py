#!/usr/bin/env python3
"""VoS STT — Speech-to-Text via Whisper.cpp.

Whisper.cpp is a C/C++ port of OpenAI Whisper that runs fully offline.
https://github.com/ggerganov/whisper.cpp

Usage:
    from vos.stt import listen
    text = listen()  # records from mic, returns transcription
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from aura.config import voice_config

# Default recording duration in seconds
DEFAULT_DURATION = 5


def _find_whisper() -> str | None:
    """Locate the whisper.cpp main binary on PATH."""
    for name in ("whisper-cpp", "whisper", "main"):
        path = shutil.which(name)
        if path:
            return path
    return None


def _find_recorder() -> str | None:
    """Locate arecord or parecord for microphone capture."""
    for rec in ("parecord", "arecord"):
        path = shutil.which(rec)
        if path:
            return path
    return None


def _record_audio(duration: int, output_path: str) -> bool:
    """Record audio from the default microphone.

    Returns True on success.
    """
    recorder = _find_recorder()
    if recorder is None:
        print("[VoS/STT] No audio recorder found (install alsa-utils or pulseaudio).", file=sys.stderr)
        return False

    try:
        if "arecord" in recorder:
            cmd = [
                recorder,
                "-f", "S16_LE",    # 16-bit signed little-endian
                "-r", "16000",     # 16 kHz sample rate (Whisper expects this)
                "-c", "1",         # mono
                "-d", str(duration),
                output_path,
            ]
        else:
            # parecord (PulseAudio)
            cmd = [
                recorder,
                "--rate=16000",
                "--channels=1",
                "--format=s16le",
                f"--duration={duration}",
                output_path,
            ]

        subprocess.run(cmd, check=True, capture_output=True)
        return True
    except subprocess.CalledProcessError as exc:
        print(f"[VoS/STT] Recording error: {exc}", file=sys.stderr)
        return False


def listen(duration: int = DEFAULT_DURATION, *, audio_file: str | None = None) -> str:
    """Record from the microphone (or use *audio_file*) and return transcribed text.

    Args:
        duration: How many seconds to record when using the live mic.
        audio_file: If provided, transcribe this file instead of recording.

    Returns:
        The transcribed text, or an empty string on failure.
    """
    if not voice_config.stt_enabled:
        return ""

    whisper_bin = _find_whisper()
    if whisper_bin is None:
        print("[VoS/STT] whisper.cpp not found on PATH. Install whisper.cpp for STT.", file=sys.stderr)
        return ""

    wav_path = audio_file
    temp_wav = None

    try:
        if wav_path is None:
            temp_wav = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            wav_path = temp_wav.name
            temp_wav.close()

            print(f"  [VoS/STT] Listening for {duration}s …", file=sys.stderr)
            if not _record_audio(duration, wav_path):
                return ""

        model_size = voice_config.stt_model_size
        cmd = [
            whisper_bin,
            "-m", f"models/ggml-{model_size}.bin",
            "-f", wav_path,
            "--no-timestamps",
            "--print-special", "false",
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"[VoS/STT] Whisper error: {result.stderr}", file=sys.stderr)
            return ""

        return result.stdout.strip()

    except FileNotFoundError as exc:
        print(f"[VoS/STT] Binary not found: {exc}", file=sys.stderr)
        return ""
    finally:
        if temp_wav is not None:
            try:
                Path(temp_wav.name).unlink(missing_ok=True)
            except OSError:
                pass
