"""One door to the model: every question goes through `chat_json`, which notes it. OLLAMA_API_KEY is needed; OLLAMA_HOST is https://ollama.com unless it is set.

The book's idea: LiteLLM (chapter 4), one entrance for all models. The real tool speaks to a hundred services in one language, chooses between
them, retries, and counts tokens and money. This knows one service, Ollama, and keeps what the idea is for: nobody else talks to the model,
so what was asked, what came back, how long it took and the tokens are noted in one place. The key goes with the request, never into a note.
"""
from __future__ import annotations

import hashlib
import json
import os
import urllib.request

from . import trace
from .record import Call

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
    with trace.span("Ask the model") as step:
        step.call = Call.model_construct(model=model, prompt=prompt, prompt_letters=len(prompt), prompt_sha256=hashlib.sha256(prompt.encode("utf-8", "replace")).hexdigest())
        return _ask(step.call, timeout)


def _send(prompt: str, model: str, timeout: int) -> dict:
    """One request, and the service's whole reply."""
    host = os.environ.get("OLLAMA_HOST", "").strip() or HOST
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False, "format": "json"}
    request = urllib.request.Request(f"{host.rstrip('/')}/api/chat", data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {_key()}"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode())


def _tokens(before: int | None, count: object) -> int | None:
    return (before or 0) + count if type(count) is int else before


def _ask(call: Call, timeout: int) -> dict | list:
    last = None
    for _ in range(2):
        reply = _send(call.prompt, call.model, timeout)
        content = reply["message"]["content"]
        call.requests += 1
        call.answer = content if isinstance(content, str) else None
        call.input_tokens, call.output_tokens = _tokens(call.input_tokens, reply.get("prompt_eval_count")), _tokens(call.output_tokens, reply.get("eval_count"))
        try:
            answer = json.loads(content)
        except (json.JSONDecodeError, TypeError) as error:   # TypeError: no text at all
            last = error
            continue
        if isinstance(answer, (dict, list)):
            call.answer = answer
            return answer
        raise LlmError("the model did not return a JSON object or list")
    raise LlmError(f"the model did not return JSON: {last}")
