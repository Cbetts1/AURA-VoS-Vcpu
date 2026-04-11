#!/usr/bin/env python3
"""AURA chat loop — the primary interface between the user and the AI core.

Usage:
    python -m aura.chat            # interactive terminal chat
    python -m aura.chat --once "Hello AURA"   # single-shot query
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from aura.config import (
    CONVERSATION_DIR,
    PERSONA_PATH,
    model_config,
)


# ---------------------------------------------------------------------------
# Conversation persistence
# ---------------------------------------------------------------------------

def _ensure_dirs() -> None:
    CONVERSATION_DIR.mkdir(parents=True, exist_ok=True)


def _conversation_path() -> Path:
    _ensure_dirs()
    return CONVERSATION_DIR / "current.jsonl"


def load_history() -> list[dict[str, str]]:
    """Load conversation history from disk."""
    path = _conversation_path()
    if not path.exists():
        return []
    history: list[dict[str, str]] = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if line:
            history.append(json.loads(line))
    return history


def save_turn(role: str, content: str) -> None:
    """Append a single turn to the conversation log."""
    path = _conversation_path()
    _ensure_dirs()
    entry = {
        "role": role,
        "content": content,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    with open(path, "a") as fh:
        fh.write(json.dumps(entry) + "\n")


# ---------------------------------------------------------------------------
# Model interaction (llama-cpp-python)
# ---------------------------------------------------------------------------

def _load_persona() -> str:
    """Read the system prompt from persona.txt."""
    if PERSONA_PATH.exists():
        return PERSONA_PATH.read_text().strip()
    return "You are AURA, an AI operating system."


def _build_prompt(history: list[dict[str, str]], user_input: str) -> list[dict[str, str]]:
    """Build the message list for the model."""
    messages: list[dict[str, str]] = [
        {"role": "system", "content": _load_persona()},
    ]
    # Include recent history (keep within context budget)
    for turn in history[-(model_config.context_size // 100):]:
        messages.append({"role": turn["role"], "content": turn["content"]})
    messages.append({"role": "user", "content": user_input})
    return messages


def _get_llm():
    """Lazy-load the llama-cpp-python model."""
    try:
        from llama_cpp import Llama  # type: ignore[import-untyped]
    except ImportError:
        print(
            "[AURA] llama-cpp-python is not installed.\n"
            "       Install it with:  pip install llama-cpp-python\n"
            "       Then place a GGUF model file at:\n"
            f"         {model_config.model_path}\n",
            file=sys.stderr,
        )
        sys.exit(1)

    model_path = model_config.model_path
    if not Path(model_path).exists():
        print(
            f"[AURA] Model file not found: {model_path}\n"
            "       Download a GGUF model and place it there, or set AURA_MODEL_PATH.\n",
            file=sys.stderr,
        )
        sys.exit(1)

    print("[AURA] Loading model …", file=sys.stderr)
    start = time.monotonic()
    llm = Llama(
        model_path=model_path,
        n_gpu_layers=model_config.n_gpu_layers,
        n_ctx=model_config.context_size,
        n_threads=model_config.n_threads or None,
        verbose=False,
    )
    elapsed = time.monotonic() - start
    print(f"[AURA] Model loaded in {elapsed:.1f}s", file=sys.stderr)
    return llm


def generate_response(llm, messages: list[dict[str, str]]) -> str:
    """Run inference and return the assistant's reply."""
    response = llm.create_chat_completion(
        messages=messages,
        max_tokens=model_config.max_tokens,
        temperature=model_config.temperature,
        top_p=model_config.top_p,
    )
    choice = response["choices"][0]  # type: ignore[index]
    return choice["message"]["content"].strip()


# ---------------------------------------------------------------------------
# Interactive loop
# ---------------------------------------------------------------------------

GREETING = (
    "\n  ╔══════════════════════════════════════╗\n"
    "  ║          A U R A   v0.1.0           ║\n"
    "  ║   Autonomous Universal Reasoning    ║\n"
    "  ║         Architecture — VoS          ║\n"
    "  ╚══════════════════════════════════════╝\n"
    "\n  Type your message, or /quit to exit.\n"
)


def chat_loop() -> None:
    """Main interactive chat loop."""
    print(GREETING)

    llm = _get_llm()
    history = load_history()

    while True:
        try:
            user_input = input("\n  You ▸ ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\n  [AURA] Goodbye.\n")
            break

        if not user_input:
            continue
        if user_input.lower() in ("/quit", "/exit", "/q"):
            print("\n  [AURA] Goodbye.\n")
            break
        if user_input.lower() == "/clear":
            history.clear()
            path = _conversation_path()
            if path.exists():
                path.unlink()
            print("  [AURA] Conversation cleared.")
            continue

        save_turn("user", user_input)
        messages = _build_prompt(history, user_input)

        print("\n  AURA ▸ ", end="", flush=True)
        reply = generate_response(llm, messages)
        print(reply)

        save_turn("assistant", reply)
        history.append({"role": "user", "content": user_input})
        history.append({"role": "assistant", "content": reply})


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="AURA chat interface")
    parser.add_argument(
        "--once",
        type=str,
        default=None,
        help="Send a single message and print the response (non-interactive).",
    )
    args = parser.parse_args()

    if args.once:
        llm = _get_llm()
        history = load_history()
        messages = _build_prompt(history, args.once)
        reply = generate_response(llm, messages)
        print(reply)
        save_turn("user", args.once)
        save_turn("assistant", reply)
    else:
        chat_loop()


if __name__ == "__main__":
    main()
