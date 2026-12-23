"""A small Ollama chat client. OLLAMA_API_KEY is needed; OLLAMA_HOST is https://ollama.com unless it is set."""
from __future__ import annotations

import json
import os
import urllib.request

HOST = "https://ollama.com"


class LlmError(RuntimeError):
    pass


def _key() -> str:
    return os.environ.get("OLLAMA_API_KEY", "").strip()


def available() -> bool:
    return bool(_key())


def chat_json(prompt: str, model: str, timeout: int = 300) -> dict | list:
    """Send one prompt and return the model's JSON answer (one retry on unreadable JSON)."""
    if not available():
        raise LlmError("OLLAMA_API_KEY is not set")
    host = os.environ.get("OLLAMA_HOST", "").strip() or HOST
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False, "format": "json"}
    request = urllib.request.Request(f"{host.rstrip('/')}/api/chat", data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {_key()}"})
    last = None
    for _ in range(2):
        with urllib.request.urlopen(request, timeout=timeout) as response:
            content = json.loads(response.read().decode())["message"]["content"]
        try:
            answer = json.loads(content)
        except (json.JSONDecodeError, TypeError) as error:   # TypeError: no text at all
            last = error
            continue
        if isinstance(answer, (dict, list)):
            return answer
        raise LlmError("the model did not return a JSON object or list")
    raise LlmError(f"the model did not return JSON: {last}")
