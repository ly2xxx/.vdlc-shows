<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/run-trace.md#rules-for-every-piece,docs/run-trace.md#facts-the-plan-must-not-guess,docs/run-trace.md#piece-1@8b598a6 -->
## Summary

This change adds optional, durable per-command run notes for people operating a show, so they can reconstruct what a run did, how long each step took and why a story, model call or rule was refused. It introduces `vdlc_shows/trace.py` and `vdlc_shows/record.py`, records model calls and rule outcomes, redacts secrets, and leaves the show files and existing function answers unchanged.

## Behaviour

1. Given `RUN_NOTES` is unset or empty, when any of the seven commands `find`, `pick`, `write`, `voice`, `film`, `short` or `book` runs, then no notes file is created and `trace.py`/`record.py` do not call `llm.chat_json` or `llm._send`.
2. Given `RUN_NOTES=notes`, when `find` runs, then `notes/1-find.json` is written; when `pick` or `write` runs, then `notes/2-<command>.json` is written; when `voice` runs, then `notes/3-voice[-<episode's folder>].json` is written; when `film` or `short` runs, then `notes/4-<command>[-<episode's folder>].json` is written; when `book` runs, then `notes/5-book[-<episode's folder>].json` is written.
3. Given notes are enabled and a span starts or ends, when that save point is reached, then the command's notes file is rewritten with the spans known so far, so a command stopped after a span starts leaves that span in the file.
4. Given notes are enabled and a span is opened while another span is open, when the span is saved, then its `parent_id` is the open span's `span_id`; a command span's `parent_id` is `trace_id[:16]`.
5. Given the same `RUN_URL` is set in two jobs, when each job computes its notes trace id, then both use the same 32-hex-digit `trace_id` without communicating with each other.
6. Given any saved notes file, when parsed, then each span has `name`, `trace_id`, `span_id`, `parent_id`, `start_time`, `end_time`, `status`, `description`, `attributes`, `events`, `call` and `rules`; each event has `name`, `timestamp` and `attributes`.
7. Given a span ends without exception, when saved, then `status` is `OK`; given a span is still open, then `status` is `UNSET` and `end_time` is null; given an exception passes through, then `status` is `ERROR` and `description` is `type(error).__name__`.
8. Given a command exits non-zero and `report.output("problem", ...)` has words, when the command span is saved, then its status is `ERROR` and `description` contains those `problem` words.
9. Given an open span, when `trace.note(**attributes)` is called, then those attributes are added to that span; when `trace.event(name, text)` is called, then an event with that name and text is added; with no open span, both do nothing.
10. Given an open span, when `report.say(text)` is called, then the open span gets an event carrying `text`; when `report.warning(title, text)` is called, then the open span gets an event carrying the title and text; with no open span, neither adds an event.
11. Given `write` processes stories and tries, when notes are saved, then there is one story span per story and one try span per try, each try span is nested under its story span, and each try's model call is nested under that try span; a story that fails before a later story passes leaves both stories' spans and all their tries.
12. Given a model call, when it is saved, then its span is named `Ask the model` and `call` has `model`, `prompt`, `prompt_letters`, `prompt_sha256`, `continues`, `answer`, `input_tokens`, `output_tokens` and `requests`; `requests` counts the HTTP requests made; `input_tokens` and `output_tokens` are the reply's `prompt_eval_count` and `eval_count` when present, otherwise null.
13. Given a model call is made under a private span, when it is saved, then `prompt` is empty and no prompt text is saved; a story's span is private until that story has an episode.
14. Given a non-private prompt contains text from other articles, when its call is saved, then `prompt` is empty, `prompt_letters` is its length and `prompt_sha256` is its fingerprint, the reason is recorded on the span, and no other article text is saved.
15. Given a model prompt begins with an earlier model call's prompt in the same trace, when the later call is saved, then its `prompt` is only the remainder after that earlier prompt and `continues` is the earlier call's `span_id`.
16. Given a model call raises an error, when its span is saved, then only `type(error).__name__` is recorded and the error's words are absent from the notes.
17. Given a model try is refused by the checks, when its call is saved, then `answer` contains the refused try's script.
18. Given `topics` asks the model, when notes are saved, then its call is nested under a private span named `Choose the stories` or `Find repeats`, depending on the call, and the prompt is empty.
19. Given `short.choose` asks the model, when notes are saved, then its call is nested under `Choose the Short's clips`, and each returned clip and the model's `why` are recorded as attributes.
20. Given `scripts.rules(show, script, facts, language)` is called, when it returns, then the rules are in the order `facts`, `shape`, `length`, `language`, `numbers`, `the show's own`, and each has `name`, `needed`, `found`, `passed` and `problems`.
21. Given `scripts.check(show, script, facts, language)` is called, when it returns, then it returns the same `(problems, names)` as before this change and records the same rule list on the current try span.
22. Given `write` checks enough facts for the story being written or for a story the model chose, when notes are saved, then an `Enough facts` rule is recorded for that story.
23. Given `topics` finds a repeat, when notes are saved, then a `new news` rule is recorded for it.
24. Given `short` refuses a clip, when notes are saved, then a `fits the Short` rule is recorded for it.
25. Given an environment variable name ends in `KEY`, `TOKEN`, `PASSWORD` or `SECRET`, or is `MAIL_USERNAME` or `MAIL_TO`, and its value as written is at least 8 characters, when any notes file is saved, then every occurrence of that value in recorded text is replaced by `***`; shorter values are unchanged and names are matched case-sensitively.
26. Given any notes file is saved, when scanned, then it contains no HTTP header and no show setting value.
27. Given a span would fail strict Pydantic validation, when it is saved, then only its `name`, `trace_id`, `span_id`, `parent_id`, `start_time`, `end_time` and `status` are written, `description`, `attributes`, `events`, `call` and `rules` are omitted, and one `report.warning` names the invalid field.
28. Given a record model receives a missing field, an unknown field, or a value of the wrong kind, when validated, then it raises Pydantic `ValidationError`.
29. Given `RUN_NOTES` names a folder that cannot be written, when a command tries to save a note, then one `report.warning` is emitted and the command continues with the same answer and exit code it would have without notes.
30. Given `requirements.in` and `requirements.txt`, when the repository's pinning check runs, then `pydantic` is listed in `requirements.in`, and `requirements.txt` pins `pydantic==2.14.4` plus `annotated-types==0.8.0`, `pydantic-core==2.50.5` and `typing-inspection==0.4.5`.
31. Given `README.md`, when read, then it documents `RUN_NOTES` with the other settings and contains a short part titled "The run's notes".
32. Given the change is checked offline, when `pytest -q` runs, then `tests/test_trace.py` and `tests/test_record.py` plus `tests/test_llm.py`, `tests/test_topics.py`, `tests/test_short.py`, `tests/test_scripts.py` and `tests/test_write.py` cover nested spans, an error, a stopped step, no notes folder, an unwritable folder, a wrong attribute, a key in a prompt, an answer, an event, private prompts, a story that fails before one that passes, and unchanged `check` answers, and all existing tests pass.

