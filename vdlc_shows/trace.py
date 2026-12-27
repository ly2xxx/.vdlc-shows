"""The run's notes: a span for every step of making an episode.

The book's idea: OpenTelemetry (chapter 8). A trace is one whole piece of work, here one episode; a span is one step of it, with a start, an
end, a status and notes. Each span names its parent: a try belongs to its story, the story to "Write the script", and that to the episode.
The real tool sends its spans to a server, which draws them. This saves them in the same shape as files, because a run has only GitHub.
Left out: the server, sampling, links from one trace to another, and measuring anything but time.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import secrets
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from pydantic import ValidationError

from . import report
from .record import Event, Notes, Rule, Run, Span, wrong

STAGES = {"find": (1, "Find the stories"), "pick": (2, "Read the pick"), "write": (2, "Write the script"), "voice": (3, "Record the voice"),
          "film": (4, "Film the video"), "short": (4, "Film the Short"), "book": (5, "Make the script book")}   # the workflow's numbers
SECRET = ("KEY", "TOKEN", "PASSWORD", "SECRET")   # how the names of settings end that nobody may read
ADDRESSES = ("MAIL_USERNAME", "MAIL_TO")
BARE = ("name", "trace_id", "span_id", "parent_id", "start_time", "end_time", "status")   # what is left of a span that doesn't fit the record

_spans: list[Span] = []     # all of this command's, in the order they began
_open: list[Span] = []      # those that go on, the innermost last
_unfit: set[str] = set()    # the ids of those that don't fit the record
_file: Path | None = None   # where they are saved


def now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def trace_id() -> str:
    """The same in every job of a run, without a word between them: it is made from the run's address."""
    return hashlib.sha256((os.environ.get("RUN_URL") or os.environ.get("RUN_NOTES") or "").encode()).hexdigest()[:32]


@contextmanager
def span(name: str, private: str = "", **attributes: object) -> Iterator[Span]:
    """A step: everything inside `with trace.span("Try 1"):` belongs to it. An error that passes through is noted and goes on its way."""
    whole = trace_id()
    one = Span.model_construct(name=name, trace_id=whole, span_id=secrets.token_hex(8), parent_id=_open[-1].span_id if _open else whole[:16], start_time=now(), private=private)
    one.attributes |= attributes   # all of it is checked when it is saved, not here: a wrong note never stops a step
    _spans.append(one)
    _open.append(one)
    _save()
    try:
        yield one
    except BaseException as error:
        one.status, one.description = "ERROR", one.description or type(error).__name__
        raise
    finally:
        one.status = "OK" if one.status == "UNSET" else one.status
        one.end_time = now()
        _open.remove(one)
        _save()


def note(**attributes: object) -> None:
    """Facts about the open step, such as how long the film is."""
    if _open:
        _open[-1].attributes |= attributes


def event(name: str, text: object) -> None:
    """Something that happened at one moment of the open step."""
    if _open:
        _open[-1].events.append(Event.model_construct(name=name, timestamp=now(), attributes={"text": str(text)}))


def saving() -> bool:
    """Whether this command leaves notes. Without them nothing extra is asked of the model."""
    return _file is not None


def record_rule(rule: Rule) -> None:
    """A rule that was asked in the open step, whatever it said."""
    if _open:
        _open[-1].rules.append(rule)


def record_rules(rules: list[Rule]) -> None:
    for rule in rules:
        record_rule(rule)


def failed(why: object) -> None:
    """The open step went wrong, but nothing was raised: a refused script, or a command that says so with its exit code."""
    if _open:
        _open[-1].status, _open[-1].description = "ERROR", str(why)


@contextmanager
def stage(command: str, episode: Path | str | None = None) -> Iterator[Span]:
    """The first span of a command. With RUN_NOTES its spans are saved in a file of its own in that folder."""
    global _file
    number, name = STAGES[command]
    folder, about = os.environ.get("RUN_NOTES", "").strip(), {"episode": Path(episode).resolve().name} if episode else {}
    _spans.clear()
    _open.clear()
    _unfit.clear()
    report.LAST_OUTPUT.clear()
    _file = Path(folder) / f"{'-'.join([str(number), command, *about.values()])}.json" if folder else None
    try:
        with span(name, **about) as one:
            yield one
    finally:
        _file = None


def ended(code: int) -> None:
    """What a command's exit code says of its stage: all but 0 is an error, in the words that its `problem` has."""
    if code:
        failed(report.LAST_OUTPUT.get("problem") or f"it ended with {code}")


