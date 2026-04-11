# ==========================================================================
# AURA — Top-level Makefile
#
# Targets:
#   make setup      — Install dev dependencies and build llama.cpp
#   make chat       — Run AURA in terminal chat mode
#   make tui        — Run AURA with the Rich TUI
#   make web        — Run AURA web UI on port 8080
#   make hardware   — Print hardware detection report
#   make iso        — Build bootable ISO (requires Buildroot output)
#   make docker     — Build Docker image
#   make run-docker — Run AURA in Docker (mount your model)
#   make clean      — Remove build artifacts
# ==========================================================================

.PHONY: setup chat tui web hardware iso docker run-docker clean help

PYTHON ?= python3
VENV   ?= .venv
PIP    := $(VENV)/bin/pip
PY     := $(VENV)/bin/python

# --------------------------------------------------------------------------
# Default target
# --------------------------------------------------------------------------
help:
	@echo ""
	@echo "  AURA — Autonomous Universal Reasoning Architecture"
	@echo ""
	@echo "  make setup       Install dependencies & build llama.cpp"
	@echo "  make chat        Run AURA terminal chat"
	@echo "  make tui         Run AURA Rich TUI"
	@echo "  make web         Run AURA web UI (port 8080)"
	@echo "  make hardware    Print hardware report"
	@echo "  make iso         Build bootable ISO"
	@echo "  make docker      Build Docker image"
	@echo "  make run-docker  Run in Docker (set MODEL_PATH)"
	@echo "  make clean       Remove build artifacts"
	@echo ""

# --------------------------------------------------------------------------
# Development
# --------------------------------------------------------------------------
setup:
	./scripts/setup.sh

$(VENV)/bin/activate:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

chat: $(VENV)/bin/activate
	$(PY) -m aura.chat

tui: $(VENV)/bin/activate
	$(PY) -m interface.tui

web: $(VENV)/bin/activate
	$(PY) -m interface.web

hardware:
	$(PYTHON) -m vcpu.hal

# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------
iso:
	./scripts/build_iso.sh

docker:
	docker build -t aura .

MODEL_PATH ?= aura/model/model.gguf
run-docker:
	docker run -it --rm \
		-v $(abspath $(MODEL_PATH)):/app/aura/model/model.gguf \
		-p 8080:8080 \
		aura

# --------------------------------------------------------------------------
# Clean
# --------------------------------------------------------------------------
clean:
	rm -rf build/ __pycache__ aura/__pycache__ vos/__pycache__ vcpu/__pycache__ interface/__pycache__
	rm -rf data/conversations/
	rm -rf .venv
