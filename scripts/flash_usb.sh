#!/usr/bin/env bash
# --------------------------------------------------------------------------
# Flash an AURA ISO to a USB drive
#
# Usage:
#   ./scripts/flash_usb.sh build/aura.iso /dev/sdX
#
# WARNING: This will ERASE the target device.
# --------------------------------------------------------------------------
set -euo pipefail

ISO="${1:-}"
DEVICE="${2:-}"

if [[ -z "$ISO" || -z "$DEVICE" ]]; then
    echo "Usage: $0 <iso-file> <device>"
    echo "Example: $0 build/aura.iso /dev/sdb"
    exit 1
fi

if [[ ! -f "$ISO" ]]; then
    echo "[ERROR] ISO not found: $ISO"
    exit 1
fi

if [[ ! -b "$DEVICE" ]]; then
    echo "[ERROR] Not a block device: $DEVICE"
    exit 1
fi

# Safety check — don't flash to the system disk
ROOT_DISK=$(lsblk -no PKNAME "$(findmnt -n -o SOURCE /)" 2>/dev/null || echo "")
if [[ "/dev/$ROOT_DISK" == "$DEVICE" ]]; then
    echo "[ERROR] Refusing to flash to the root disk ($DEVICE)."
    exit 1
fi

echo "========================================"
echo " AURA USB Flasher"
echo "========================================"
echo " ISO    : $ISO"
echo " Target : $DEVICE"
echo ""
echo " WARNING: ALL DATA on $DEVICE will be erased!"
echo ""
read -rp " Continue? [y/N] " confirm
if [[ "${confirm,,}" != "y" ]]; then
    echo "Aborted."
    exit 0
fi

echo "[Flash] Writing ISO to $DEVICE …"
sudo dd if="$ISO" of="$DEVICE" bs=4M status=progress conv=fsync
sync

echo "[Flash] Done. You can now boot from $DEVICE."
