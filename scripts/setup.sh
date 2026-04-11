#!/usr/bin/env bash
# --------------------------------------------------------------------------
# AURA development environment setup
#
# Sets up everything needed to develop and test AURA on a standard Linux
# machine (Ubuntu/Debian).  For other distros, adapt the package manager
# commands.
#
# Usage:
#   ./scripts/setup.sh
# --------------------------------------------------------------------------
set -euo pipefail

echo "=== AURA Development Setup ==="

# --------------------------------------------------------------------------
# 1. System packages
# --------------------------------------------------------------------------
echo "[1/5] Installing system dependencies …"
sudo apt-get update -qq
sudo apt-get install -y -qq \
    build-essential cmake git wget curl \
    python3 python3-pip python3-venv \
    alsa-utils pulseaudio \
    qemu-system-x86 qemu-utils \
    grub-pc-bin grub2-common xorriso mtools \
    squashfs-tools \
    2>/dev/null

# --------------------------------------------------------------------------
# 2. Python virtual environment
# --------------------------------------------------------------------------
echo "[2/5] Creating Python virtual environment …"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
VENV_DIR="$ROOT_DIR/.venv"

python3 -m venv "$VENV_DIR"
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

echo "[3/5] Installing Python dependencies …"
pip install --upgrade pip -q
pip install -r "$ROOT_DIR/requirements.txt" -q

# --------------------------------------------------------------------------
# 3. llama.cpp
# --------------------------------------------------------------------------
echo "[4/5] Building llama.cpp …"
LLAMA_DIR="$ROOT_DIR/aura/llama-cpp"
if [[ ! -d "$LLAMA_DIR" ]]; then
    git clone --depth 1 https://github.com/ggerganov/llama.cpp "$LLAMA_DIR"
fi
cd "$LLAMA_DIR"
cmake -B build -DLLAMA_CURL=ON 2>/dev/null
cmake --build build --config Release -j"$(nproc)" 2>/dev/null
cd "$ROOT_DIR"

# --------------------------------------------------------------------------
# 4. Model download hint
# --------------------------------------------------------------------------
echo ""
echo "[5/5] Setup complete!"
echo ""
echo "  Next steps:"
echo "  1. Download a GGUF model and place it at:"
echo "       aura/model/model.gguf"
echo ""
echo "     Quick start (7B for testing):"
echo "       wget -O aura/model/model.gguf \\"
echo "         https://huggingface.co/TheBloke/Llama-2-7B-Chat-GGUF/resolve/main/llama-2-7b-chat.Q4_K_M.gguf"
echo ""
echo "     Production (70B):"
echo "       wget -O aura/model/model.gguf \\"
echo "         https://huggingface.co/TheBloke/Llama-2-70B-Chat-GGUF/resolve/main/llama-2-70b-chat.Q4_K_M.gguf"
echo ""
echo "  2. Activate the venv:  source .venv/bin/activate"
echo "  3. Run AURA:           python -m aura.chat"
echo ""
