"""Ollama model configuration — no API keys required."""
from __future__ import annotations
import os

# Primary model: best reasoning, used for Orchestrator and Technical Analyst
MODEL_PRIMARY = os.environ.get("MODEL_PRIMARY", "gemma4:31b-cloud")

# Fast model: lighter tasks — Researcher, News Analyst, Dashboard Agent
MODEL_FAST = os.environ.get("MODEL_FAST", "llama3.2:latest")

# Ollama base URL (change if running Ollama on another host)
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")

# Per-agent model assignments (override individually via env)
AGENT_MODELS: dict[str, str] = {
    "orchestrator": os.environ.get("MODEL_ORCHESTRATOR", MODEL_PRIMARY),
    "analyst":      os.environ.get("MODEL_ANALYST",      MODEL_PRIMARY),
    "researcher":   os.environ.get("MODEL_RESEARCHER",   MODEL_FAST),
    "summarizer":   os.environ.get("MODEL_SUMMARIZER",   MODEL_FAST),
    "dashboard":    os.environ.get("MODEL_DASHBOARD",    MODEL_FAST),
}
