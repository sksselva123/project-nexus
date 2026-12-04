"""LLM layer: Ollama when available, deterministic DEMO MODE fallback."""
import json
import os
import urllib.request
import urllib.error

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2")


def _ollama_available() -> bool:
    try:
        req = urllib.request.Request(f"{OLLAMA_URL.rstrip('/')}/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=3) as resp:
            return resp.status == 200
    except Exception:
        return False


def get_status():
    available = _ollama_available()
    return {
        "mode": "ollama" if available else "demo",
        "model": OLLAMA_MODEL,
        "ollama_url": OLLAMA_URL,
        "available": available,
    }


def generate(prompt: str) -> dict:
    """Try Ollama /api/generate (5s timeout); fall back to deterministic demo text."""
    try:
        payload = json.dumps({"model": OLLAMA_MODEL, "prompt": prompt, "stream": False}).encode("utf-8")
        req = urllib.request.Request(
            f"{OLLAMA_URL.rstrip('/')}/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            text = data.get("response", "").strip()
            if text:
                return {"mode": "ollama", "text": text}
    except Exception:
        pass
    # Deterministic demo fallback — prompt-based summary, no LLM needed.
    snippet = " ".join(prompt.split())[:300]
    demo_text = (
        "[DEMO MODE — no local LLM available] "
        "This is a deterministic demo response generated without an LLM. "
        f"Summary of the request: {snippet}"
    )
    return {"mode": "demo", "text": demo_text}
