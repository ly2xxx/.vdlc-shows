"""The model client, with a stand-in for the network."""
import io
import json

import pytest

from vdlc_shows import llm


@pytest.fixture
def service(monkeypatch):
    """Answers with these contents, one for each request, and keeps the requests."""
    seen = []

    def start(*contents):
        answers = iter(contents)

        def urlopen(request, timeout):
            seen.append((request, timeout))
            answer = next(answers)
            if isinstance(answer, Exception):
                raise answer
            return io.BytesIO(json.dumps({"message": {"content": answer}}).encode())
        monkeypatch.setattr(llm.urllib.request, "urlopen", urlopen)
        monkeypatch.setenv("OLLAMA_API_KEY", "key-word")
        return seen
    return start


def test_chat_json_dict_one_request(service):
    seen = service('{"title": "Kettle"}')
    assert llm.chat_json("Write.", "a-model", timeout=7) == {"title": "Kettle"}
    (request, timeout), = seen
    assert (request.full_url, request.method, timeout) == ("https://ollama.com/api/chat", "POST", 7) and request.headers["Authorization"] == "Bearer key-word"
    assert json.loads(request.data) == {"model": "a-model", "messages": [{"role": "user", "content": "Write."}], "stream": False, "format": "json"}


def test_chat_json_honours_ollama_host(service, monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "https://gateway.example/")
    seen = service("[]")
    assert llm.chat_json("x", "m") == [] and seen[0][0].full_url == "https://gateway.example/api/chat"


def test_chat_json_list_one_request(service):
    seen = service("[]")
    assert llm.chat_json("x", "m") == [] and len(seen) == 1


@pytest.mark.parametrize("first", ["not json", None])
def test_chat_json_retries_once_on_non_json(service, first):
    seen = service(first, '{"ok": true}')
    assert llm.chat_json("x", "m") == {"ok": True} and len(seen) == 2


def test_chat_json_raises_after_two_non_json(service):
    seen = service("bad", "bad")
    with pytest.raises(llm.LlmError, match="did not return JSON"):
        llm.chat_json("x", "m")
    assert len(seen) == 2


def test_chat_json_refuses_a_bare_word(service):
    seen = service('"a word"')
    with pytest.raises(llm.LlmError, match="object or list"):
        llm.chat_json("x", "m")
    assert len(seen) == 1


def test_chat_json_network_error_passes_through_no_retry(service):
    seen = service(OSError("down"))
    with pytest.raises(OSError, match="down"):
        llm.chat_json("x", "m")
    assert len(seen) == 1


@pytest.mark.parametrize("key", [None, "", " "])
def test_chat_json_missing_key_no_request(service, monkeypatch, key):
    seen = service()
    monkeypatch.delenv("OLLAMA_API_KEY")
    if key is not None:
        monkeypatch.setenv("OLLAMA_API_KEY", key)
    assert not llm.available()
    with pytest.raises(llm.LlmError, match="OLLAMA_API_KEY is not set"):
        llm.chat_json("x", "m")
    assert not seen


def test_available(monkeypatch):
    assert not llm.available()
    monkeypatch.setenv("OLLAMA_API_KEY", "key-word")
    assert llm.available()
