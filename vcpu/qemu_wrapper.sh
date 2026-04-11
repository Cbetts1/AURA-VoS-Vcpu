#!/usr/bin/env bash
# --------------------------------------------------------------------------
# Vcpu — QEMU launch wrapper
#
# Launches AURA inside a QEMU/KVM virtual machine for portable deployment.
# The ISO must be built first via scripts/build_iso.sh.
#
# Usage:
#   ./vcpu/qemu_wrapper.sh                   # defaults
#   ./vcpu/qemu_wrapper.sh --ram 16G --cpus 8
# --------------------------------------------------------------------------
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

# Defaults
ISO="${ROOT_DIR}/build/aura.iso"
RAM="8G"
CPUS="4"
DISPLAY_OPT="-display gtk"
KVM_FLAG=""

# Parse arguments
while [[ $# -gt 0 ]]; do
    case "$1" in
        --iso)    ISO="$2";       shift 2 ;;
        --ram)    RAM="$2";       shift 2 ;;
        --cpus)   CPUS="$2";     shift 2 ;;
        --nographic) DISPLAY_OPT="-nographic"; shift ;;
        *)        echo "Unknown option: $1"; exit 1 ;;
    esac
done

# Check prerequisites
if ! command -v qemu-system-x86_64 &>/dev/null; then
    echo "[Vcpu] QEMU not found. Install with: apt install qemu-system-x86"
    exit 1
fi

if [[ ! -f "$ISO" ]]; then
    echo "[Vcpu] ISO not found at $ISO"
    echo "       Build it first:  make iso"
    exit 1
fi

# Enable KVM if available
if [[ -r /dev/kvm ]]; then
    KVM_FLAG="-enable-kvm"
    echo "[Vcpu] KVM acceleration enabled"
else
    echo "[Vcpu] KVM not available — running in emulation mode (slower)"
fi

echo "[Vcpu] Launching AURA VM …"
echo "       ISO  : $ISO"
echo "       RAM  : $RAM"
echo "       CPUs : $CPUS"

exec qemu-system-x86_64 \
    ${KVM_FLAG} \
    -m "$RAM" \
    -smp "$CPUS" \
    -cdrom "$ISO" \
    -boot d \
    -cpu host \
    -net nic -net user \
    -soundhw hda \
    ${DISPLAY_OPT}
