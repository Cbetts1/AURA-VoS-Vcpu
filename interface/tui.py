#!/usr/bin/env python3
"""AURA TUI — Full-screen terminal chat interface using Rich.

This replaces the traditional shell.  When AURA boots, this is what the user
sees: a full-screen chat window with AURA's responses, voice status, and
system info.

Usage:
    python -m interface.tui
"""

from __future__ import annotations

import sys
from datetime import datetime

try:
    from rich.console import Console
    from rich.layout import Layout
    from rich.live import Live
    from rich.markdown import Markdown
    from rich.panel import Panel
    from rich.text import Text
except ImportError:
    print(
        "[AURA/TUI] The 'rich' library is required.\n"
        "           Install with:  pip install rich\n",
        file=sys.stderr,
    )
    sys.exit(1)

from aura.chat import (
    _build_prompt,
    _get_llm,
    _load_persona,
    generate_response,
    load_history,
    save_turn,
)
from aura.config import model_config

console = Console()


# ---------------------------------------------------------------------------
# UI components
# ---------------------------------------------------------------------------

def _header() -> Panel:
    grid = Text.from_markup(
        "[bold cyan]A U R A[/]  —  Autonomous Universal Reasoning Architecture\n"
        "[dim]VoS · Vcpu · AI-native OS[/]",
        justify="center",
    )
    return Panel(grid, style="cyan", title="AURA v0.1.0", subtitle=datetime.now().strftime("%Y-%m-%d %H:%M"))


def _render_conversation(history: list[dict[str, str]]) -> Panel:
    """Render the conversation history as a Rich panel."""
    parts: list[str] = []
    for turn in history[-30:]:  # show last 30 turns
        role = turn["role"]
        content = turn["content"]
        if role == "user":
            parts.append(f"[bold green]You ▸[/] {content}\n")
        elif role == "assistant":
            parts.append(f"[bold cyan]AURA ▸[/] {content}\n")
    if not parts:
        parts.append("[dim]Start a conversation — type below.[/]")
    text = "\n".join(parts)
    return Panel(Text.from_markup(text), title="Conversation", border_style="blue")


def _status_bar() -> Panel:
    return Panel(
        Text.from_markup(
            "[green]●[/] Model loaded  "
            f"[dim]ctx={model_config.context_size}  "
            f"temp={model_config.temperature}  "
            f"gpu_layers={model_config.n_gpu_layers}[/]"
        ),
        style="dim",
    )


# ---------------------------------------------------------------------------
# Main TUI loop
# ---------------------------------------------------------------------------

def tui_loop() -> None:
    """Run the full-screen TUI chat."""
    console.clear()
    console.print(_header())
    console.print()

    llm = _get_llm()
    history = load_history()

    console.print(_render_conversation(history))
    console.print(_status_bar())

    while True:
        try:
            console.print()
            user_input = console.input("[bold green]  You ▸ [/]").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[bold cyan]  AURA ▸[/] Goodbye.\n")
            break

        if not user_input:
            continue
        if user_input.lower() in ("/quit", "/exit", "/q"):
            console.print("\n[bold cyan]  AURA ▸[/] Goodbye.\n")
            break

        save_turn("user", user_input)
        messages = _build_prompt(history, user_input)

        console.print("\n[bold cyan]  AURA ▸[/] ", end="")
        reply = generate_response(llm, messages)
        console.print(Markdown(reply))

        save_turn("assistant", reply)
        history.append({"role": "user", "content": user_input})
        history.append({"role": "assistant", "content": reply})


def main() -> None:
    tui_loop()


if __name__ == "__main__":
    main()
