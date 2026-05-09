#!/usr/bin/env bash
# Setup: install Ollama models and Python deps
set -e

echo "=== OpenClaw Market Intelligence — Local Setup ==="

# Check Ollama
if ! command -v ollama &>/dev/null; then
  echo "ERROR: Ollama not found. Install from https://ollama.com"
  exit 1
fi

# Pull models
PRIMARY="${MODEL_PRIMARY:-gemma4:31b-cloud}"
FAST="${MODEL_FAST:-llama3.2:latest}"

echo ""
echo "Pulling models (this may take a while on first run)..."
for MODEL in "$FAST" "$PRIMARY"; do
  if ollama list | grep -q "$(echo "$MODEL" | cut -d: -f1)"; then
    echo "  ✓ $MODEL already pulled"
  else
    echo "  ↓ Pulling $MODEL ..."
    ollama pull "$MODEL"
  fi
done

# Python deps
echo ""
echo "Installing Python dependencies..."
pip install -r requirements.txt

# Create output dirs
mkdir -p dashboard/data output/reports

echo ""
echo "=== Setup complete ==="
echo ""
echo "Run:  python demo.py NVDA AAPL --serve"
echo "Then: open http://localhost:8080"