## Interfaces

New `vdlc_shows/trace.py`:

- `span(name: str, private: str = "", **attributes: object)` returns a context manager yielding `record.Span`; it opens a span under the open span (if any), adds `attributes`, and saves at start and end.
- `note(**attributes: object) -> None` adds attributes to the open span; does nothing without one.
- `event(name: str, text: str) -> None` adds an event to the open span; does nothing without one.
- `stage(command: str, episode: str | None = None)` returns a context manager yielding the command `record.Span`; it opens the command span and writes `<RUN_NOTES>/<n>-<command>[-<episode's folder>].json` at each span start and end.

New `vdlc_shows/record.py`:

Pydantic v2 models, each with `extra="forbid"`; all fields are required, optional values are present as `null` or empty lists. `trace_id` is 32 lowercase hex digits, `span_id` is 16; timestamps use the OpenTelemetry text form such as `2026-12-27T04:13:22.830156Z`.

```text
Event:
  name: str
  timestamp: str
  attributes: dict[str, str | int | float | bool | list[str]]

Call:
  model: str
  prompt: str
  prompt_letters: int
  prompt_sha256: str
  continues: str | None
  answer: dict | list | None
  input_tokens: int | None
  output_tokens: int | None
  requests: int

Rule:
  name: str
  needed: str | int | float | bool | list[str]
  found: str | int | float | bool | list[str]
  passed: bool
  problems: list[str]

Span:
  name: str
  trace_id: str
  span_id: str
  parent_id: str | None
  start_time: str
  end_time: str | None
  status: str        # one of UNSET, OK, ERROR
  description: str
  attributes: dict[str, str | int | float | bool | list[str]]
  events: list[Event]
  call: Call | None
  rules: list[Rule]

Notes:
  trace_id: str
  run_url: str
  spans: list[Span]
```

