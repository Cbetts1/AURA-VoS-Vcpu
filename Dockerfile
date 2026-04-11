# ==========================================================================
# AURA — Dockerfile
#
# Build and run AURA as a container for portable deployment.
#
# Usage:
#   docker build -t aura .
#   docker run -it --rm \
#     -v /path/to/model.gguf:/app/aura/model/model.gguf \
#     -p 8080:8080 \
#     aura
#
# For GPU acceleration (NVIDIA):
#   docker run -it --rm --gpus all \
#     -v /path/to/model.gguf:/app/aura/model/model.gguf \
#     aura
# ==========================================================================

FROM python:3.12-slim AS base

LABEL maintainer="Cbetts1"
LABEL description="AURA — Autonomous Universal Reasoning Architecture"

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    cmake \
    git \
    wget \
    alsa-utils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY aura/ aura/
COPY vos/ vos/
COPY vcpu/ vcpu/
COPY interface/ interface/

# Create model directory (user mounts the actual model file)
RUN mkdir -p aura/model data/conversations

# Expose web UI port
EXPOSE 8080

# Environment defaults
ENV AURA_GPU_LAYERS=0
ENV AURA_CONTEXT_SIZE=4096
ENV AURA_TTS_ENABLED=false
ENV AURA_STT_ENABLED=false

# Default: run the chat interface
# Override with: docker run ... aura python -m interface.web
CMD ["python", "-m", "aura.chat"]
