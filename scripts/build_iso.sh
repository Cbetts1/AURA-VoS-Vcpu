#!/usr/bin/env bash
# --------------------------------------------------------------------------
# Build a bootable AURA ISO image
#
# Prerequisites:
#   - Buildroot output at ../buildroot/output/images/
#   - grub-mkrescue (apt install grub-pc-bin grub2-common xorriso)
#   - squashfs-tools (apt install squashfs-tools)
#
# Usage:
#   ./scripts/build_iso.sh
#
# Output:
#   build/aura.iso
# --------------------------------------------------------------------------
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
BUILD_DIR="$ROOT_DIR/build"
ISO_ROOT="$BUILD_DIR/iso_root"

BUILDROOT_DIR="${BUILDROOT_DIR:-$ROOT_DIR/../buildroot}"
KERNEL="$BUILDROOT_DIR/output/images/bzImage"
ROOTFS="$BUILDROOT_DIR/output/images/rootfs.squashfs"

echo "=== AURA ISO Builder ==="

# Validate prerequisites
for tool in grub-mkrescue mksquashfs xorriso; do
    if ! command -v "$tool" &>/dev/null; then
        echo "[ERROR] $tool not found. Install it first."
        exit 1
    fi
done

if [[ ! -f "$KERNEL" ]]; then
    echo "[ERROR] Kernel not found at $KERNEL"
    echo "        Build Buildroot first (see kernel/buildroot_defconfig)."
    exit 1
fi

if [[ ! -f "$ROOTFS" ]]; then
    echo "[ERROR] Root filesystem not found at $ROOTFS"
    exit 1
fi

# Clean and prepare
rm -rf "$ISO_ROOT"
mkdir -p "$ISO_ROOT/boot/grub"
mkdir -p "$ISO_ROOT/aura"
mkdir -p "$BUILD_DIR"

# Copy kernel and initramfs
cp "$KERNEL" "$ISO_ROOT/boot/vmlinuz"
# If an initramfs exists, copy it too
if [[ -f "$BUILDROOT_DIR/output/images/rootfs.cpio.gz" ]]; then
    cp "$BUILDROOT_DIR/output/images/rootfs.cpio.gz" "$ISO_ROOT/boot/initramfs.img"
fi

# Copy root filesystem
cp "$ROOTFS" "$ISO_ROOT/aura/rootfs.squashfs"

# Copy GRUB config
cp "$ROOT_DIR/boot/grub.cfg" "$ISO_ROOT/boot/grub/grub.cfg"

# Copy AURA application files into the image
cp -r "$ROOT_DIR/aura" "$ISO_ROOT/aura/app"
cp -r "$ROOT_DIR/vos" "$ISO_ROOT/aura/vos"
cp -r "$ROOT_DIR/vcpu" "$ISO_ROOT/aura/vcpu"
cp -r "$ROOT_DIR/interface" "$ISO_ROOT/aura/interface"
cp "$ROOT_DIR/requirements.txt" "$ISO_ROOT/aura/requirements.txt"

# Build ISO
echo "[ISO] Building AURA ISO …"
grub-mkrescue -o "$BUILD_DIR/aura.iso" "$ISO_ROOT" 2>/dev/null

ISO_SIZE=$(du -h "$BUILD_DIR/aura.iso" | cut -f1)
echo "[ISO] Done: $BUILD_DIR/aura.iso ($ISO_SIZE)"
echo ""
echo "To test in QEMU:   ./vcpu/qemu_wrapper.sh --iso $BUILD_DIR/aura.iso"
echo "To flash to USB:   ./scripts/flash_usb.sh $BUILD_DIR/aura.iso /dev/sdX"
