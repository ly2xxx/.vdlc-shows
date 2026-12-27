"""The model client, with a stand-in for the network."""
import hashlib
import io
import json

import pytest

from vdlc_shows import llm, trace
from vdlc_shows.record import Notes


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
            return io.BytesIO(json.dumps(answer if isinstance(answer, dict) else {"message": {"content": answer}}).encode())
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


@pytest.fixture
def asked(tmp_path, monkeypatch):
    """The spans of the questions that a function asks, as the notes have them, and the file's text."""
    monkeypatch.setenv("RUN_NOTES", str(tmp_path))

    def run(function):
        with trace.stage("write"):
            try:
                function()
            except (llm.LlmError, OSError):
                pass
        text = (tmp_path / "2-write.json").read_text(encoding="utf-8")
        return [one for one in Notes.model_validate_json(text).spans if one.name == "Ask the model"], text
    return run


def test_chat_json_records_the_call(service, asked):
    service({"message": {"content": '{"title": "Kettle"}'}, "prompt_eval_count": 12, "eval_count": 5})
    (one,), _ = asked(lambda: llm.chat_json("Write.", "a-model"))
    call = one.call
    assert (call.model, call.prompt, call.prompt_letters, call.answer, call.input_tokens, call.output_tokens, call.requests, call.continues) == ("a-model", "Write.", 6, {"title": "Kettle"}, 12, 5, 1, None)
    assert call.prompt_sha256 == hashlib.sha256(b"Write.").hexdigest() and one.status == "OK" and one.end_time >= one.start_time


def test_an_answer_that_cannot_be_read_is_recorded_as_its_words(service, asked):
    service({"message": {"content": None}, "prompt_eval_count": 12}, {"message": {"content": "Sorry, no."}, "prompt_eval_count": 12, "eval_count": "five"})
    (one,), _ = asked(lambda: llm.chat_json("Write.", "a-model"))
    assert (one.status, one.description) == ("ERROR", "LlmError") and (one.call.requests, one.call.answer, one.call.input_tokens, one.call.output_tokens) == (2, "Sorry, no.", 24, None)


def test_chat_json_error_records_type_not_words(service, asked):
    service(OSError("a private address"))
    (one,), text = asked(lambda: llm.chat_json("Write.", "a-model"))
    assert (one.status, one.description, one.call.requests, one.call.answer) == ("ERROR", "OSError", 0, None) and "private address" not in text


def test_chat_json_private_prompt_is_empty(service, asked):
    """Also when the reason is given by a step further out. How long it was, its fingerprint and the answer stay."""
    service("[]", "[]")

    def talk():
        with trace.span("Choose the stories", private="other articles"), trace.span("Inside"):
            llm.chat_json("Pick from: a whole article.", "a-model")
        llm.chat_json("Pick from: a whole article. And more.", "a-model")
    (hidden, shown), text = asked(talk)
    assert (hidden.call.prompt, hidden.call.prompt_letters, hidden.call.answer) == ("", 27, []) and hidden.call.prompt_sha256 == hashlib.sha256(b"Pick from: a whole article.").hexdigest()
    assert '"private": "other articles"' in text and shown.call.continues is None and shown.call.prompt.endswith("And more.")   # it can't go on from words that nobody sees


def test_chat_json_continuation_keeps_only_the_remainder(service, asked):
    service("[]", "[]", "[]", "[]")

    def talk():
        for tries, prompt in enumerate(("Write a set.", "Write a set. Fix the title.", "Write a set. Fix the title. And the end."), 1):
            with trace.span(f"Try {tries}"):
                llm.chat_json(prompt, "a-model")
        llm.chat_json("Something else.", "a-model")
    (first, second, third, other), _ = asked(talk)
    assert [(one.call.continues, one.call.prompt) for one in (first, second, third, other)] == [
        (None, "Write a set."), (first.span_id, " Fix the title."), (first.span_id, " Fix the title. And the end."), (None, "Something else.")]
    assert second.call.prompt_letters == 27


def test_a_key_in_a_prompt_and_an_answer_is_not_recorded(service, asked, monkeypatch):
    service('{"title": "it is key-word-123, he said"}')
    monkeypatch.setenv("OLLAMA_API_KEY", "key-word-123\n")
    (one,), text = asked(lambda: llm.chat_json("Is key-word-123 a word?", "a-model"))
    assert "word-123" not in text and one.call.prompt == "Is *** a word?" and one.call.answer == {"title": "it is ***, he said"}


def test_no_request_header_or_show_setting_is_saved(service, asked):
    service("[]")
    _, text = asked(lambda: llm.chat_json("Write.", "a-model"))
    assert not any(word in text for word in ("Authorization", "Bearer", "key-word", "ollama.com", "show.toml", "Test Night"))


def test_half_a_character_is_no_reason_to_lose_the_notes(service, asked, capsys):
    """A site may send it, and no file can hold it."""
    service('{"ok": true}')
    answers = []
    (one,), _ = asked(lambda: answers.append(llm.chat_json("Write \ud83d.", "a-model")))
    assert answers == [{"ok": True}] and one.call.prompt == "Write ?." and one.status == "OK" and capsys.readouterr().out == ""


def test_chat_json_without_run_notes_makes_no_file(service, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    seen = service("[]")
    assert llm.chat_json("x", "m") == [] and len(seen) == 1 and list(tmp_path.iterdir()) == []
