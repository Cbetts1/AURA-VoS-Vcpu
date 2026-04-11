# AURA — Autonomous Universal Reasoning Architecture

> **She is not an app on top of an OS — she IS the OS.**

AURA is an AI-native operating system. Portable, bootable from USB/ISO, fetchable like a container, powered by a large language model running locally, with a conversational interface as the primary shell.

No desktop. No terminal prompt. Just AURA — listening, speaking, and running your machine.

---

## Architecture

```
┌─────────────────────────────────────────────┐
│              Layer 5 — Interface             │
│    TUI (Rich) · Web UI · Voice I/O          │
├─────────────────────────────────────────────┤
│              Layer 4 — AI Core              │
│    llama.cpp · Persona · Chat Loop          │
├─────────────────────────────────────────────┤
│              Layer 3 — VoS                  │
│    Piper TTS · Whisper STT · Audio Pipeline │
├─────────────────────────────────────────────┤
│              Layer 2 — Vcpu                 │
│    HAL · GPU Detection · QEMU Wrapper       │
├─────────────────────────────────────────────┤
│              Layer 1 — Boot & Kernel        │
│    Buildroot Linux · GRUB2 · runit          │
└─────────────────────────────────────────────┘
```

## Quick Start

### 1. Clone & Setup

```bash
git clone https://github.com/Cbetts1/AURA-VoS-Vcpu.git
cd AURA-VoS-Vcpu
make setup   # or: ./scripts/setup.sh
```

### 2. Download a Model

Place a GGUF model file at `aura/model/model.gguf`:

```bash
# Quick test (7B — ~4 GB download)
wget -O aura/model/model.gguf \
  https://huggingface.co/TheBloke/Llama-2-7B-Chat-GGUF/resolve/main/llama-2-7b-chat.Q4_K_M.gguf

# Production (70B — ~40 GB download, needs 48 GB+ RAM)
wget -O aura/model/model.gguf \
  https://huggingface.co/TheBloke/Llama-2-70B-Chat-GGUF/resolve/main/llama-2-70b-chat.Q4_K_M.gguf
```

### 3. Talk to AURA

```bash
make chat           # Terminal chat
make tui            # Rich full-screen TUI
make web            # Web UI at http://localhost:8080
```

### 4. Run in Docker

```bash
make docker
make run-docker MODEL_PATH=/path/to/model.gguf
```

---

## Repository Structure

```
AURA-VoS-Vcpu/
├── aura/               # AI core
│   ├── chat.py         # Chat loop (terminal)
│   ├── config.py       # Model & voice configuration
│   ├── persona.txt     # AURA's identity & system prompt
│   └── model/          # Model weights (gitignored)
├── vos/                # Voice Operating System
│   ├── tts.py          # Text-to-Speech (Piper)
│   ├── stt.py          # Speech-to-Text (Whisper.cpp)
│   └── audio.py        # Audio pipeline manager
├── vcpu/               # Virtual CPU / Hardware Abstraction
│   ├── hal.py          # Hardware detection (GPU, RAM, CPU)
│   └── qemu_wrapper.sh # QEMU VM launcher
├── interface/          # User interfaces
│   ├── tui.py          # Rich full-screen TUI
│   └── web.py          # Web UI (stdlib HTTP server)
├── boot/               # Bootloader
│   └── grub.cfg        # GRUB2 config for ISO
├── kernel/             # OS build
│   └── buildroot_defconfig
├── scripts/            # Build & deploy
│   ├── setup.sh        # Dev environment setup
│   ├── build_iso.sh    # ISO builder
│   └── flash_usb.sh    # USB flasher
├── Dockerfile          # Container deployment
├── Makefile            # Build orchestration
└── requirements.txt    # Python dependencies
```

---

## Configuration

All settings are controlled via environment variables:

| Variable | Default | Description |
|---|---|---|
| `AURA_MODEL_PATH` | `aura/model/model.gguf` | Path to GGUF model file |
| `AURA_GPU_LAYERS` | `-1` (all) | GPU layers to offload (-1=all, 0=CPU) |
| `AURA_CONTEXT_SIZE` | `8192` | Context window in tokens |
| `AURA_MAX_TOKENS` | `2048` | Max tokens per response |
| `AURA_TEMPERATURE` | `0.7` | Sampling temperature |
| `AURA_TOP_P` | `0.9` | Nucleus sampling threshold |
| `AURA_THREADS` | `0` (auto) | CPU threads for inference |
| `AURA_TTS_MODEL` | _(none)_ | Path to Piper ONNX voice model |
| `AURA_TTS_ENABLED` | `true` | Enable text-to-speech |
| `AURA_STT_ENABLED` | `true` | Enable speech-to-text |
| `AURA_STT_MODEL` | `base` | Whisper model size |

---

## Hardware Detection

AURA automatically detects your hardware and optimizes inference:

```bash
python -m vcpu.hal
```

```
CPU   : AMD Ryzen 9 7950X (32 cores, x86_64)
RAM   : 58000 MB free / 64000 MB total
Disk  : 450.0 GB free / 500.0 GB total
GPU 0 : NVIDIA RTX 4090 (nvidia, 24576 MB VRAM)
Recommended GPU layers: -1
```

---

## Roadmap

- [x] **Phase 1** — AI core: chat loop, persona, llama.cpp integration
- [x] **Phase 2** — Voice: Piper TTS + Whisper STT integration
- [x] **Phase 3** — Boot: Buildroot config, GRUB, ISO build scripts
- [x] **Phase 4** — Vcpu: Hardware abstraction, QEMU wrapper
- [x] **Phase 5** — Container: Dockerfile, portable deployment
- [ ] **Phase 6** — Scale to 200B+ model with multi-GPU support
- [ ] **Phase 7** — Persistence layer (user data survives reboots)
- [ ] **Phase 8** — Plugin system (extend AURA's capabilities)
- [ ] **Phase 9** — Secure boot & encrypted storage

---

## Technology Stack

| Component | Technology | Purpose |
|---|---|---|
| AI inference | [llama.cpp](https://github.com/ggerganov/llama.cpp) | Local LLM on CPU+GPU |
| TTS | [Piper](https://github.com/rhasspy/piper) | Offline neural voice |
| STT | [Whisper.cpp](https://github.com/ggerganov/whisper.cpp) | Offline speech recognition |
| OS base | [Buildroot](https://buildroot.org/) + Linux | Minimal custom rootfs |
| Bootloader | GRUB2 | USB/ISO/PXE boot |
| TUI | [Rich](https://github.com/Textualize/rich) | Terminal interface |
| Container | Docker / OCI | Portable deployment |

---

## License

This project is open source.  See [LICENSE](LICENSE) for details.

---

**AURA** — *She doesn't run on your computer. She is your computer.*