`str | int | float | bool | list[str]` is the attribute union for span attributes and rule `needed`/`found`.

Existing `vdlc_shows/llm.py`:

- `chat_json(prompt: str, model: str, timeout: float | None = None) -> dict | list` keeps its existing callers and two-positional-argument form; it opens the `Ask the model` call span.
- `_send(prompt: str, model: str, timeout: float | None) -> dict` is new and returns the service's whole reply; `tests/stand_in.py` replaces this instead of `chat_json`.

Existing `vdlc_shows/scripts.py`:

- `rules(show: Show, script: dict, facts: dict, language: str) -> list[record.Rule]` is new and returns the six rules in the stated order.
- `check(show: Show, script: dict, facts: dict, language: str)` keeps its existing return `(problems, names)` and is implemented through `rules`.

Existing `vdlc_shows/report.py`:

- `say(text: str) -> None` and `warning(title: str, text: object) -> None` keep their signatures; they also add events when a span is open.

Existing `vdlc_shows/__main__.py`:

- No CLI change; `main` wraps each of the seven commands in `trace.stage(command, episode)`.

Existing recording points with no public signature changes:

- `vdlc_shows/topics.py`: model calls under private spans `Choose the stories` and `Find repeats`.
- `vdlc_shows/short.py`: model call under `Choose the Short's clips`, recording each clip and the model's `why`.
- `vdlc_shows/write.py`: `Write the script`, per-story and per-try spans.
- `vdlc_shows/llm.py`: `Ask the model`.

`tests/stand_in.py`:

- `def chat(prompt: str, model: str, timeout: float | None = None) -> dict` stands in for `llm._send`, returns an Ollama-shaped whole reply, and is bound to `llm._send` rather than `llm.chat_json`.

## Out of scope

- A server or library of OpenTelemetry, LiteLLM, LlamaIndex or OPA; LangGraph, Temporal or MCP.
- Moving the rules to a file, blocking an episode because of its record, or the YouTube workflow.
- A viewer, dashboard, retention rule, upload or backfill for old runs; later pieces of the run trace.
- Any new show function, show-specific behaviour, real show name, or change to a show's files.
- Any redesign of function arguments or answers, including keeping `llm.chat_json(prompt, model)` callable with two positional arguments.
- Any change to what an episode does or to what existing tests assert.

## Open questions

- The design gives only one command span name, `Write the script`; assume each command uses its workflow stage title, with `pick` and `write` in stage 2 and `film` and `short` in stage 4.
- The design says the trace id is made from `RUN_URL` but not how; assume a stable 32-lowercase-hex-digit hash so every job of a run agrees without talking.
- The secret rule does not say whether names are matched case-sensitively; assume yes, and that the 8-character minimum applies to the value as written.
- The design names `Rule.needed` and `Rule.found` but not their value types; assume they use the same text/number/true-or-false/list-of-texts union, with an empty string when a rule has no value.
- The design does not say what value a missing token count has; assume `null`.
- The design does not name the events added by `report.say` and `report.warning`; assume event names `say` and `warning`, with the text in attributes.
- The design requires a reason for other-article prompts but does not name its field; assume a span attribute `reason`.
- The design does not name the per-story and per-try spans of `write`; assume tests assert their nesting and count, not a fixed public name.
- The design says `tests/stand_in.py` replaces `llm._send` but does not give the helper's new return shape; assume its `chat` stand-in returns the whole Ollama-shaped reply and accepts `timeout`.