def _checked(one: Span) -> Span:
    """The span as it may be saved. Of one that doesn't fit the record only the bare facts are left, and a warning names the field."""
    if one.span_id not in _unfit:
        try:
            return Span.model_validate(one.model_dump(warnings=False))
        except ValidationError as error:
            _unfit.add(one.span_id)
            report.warning("The run's notes", f"what {one.name!r} noted is left out, because it doesn't fit the record: {wrong(error)}")
    return Span(**{name: getattr(one, name) for name in BARE})


def _private(one: Span) -> bool:
    """Whether this step, or a step around it, says why its question may not be shown."""
    around = {other.span_id: other for other in _spans}
    while one and not one.private:
        one = around.get(one.parent_id)
    return bool(one)


def _shown(one: Span, asked: list[Span]) -> Span:
    """The step as others may read it: no words of a private question, and words that open two questions only once. `asked` has the whole ones."""
    if not one.call:
        return one
    call, first = one.call.model_copy(), None
    if _private(one):
        call.prompt, call.answer = "", None if isinstance(call.answer, str) else call.answer   # words instead of JSON may repeat the question
    elif first := next((other for other in asked if call.prompt.startswith(other.call.prompt)), None):
        call.continues, call.prompt = first.span_id, call.prompt[len(first.call.prompt):]
    elif call.prompt:
        asked.append(one)
    return one.model_copy(update={"call": call})


def _secrets() -> list[str]:
    """What must never be read: the keys and addresses of this run, as they are and as JSON writes them, the longest first."""
    values = [value.strip() for name, value in os.environ.items() if name.endswith(SECRET) or name in ADDRESSES]
    return sorted({way for value in values if len(value) >= 8 for way in (value, json.dumps(value)[1:-1])}, key=len, reverse=True)


def _clean(value: object, hidden: list[str]) -> object:
    """The same without a secret in any of its texts, wherever it may have come from."""
    if isinstance(value, dict):
        return {_clean(key, hidden): _clean(one, hidden) for key, one in value.items()}
    if isinstance(value, list):
        return [_clean(one, hidden) for one in value]
    if isinstance(value, str):
        for secret in hidden:
            value = value.replace(secret, "***")
    return value


def _save() -> None:
    """Again at each start and end, so a step that is stopped leaves what it had. Whatever goes wrong here never stops a run."""
    global _file
    if not _file:
        return
    try:
        asked: list[Span] = []
        notes = Notes(trace_id=trace_id(), run_url=os.environ.get("RUN_URL", ""), spans=[_shown(_checked(one), asked) for one in _spans])
        _file.parent.mkdir(parents=True, exist_ok=True)
        half = _file.with_suffix(".part")
        half.write_text(json.dumps(_clean(notes.model_dump(mode="json", exclude_unset=True), _secrets()), ensure_ascii=False, indent=2) + "\n", encoding="utf-8", errors="replace")   # a site may send half a character
        half.replace(_file)   # a command that is stopped while it saves leaves the file from before
    except (OSError, ValueError) as error:
        _file = None
        report.warning("The run's notes", f"not saved ({type(error).__name__}: {error}); the run goes on")
    else:
        _shorten(_file)


def _shorten(file: Path) -> None:
    """What was saved, in a few lines beside it, for a comment when no pull request opens. The job that writes the comment has no engine, so it is ready made."""
    from . import page   # not above: it needs modules that need this one
    try:
        file.with_suffix(".md").write_text(page.short_version(Notes.model_validate_json(file.read_text(encoding="utf-8"))), encoding="utf-8")
    except Exception as error:   # whatever it is, a page must not stop a run
        if not _open:   # once, at the command's end
            report.warning("The run's notes", f"no short version of {file.name} ({type(error).__name__}: {error}); the run goes on")


def join(folder: Path, show: str, episode: str) -> Run:
    """One trace from the notes that each machine of the run left. What can't be read is named in it, with a warning."""
    whole, spans, missing = trace_id(), [], []
    for file in sorted(Path(folder).glob("*.json")):
        try:
            notes = Notes.model_validate_json(file.read_text(encoding="utf-8"))
            if notes.trace_id != whole:
                raise ValueError("it is from another run")
            spans += notes.spans
        except (OSError, ValueError) as error:
            missing.append(file.name)
            report.warning("The run's notes", f"{file.name} is left out: {wrong(error) if isinstance(error, ValidationError) else error}")
    if not spans:
        raise ValueError(f"no notes of this run in {folder}")
    first = Span(name="Episode", trace_id=whole, span_id=whole[:16], parent_id=None, status="OK", start_time=min(one.start_time for one in spans), end_time=max(one.end_time or one.start_time for one in spans))
    return Run(version=1, trace_id=whole, show=show, episode=episode, run_url=os.environ.get("RUN_URL", ""), missing=missing, spans=[first, *sorted(spans, key=lambda one: one.start_time)])


report.on_say = lambda text: event("say", text)
report.on_warning = lambda title, text: event("warning", f"{title}: {text}")
