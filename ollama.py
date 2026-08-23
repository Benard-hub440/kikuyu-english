"""Small client for the locally running Ollama service."""

import os

import requests
from dotenv import load_dotenv


load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b")


def generate(prompt, *, system=None):
    """Return a non-streaming response from the configured local Qwen model."""
    payload = {"model": OLLAMA_MODEL, "prompt": prompt, "stream": False}
    if system:
        payload["system"] = system

    response = requests.post(f"{OLLAMA_HOST}/api/generate", json=payload, timeout=90)
    response.raise_for_status()
    return response.json()["response"].strip()
