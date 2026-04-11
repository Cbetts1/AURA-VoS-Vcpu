#!/usr/bin/env python3
"""Vcpu — Hardware Abstraction Layer.

Detects and reports on the host hardware so AURA can adapt its behaviour:
  - GPU vendor and VRAM (to decide how many layers to offload)
  - CPU core count and architecture
  - Total / available RAM
  - Storage capacity

Usage:
    from vcpu.hal import detect_hardware
    hw = detect_hardware()
    print(hw)
"""

from __future__ import annotations

import os
import platform
import re
import shutil
import subprocess
from dataclasses import dataclass, field


@dataclass
class GpuInfo:
    """Information about a single GPU."""

    vendor: str = "unknown"       # nvidia, amd, intel, none
    name: str = "unknown"
    vram_mb: int = 0


@dataclass
class HardwareReport:
    """Aggregated hardware snapshot."""

    cpu_arch: str = ""
    cpu_cores: int = 0
    cpu_model: str = ""
    ram_total_mb: int = 0
    ram_available_mb: int = 0
    gpus: list[GpuInfo] = field(default_factory=list)
    storage_total_gb: float = 0.0
    storage_free_gb: float = 0.0

    @property
    def has_gpu(self) -> bool:
        return len(self.gpus) > 0 and self.gpus[0].vendor != "none"

    @property
    def best_gpu(self) -> GpuInfo | None:
        if not self.has_gpu:
            return None
        return max(self.gpus, key=lambda g: g.vram_mb)

    def recommended_gpu_layers(self) -> int:
        """Suggest how many transformer layers to offload to GPU.

        Returns -1 (all) if we have plenty of VRAM, 0 if no GPU.
        """
        gpu = self.best_gpu
        if gpu is None:
            return 0
        if gpu.vram_mb >= 24_000:
            return -1   # offload everything
        if gpu.vram_mb >= 8_000:
            return 35   # partial offload for 70B Q4
        if gpu.vram_mb >= 4_000:
            return 20
        return 0        # too little VRAM to bother

    def summary(self) -> str:
        lines = [
            f"CPU   : {self.cpu_model} ({self.cpu_cores} cores, {self.cpu_arch})",
            f"RAM   : {self.ram_available_mb} MB free / {self.ram_total_mb} MB total",
            f"Disk  : {self.storage_free_gb:.1f} GB free / {self.storage_total_gb:.1f} GB total",
        ]
        if self.has_gpu:
            for i, gpu in enumerate(self.gpus):
                lines.append(f"GPU {i}: {gpu.name} ({gpu.vendor}, {gpu.vram_mb} MB VRAM)")
        else:
            lines.append("GPU   : none detected (CPU-only inference)")
        lines.append(f"Recommended GPU layers: {self.recommended_gpu_layers()}")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Detection helpers
# ---------------------------------------------------------------------------

def _detect_cpu() -> tuple[str, int, str]:
    """Return (arch, core_count, model_name)."""
    arch = platform.machine()
    cores = os.cpu_count() or 1
    model = "unknown"
    try:
        with open("/proc/cpuinfo") as fh:
            for line in fh:
                if line.startswith("model name"):
                    model = line.split(":", 1)[1].strip()
                    break
    except OSError:
        pass
    return arch, cores, model


def _detect_ram() -> tuple[int, int]:
    """Return (total_mb, available_mb)."""
    try:
        with open("/proc/meminfo") as fh:
            info = fh.read()
        total = int(re.search(r"MemTotal:\s+(\d+)", info).group(1)) // 1024  # type: ignore[union-attr]
        avail_match = re.search(r"MemAvailable:\s+(\d+)", info)
        avail = int(avail_match.group(1)) // 1024 if avail_match else total
        return total, avail
    except (OSError, AttributeError):
        return 0, 0


def _detect_gpus() -> list[GpuInfo]:
    """Detect GPUs via nvidia-smi or lspci."""
    gpus: list[GpuInfo] = []

    # Try nvidia-smi first
    nvidia_smi = shutil.which("nvidia-smi")
    if nvidia_smi:
        try:
            result = subprocess.run(
                [nvidia_smi, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            for line in result.stdout.strip().splitlines():
                parts = line.split(",")
                if len(parts) >= 2:
                    gpus.append(GpuInfo(
                        vendor="nvidia",
                        name=parts[0].strip(),
                        vram_mb=int(parts[1].strip()),
                    ))
        except (subprocess.SubprocessError, ValueError):
            pass

    if gpus:
        return gpus

    # Fallback: lspci
    lspci = shutil.which("lspci")
    if lspci:
        try:
            result = subprocess.run([lspci], capture_output=True, text=True, timeout=5)
            for line in result.stdout.splitlines():
                lower = line.lower()
                if "vga" in lower or "3d" in lower or "display" in lower:
                    if "nvidia" in lower:
                        gpus.append(GpuInfo(vendor="nvidia", name=line.split(":")[-1].strip()))
                    elif "amd" in lower or "radeon" in lower:
                        gpus.append(GpuInfo(vendor="amd", name=line.split(":")[-1].strip()))
                    elif "intel" in lower:
                        gpus.append(GpuInfo(vendor="intel", name=line.split(":")[-1].strip()))
        except subprocess.SubprocessError:
            pass

    return gpus


def _detect_storage() -> tuple[float, float]:
    """Return (total_gb, free_gb) of the root filesystem."""
    try:
        stat = os.statvfs("/")
        total = (stat.f_blocks * stat.f_frsize) / (1024 ** 3)
        free = (stat.f_bavail * stat.f_frsize) / (1024 ** 3)
        return total, free
    except OSError:
        return 0.0, 0.0


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def detect_hardware() -> HardwareReport:
    """Probe the host machine and return a :class:`HardwareReport`."""
    arch, cores, cpu_model = _detect_cpu()
    ram_total, ram_avail = _detect_ram()
    gpus = _detect_gpus()
    stor_total, stor_free = _detect_storage()

    return HardwareReport(
        cpu_arch=arch,
        cpu_cores=cores,
        cpu_model=cpu_model,
        ram_total_mb=ram_total,
        ram_available_mb=ram_avail,
        gpus=gpus,
        storage_total_gb=stor_total,
        storage_free_gb=stor_free,
    )


if __name__ == "__main__":
    hw = detect_hardware()
    print(hw.summary())
