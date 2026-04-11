"""AURA model and runtime configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parent.parent
AURA_DIR = ROOT_DIR / "aura"
MODEL_DIR = AURA_DIR / "model"
PERSONA_PATH = AURA_DIR / "persona.txt"
DATA_DIR = ROOT_DIR / "data"
CONVERSATION_DIR = DATA_DIR / "conversations"


# ---------------------------------------------------------------------------
# Model settings
# ---------------------------------------------------------------------------

@dataclass
class ModelConfig:
    """Configuration for the llama.cpp inference backend."""

    # Path to the GGUF model file.  Override via AURA_MODEL_PATH env var.
    model_path: str = field(
        default_factory=lambda: os.environ.get(
            "AURA_MODEL_PATH",
            str(MODEL_DIR / "model.gguf"),
        )
    )

    # Number of GPU layers to offload (-1 = all, 0 = CPU only).
    n_gpu_layers: int = int(os.environ.get("AURA_GPU_LAYERS", "-1"))

    # Context window size in tokens.
    context_size: int = int(os.environ.get("AURA_CONTEXT_SIZE", "8192"))

    # Maximum tokens to generate per response.
    max_tokens: int = int(os.environ.get("AURA_MAX_TOKENS", "2048"))

    # Sampling temperature.
    temperature: float = float(os.environ.get("AURA_TEMPERATURE", "0.7"))

    # Top-p (nucleus) sampling.
    top_p: float = float(os.environ.get("AURA_TOP_P", "0.9"))

    # Number of threads for CPU inference.
    n_threads: int = int(os.environ.get("AURA_THREADS", "0"))  # 0 = auto


# ---------------------------------------------------------------------------
# Voice settings
# ---------------------------------------------------------------------------

@dataclass
class VoiceConfig:
    """Configuration for TTS / STT."""

    # Piper TTS model path.  Override via AURA_TTS_MODEL env var.
    tts_model: str = os.environ.get("AURA_TTS_MODEL", "")

    # Whisper model size (tiny, base, small, medium, large).
    stt_model_size: str = os.environ.get("AURA_STT_MODEL", "base")

    # Enable TTS output.
    tts_enabled: bool = os.environ.get("AURA_TTS_ENABLED", "true").lower() == "true"

    # Enable STT input.
    stt_enabled: bool = os.environ.get("AURA_STT_ENABLED", "true").lower() == "true"


# ---------------------------------------------------------------------------
# Singleton defaults
# ---------------------------------------------------------------------------

model_config = ModelConfig()
voice_config = VoiceConfig()
