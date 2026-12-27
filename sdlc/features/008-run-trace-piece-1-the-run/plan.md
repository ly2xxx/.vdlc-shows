<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/run-trace.md#rules-for-every-piece,docs/run-trace.md#facts-the-plan-must-not-guess,docs/run-trace.md#piece-1@688161e -->
## Approach
Add an optional JSON run-notes layer around the existing commands: `trace.py` owns spans, files and redaction; `record.py` owns the strict Pydantic shape; `llm.py` opens one model-call span and records the whole Ollama reply; `scripts.py` exposes the six rules and `check` keeps its old answers; `report.py` only gains event hooks; every command is wrapped in `trace.stage` from `__main__.py`. Without `RUN_NOTES`, all of this is a no-op and no show file or existing function answer changes.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| With `RUN_NOTES=notes`, each of the seven commands leaves `<n>-<command>[-<episode's folder>].json`, written at every span start and end, so a stopped step keeps what it had; without `RUN_NOTES`, no file is written and no extra model question is asked. | 1, 2, 3, 4, 5, 7, 8, 29 | 1 |
| The saved spans have name, trace/span ids, parent id, start/end, status/description, attributes and events, nested with the open span as parent; the command span is parented to `trace_id[:16]`; the same `RUN_URL` gives the same trace id across jobs; an error passing through marks `ERROR` with the error's type and a non-zero exit carries the `problem` words; `report.say` and `report.warning` are events, and `write` has spans for each story and each try. | 4, 6, 7, 8, 9, 10, 11 | 1, 3 |
| A model call is recorded with model, prompt, answer, input/output token counts and request count; private prompts are empty, other-article prompts keep only length, fingerprint and reason, a continuation keeps only its remainder plus the earlier span id, and a story's prompt stays private until it has an episode; model errors appear only as `type(error).__name__`. | 12, 13, 14, 15, 16, 17, 18, 19 | 3 |
| Rule outcomes are recorded as name, needed, found, passed and problems, in the existing rule order, and `check` returns the same answers as before; enough-facts, new-news and "fits the Short" rules are recorded where the design names them. | 20, 21, 22, 23, 24 | 4 |
| Before saving, values of environment variables ending in `KEY`, `TOKEN`, `PASSWORD` or `SECRET`, plus `MAIL_USERNAME` and `MAIL_TO`, are replaced by `***` when 8 letters or longer; no header or setting is recorded; a span that fails strict validation saves name, ids, times and status only with one warning naming the field; an unwritable notes folder gives one `report.warning` and the run continues without that note; `pydantic` is added and pinned in both requirements files; the README documents `RUN_NOTES` and adds a short "The run's notes" part. | 25, 26, 27, 28, 29, 30, 31 | 1, 2 |
| New offline pytest tests in `tests/test_trace.py` and `tests/test_record.py`, with `test_llm.py`, `test_topics.py`, `test_short.py`, `test_scripts.py` and `test_write.py`, cover nested spans, an error, a stopped step, no notes folder, an unwritable folder, a wrong attribute, a key in a prompt, an answer and an event, and the recording points, without changing what existing tests assert. | 32 | 1, 2, 3, 4 |
| The existing tests still pass. | 32 | 1, 2, 3, 4 |

## Phase 1: OpenTelemetry (chapter 8): a span for every step.
<!-- phase: 1 -->
<!-- targets: vdlc_shows/trace.py, vdlc_shows/report.py, vdlc_shows/__main__.py, README.md, tests/test_trace.py -->
<!-- frozen: tests/actions.py, tests/conftest.py, tests/stand_in.py, tests/test_aloud.py, tests/test_book.py, tests/test_check.py, tests/test_episode.py, tests/test_film.py, tests/test_llm.py, tests/test_mail.py, tests/test_numbers.py, tests/test_project.py, tests/test_rehearsal.py, tests/test_report.py, tests/test_scripts.py, tests/test_settings.py, tests/test_sfx.py, tests/test_short.py, tests/test_tall.py, tests/test_template.py, tests/test_timing.py, tests/test_topics.py, tests/test_voice.py, tests/test_words.py, tests/test_workflow.py, tests/test_write.py, tests/test_youtube.py, tests/test_youtube_workflow.py -->

**Goal:** With `RUN_NOTES` set, each command writes one JSON file at every span start and end, with correct nesting, statuses, events and redaction; without it, nothing is written.

**Changes:**
- `vdlc_shows/trace.py` (new): docstring, at most eight lines: “OpenTelemetry (chapter 8): a span for every step. The real tool sends spans to a collector; this writes JSON beside the run and leaves out collectors, sampling and resource attributes.”
  - Imports: `contextlib`, `dataclasses`, `datetime`, `hashlib`, `json`, `os`, `re`, `typing`, `uuid`, `pathlib.Path`, `vdlc_shows.report`.
  - Constants: `_STAGES: dict[str, tuple[int, str]] = {"find": (1, "Find the stories"), "pick": (2, "Write the script"), "write": (2, "Write the script"), "voice": (3, "Record the voice"), "film": (4, "Film the video"), "short": (4, "Film the video"), "book": (5, "Make the script book")}`.
  - Internal `@dataclass class Event`: `name: str`, `timestamp: str`, `attributes: dict[str, object]`.
  - Internal `@dataclass class Span`: `name: str`, `trace_id: str`, `span_id: str`, `parent_id: str | None`, `start_time: str`, `end_time: str | None`, `status: str`, `description: str`, `attributes: dict[str, object]`, `events: list[Event]`, `call: dict | None`, `rules: list[dict]`, plus internal `private: str = ""` excluded from saved JSON.
  - Internal `@dataclass class _Stage`: `command: str`, `episode: str | None`, `trace_id: str`, `path: Path`, `spans: list[Span]`, `warned: bool = False`.
  - Module state: `_stage: _Stage | None`, `_stack: list[Span]`, `_invalid_warned: set[str]`.
  - `_now() -> str`: UTC ISO-8601 with microseconds and `Z`, e.g. `2026-12-27T04:13:22.830156Z`, using `datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")`.
  - `_trace_id() -> str`: if `RUN_URL` is non-empty, `hashlib.sha256(os.environ["RUN_URL"].encode("utf-8")).hexdigest()[:32]`; otherwise `uuid.uuid4().hex`.
  - `_enabled() -> bool`: `bool(os.environ.get("RUN_NOTES", "").strip())`.
  - `_secrets() -> list[str]`: every environment value whose name ends exactly in `KEY`, `TOKEN`, `PASSWORD` or `SECRET`, or is exactly `MAIL_USERNAME` or `MAIL_TO`, with `len(value) >= 8`; sort longest first.
  - `_redact(value: object) -> object`: recursively replace every secret string occurrence in strings, dict keys and list items with `***`; leave non-strings unchanged.
  - `_notes_path(command: str, episode: str | None) -> Path`: `Path(os.environ["RUN_NOTES"]) / f"{number}-{command}{suffix}.json"`, where `suffix = f"-{Path(episode).name or Path(episode).resolve().name}"` when `episode` truthy, else `""`.
  - `_save() -> None`: if disabled or no stage, return. Build `{"trace_id": stage.trace_id, "run_url": os.environ.get("RUN_URL", ""), "spans": [saved dicts]}`; redact; write with `json.dumps(data, indent=2, ensure_ascii=False)` and `Path.write_text(..., encoding="utf-8")`. Catch `OSError` and `ValueError`; if `not stage.warned`, call `report.warning("run notes", f"could not write {path}: {error}")`, set `warned = True`, and return.
  - `_reset() -> None`: clear `_stage`, `_stack`, `_invalid_warned`; used by tests.
  - `span(name: str, private: str = "", **attributes: object)` using `@contextlib.contextmanager`; yields `Span`. Parent is `_stack[-1].span_id` if a span is open, else the stage command span id if a stage exists, else `trace_id[:16]`. Create `span_id = uuid.uuid4().hex[:16]`, `start_time = _now()`, `status = "UNSET"`, `description = ""`, `events = []`, `call = None`, `rules = []`, `attributes = dict(attributes)`, `private = private`. Append to stack, `_save()`. On exception: set `status = "ERROR"`, `description = type(error).__name__`, re-raise. In `finally`: if `end_time is None`, set `end_time = _now()`; if `status == "UNSET"`, set `"OK"`; remove from stack; `_save()`.
  - `note(**attributes: object) -> None`: if stack, `stack[-1].attributes.update(attributes)`.
  - `event(name: str, text: str) -> None`: if stack, append `Event(name=name, timestamp=_now(), attributes={"text": str(text)})`.
  - `stage(command: str, episode: str | None = None)` using `@contextlib.contextmanager`; yields `Span`. Validate `command in _STAGES`, else raise `ValueError(f"unknown command {command!r}")`. Set `trace_id = _trace_id()`; `report.LAST_OUTPUT.pop("problem", None)`; create command span with `name = _STAGES[command][1]`, `span_id = uuid.uuid4().hex[:16]`, `parent_id = trace_id[:16]`, `start_time = _now()`, `status = "UNSET"`, `description = ""`, empty attributes/events, `call = None`, `rules = []`. Set `_stage`, `_stack = [command_span]`, `_save()`. In `try`: yield command_span. In `finally`: if `report.LAST_OUTPUT.get("problem")`, set command status `"ERROR"` and description to that string; if `end_time is None`, set `end_time = _now()`; if `status == "UNSET"`, set `"OK"`; `_save()`; `_reset()`.
  - Import-time hooks: set `report.on_say = lambda text: event("say", text)` and `report.on_warning = lambda title, text: event("warning", f"{title}: {text}")`; `event` already no-ops without an open span.
- `vdlc_shows/report.py`: add `LAST_OUTPUT: dict[str, str] = {}`, `on_say: typing.Callable[[str], None] | None = None`, `on_warning: typing.Callable[[str, object], None] | None = None`. In `say`, before printing, call `on_say(text)` if set. In `warning`, before sanitising `title`, call `on_warning(title, text)` if set. In `output`, set `LAST_OUTPUT[name] = str(value)` before writing. Do not import `trace` or any engine module.
- `vdlc_shows/__main__.py`: ensure the command subparsers store the command name; if the parser does not already have it, use `add_subparsers(dest="command", required=True)`. In `main`, replace the single `return args.run(args)` path with:
  ```python
  with trace.stage(args.command, getattr(args, "episode", None)) as span:
      try:
          code = args.run(args)
      except (OSError, ValueError) as error:
          report.output("problem", error)
          span.status = "ERROR"
          span.description = str(error)
          code = 2
      if code:
          span.status = "ERROR"
          if not span.description:
              span.description = report.LAST_OUTPUT.get("problem", "")
      return code
  ```
- `README.md`: add `RUN_NOTES` to the settings with the other environment settings, and add a short section titled exactly `## The run's notes` saying that setting it to a folder writes one JSON notes file per command, that it is off by default, and that secrets are redacted.
- `tests/test_trace.py` (new): add tests listed below. Use an autouse fixture that calls `trace._reset()` before and after each test, and `monkeypatch.delenv("RUN_NOTES", raising=False)` by default.

**Definition of done:**
- [ ] `tests/test_trace.py`, `test_stage_writes_at_every_span_start_and_end`: set `RUN_NOTES=tmp_path/"notes"`, `RUN_URL="https://example.test/run/1"`. Open `with trace.stage("find"):` then `with trace.span("child"):`; inside the child assert `notes/1-find.json` exists, has two spans, the child has `status == "UNSET"` and `end_time is None`. After exit, parse again and assert child `status == "OK"`, `end_time` is a string, command `parent_id == trace_id[:16]`, and `len(trace_id) == 32`.
- [ ] `tests/test_trace.py`, `test_same_run_url_gives_the_same_trace_id_and_nests_children`: run `stage("find")` then `stage("book", "2026-12-27")` with the same `RUN_URL`; assert `1-find.json` and `5-book-2026-12-27.json` have equal 32-hex `trace_id`; assert a nested `span("inner")` has `parent_id` equal to the command `span_id`.
- [ ] `tests/test_trace.py`, `test_error_marks_span_and_command_error`: inside `pytest.raises(ZeroDivisionError)`, open `stage("find")` and `span("child")` and execute `1 / 0`; parse the file and assert child and command both have `status == "ERROR"` and `description == "ZeroDivisionError"`.
- [ ] `tests/test_trace.py`, `test_problem_output_marks_command_error`: inside `with trace.stage("find"):` call `report.output("problem", "no usable news")`; after exit assert command `status == "ERROR"` and `"no usable news" in description`.
- [ ] `tests/test_trace.py`, `test_without_run_notes_writes_nothing`: delete `RUN_NOTES`; inside `stage("find")` and `span("child")` call `note(any="value")`; assert `not (tmp_path/"notes").exists()` and no file appeared under `tmp_path`.
- [ ] `tests/test_trace.py`, `test_unwritable_notes_folder_warns_once`: create `tmp_path/"not-a-folder"` as a file, set `RUN_NOTES` to that path, monkeypatch `report.warning` to append `(title, text)` to a list; run `stage("find")` with one child; assert the list has exactly one entry and no exception escaped.
- [ ] `tests/test_trace.py`, `test_secret_values_are_redacted`: monkeypatch `SOME_TOKEN="supersecretvalue"`, `MAIL_TO="person@example.test"`, `SHORT_KEY="short"`; inside `stage("find")` call `note(label="supersecretvalue person@example.test short")` and `event("event", "supersecretvalue")`; read the whole JSON text and assert `"supersecretvalue" not in text`, `"person@example.test" not in text`, `"***" in text`, and `"short" in text`.
- [ ] `tests/test_trace.py`, `test_report_say_and_warning_are_events`: inside `stage("find")` call `report.say("hello")` and `report.warning("careful", "text")`; assert the command span events are named `say` and `warning`, with attributes containing `"hello"`, `"careful"` and `"text"`.
- [ ] `tests/test_trace.py`, `test_note_and_event_do_nothing_without_a_span`: call `trace.note(a=1)` and `trace.event("x", "y")` outside any stage/span and assert no exception and no file.
- [ ] `tests/test_project.py` still passes after the README change.
- [ ] CLI smoke check: `python -m vdlc_shows --help` exits 0 and lists the seven commands.

**Verify:**
```bash
python -m pytest tests/test_trace.py tests/test_project.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Pydantic (chapter 2): the shape of the record.
<!-- phase: 2 -->
<!-- targets: vdlc_shows/record.py, vdlc_shows/trace.py, requirements.in, requirements.txt, tests/test_record.py, tests/test_trace.py -->
<!-- frozen: tests/actions.py, tests/conftest.py, tests/stand_in.py, tests/test_aloud.py, tests/test_book.py, tests/test_check.py, tests/test_episode.py, tests/test_film.py, tests/test_llm.py, tests/test_mail.py, tests/test_numbers.py, tests/test_project.py, tests/test_rehearsal.py, tests/test_report.py, tests/test_scripts.py, tests/test_settings.py, tests/test_sfx.py, tests/test_short.py, tests/test_tall.py, tests/test_template.py, tests/test_timing.py, tests/test_topics.py, tests/test_voice.py, tests/test_words.py, tests/test_workflow.py, tests/test_write.py, tests/test_youtube.py, tests/test_youtube_workflow.py -->

**Goal:** The notes shape is enforced by strict Pydantic models, invalid spans fall back to the minimal safe shape with exactly one warning, and the requirements files pin Pydantic.

**Changes:**
- `vdlc_shows/record.py` (new): docstring, at most eight lines: “Pydantic (chapter 2): the shape of the record. The real tool validates telemetry schemas; this validates one local JSON note and leaves out schema registries, migrations and version negotiation.”
  - Imports: `typing.Literal, TypeAlias`, `pydantic.BaseModel, ConfigDict, Field, ValidationError`.
  - `Attr: TypeAlias = str | int | float | bool | list[str]`.
  - Each model uses `model_config = ConfigDict(extra="forbid", strict=True)`.
  - `class Event(BaseModel)`: `name: str`, `timestamp: str`, `attributes: dict[str, Attr]`.
  - `class Call(BaseModel)`: `model: str`, `prompt: str`, `prompt_letters: int`, `prompt_sha256: str`, `continues: str | None`, `answer: dict | list | None`, `input_tokens: int | None`, `output_tokens: int | None`, `requests: int`.
  - `class Rule(BaseModel)`: `name: str`, `needed: Attr`, `found: Attr`, `passed: bool`, `problems: list[str]`.
  - `class Span(BaseModel)`: `name: str`, `trace_id: str = Field(pattern=r"^[0-9a-f]{32}$")`, `span_id: str = Field(pattern=r"^[0-9a-f]{16}$")`, `parent_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{16}$")`, `start_time: str`, `end_time: str | None`, `status: Literal["UNSET", "OK", "ERROR"]`, `description: str`, `attributes: dict[str, Attr]`, `events: list[Event]`, `call: Call | None`, `rules: list[Rule]`.
  - `class Notes(BaseModel)`: `trace_id: str = Field(pattern=r"^[0-9a-f]{32}$")`, `run_url: str`, `spans: list[Span]`.
- `vdlc_shows/trace.py`: replace the internal `Event`/`Span` dataclasses with a wrapper `@dataclass class _OpenSpan: span: record.Span; private: str = ""`. Public `span` yields `record.Span`. `_stack` and `_Stage.spans` hold `_OpenSpan`. `note`, `event`, `stage`, `_save` use `.span`. `_save` converts each wrapper to a raw dict, applies prompt privacy/redaction, validates with `record.Span.model_validate(raw)`, and on `ValidationError` writes the minimal dict with exactly `name`, `trace_id`, `span_id`, `parent_id`, `start_time`, `end_time`, `status`, omitting `description`, `attributes`, `events`, `call` and `rules`. The warning is `report.warning("run notes", f"{span.name}: {field}")` where `field = ".".join(str(part) for part in error.errors()[0]["loc"]) or "span"`, once per `span_id` using `_invalid_warned`.
- `requirements.in`: add `pydantic` with the existing packages.
- `requirements.txt`: add `annotated-types==0.8.0`, `pydantic==2.14.4`, `pydantic-core==2.50.5`, `typing-inspection==0.4.5`; keep `typing-extensions==4.16.0`.
- `tests/test_record.py` (new): tests below.
- `tests/test_trace.py`: add the invalid-span fallback test below.

**Definition of done:**
- [ ] `tests/test_record.py`, `test_models_round_trip`: construct `Event`, `Call`, `Rule`, `Span` and `Notes` with all fields; assert `Notes.model_validate_json(notes.model_dump_json()) == notes` and that `model_dump_json(indent=2)` is valid JSON.
- [ ] `tests/test_record.py`, `test_missing_field_raises_validation_error`: remove `name` from a valid span dict and assert `pytest.raises(ValidationError)` on `Span.model_validate`.
- [ ] `tests/test_record.py`, `test_unknown_field_raises_validation_error`: add `{"extra": 1}` to a valid span dict and assert `pytest.raises(ValidationError)`.
- [ ] `tests/test_record.py`, `test_wrong_kind_raises_validation_error`: set `attributes={"bad": None}` and assert `pytest.raises(ValidationError)`; set `status="BAD"` and assert `pytest.raises(ValidationError)`.
- [ ] `tests/test_trace.py`, `test_invalid_span_saves_minimal_and_warns_once`: monkeypatch `report.warning` to collect calls; set notes; inside `stage("find")` open `span("child")` and call `trace.note(bad=object())`; after exit assert the child dict has exactly `{"name", "trace_id", "span_id", "parent_id", "start_time", "end_time", "status"}`, no `attributes`, no `description`, and exactly one warning naming `attributes` or `bad`.
- [ ] `tests/test_project.py::test_every_package_is_pinned` passes; `pydantic` appears in `requirements.in` and is pinned in `requirements.txt`.

**Verify:**
```bash
python -m pytest tests/test_record.py tests/test_trace.py tests/test_project.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: LiteLLM (chapter 4): one door to the model.
<!-- phase: 3 -->
<!-- targets: vdlc_shows/llm.py, vdlc_shows/trace.py, vdlc_shows/topics.py, vdlc_shows/short.py, vdlc_shows/write.py, tests/stand_in.py, tests/test_rehearsal.py, tests/conftest.py, tests/test_llm.py, tests/test_topics.py, tests/test_short.py, tests/test_write.py, tests/test_trace.py, tests/test_record.py -->
<!-- frozen: tests/actions.py, tests/test_aloud.py, tests/test_book.py, tests/test_check.py, tests/test_episode.py, tests/test_film.py, tests/test_mail.py, tests/test_numbers.py, tests/test_project.py, tests/test_report.py, tests/test_scripts.py, tests/test_settings.py, tests/test_sfx.py, tests/test_tall.py, tests/test_template.py, tests/test_timing.py, tests/test_voice.py, tests/test_words.py, tests/test_workflow.py, tests/test_youtube.py, tests/test_youtube_workflow.py -->

**Goal:** Every model call is recorded as one `Ask the model` span with the whole Ollama reply, privacy rules, continuation, counts and error type, and the rehearsal replaces `_send` rather than `chat_json`.

**Changes:**
- `vdlc_shows/llm.py`: keep `HOST`, `LlmError`, `_key`, `available` unchanged. Add `_send(prompt: str, model: str, timeout: float | None = 300) -> dict`: checks `available()` exactly as today, builds the same body, request and headers, opens `urllib.request.urlopen(request, timeout=timeout)`, returns `json.loads(response.read().decode())` (the whole reply). Change `chat_json(prompt: str, model: str, timeout: float | None = 300) -> dict | list` to open `with trace.span("Ask the model"):`, call `trace._call_started(model, prompt)`, then for two attempts call `trace._call_request()` and `_send(prompt, model, timeout)`; parse `reply["message"]["content"]`; on JSON error continue; on non-dict/list raise `LlmError("the model did not return a JSON object or list")`; on success call `trace._call_answer(answer, reply)` and return; after two failures raise the existing `LlmError(f"the model did not return JSON: {last}")`. Do not put error text into the span; the context manager writes `type(error).__name__`.
- `vdlc_shows/trace.py`: add internal call helpers.
  - `_call_started(model: str, prompt: str) -> None`: return if no open span. Find the latest earlier `(span_id, raw_prompt)` in the stage where `raw_prompt != ""` and `prompt.startswith(raw_prompt)`; use `reversed` order. Set `continues = earlier_span_id` and `saved_prompt = prompt[len(raw_prompt):]` when found, else `None` and `prompt`. Create `record.Call(model=model, prompt=saved_prompt, prompt_letters=len(saved_prompt), prompt_sha256=hashlib.sha256(saved_prompt.encode("utf-8")).hexdigest(), continues=continues, answer=None, input_tokens=None, output_tokens=None, requests=0)` on the open span. Append `(open.span.span_id, prompt)` to a stage-local `_call_prompts` list.
  - `_call_request() -> None`: increment `open.span.call.requests` when a call exists.
  - `_call_answer(answer: dict | list, reply: dict) -> None`: set `call.answer = answer`; set `call.input_tokens = reply.get("prompt_eval_count")` and `call.output_tokens = reply.get("eval_count")` when those keys are present, else `None`.
  - `mark_public(span: record.Span) -> None`: find the wrapper by `span_id` and set its `private = ""`.
  - At save, before validation: if wrapper `private` is non-empty, copy `call` with `prompt=""`, `prompt_letters=0`, `prompt_sha256=""`; else if `"reason"` is in span attributes and `call` exists, copy with `prompt=""`, `prompt_letters=len(raw_prompt)`, `prompt_sha256=hashlib.sha256(raw_prompt.encode("utf-8")).hexdigest()`.
- `vdlc_shows/topics.py`: wrap the model call in `suggest` in `with trace.span("Choose the stories", private="other articles"):`; wrap the model call in `repeats_last` in `with trace.span("Find repeats", private="other articles"):`. Do not change any return value or fallback.
- `vdlc_shows/short.py`: wrap the model call in `choose` in `with trace.span("Choose the Short's clips") as span:`. After the model answer is validated, call `trace.note(clips=[json.dumps(clip, sort_keys=True) for clip in clips], why=[str(why) for why in whys])` on that span. If the model supplies `why`, keep it only in that attribute; the existing return `(clips, how)` stays unchanged.
- `vdlc_shows/write.py`: in `run`, wrap each `_story` call in `with trace.span("Write a story", private="story has no episode yet") as story_span:`; if `_story` returns a non-empty list of made books, call `trace.mark_public(story_span)`. In `ask`, wrap each try (the `llm.chat_json` call and its `scripts.check`) in `with trace.span("Try the script"):`. Do not change `_story`, `ask` return values or `scripts.check` answers.
- `tests/stand_in.py`: rename the existing answer-selection body to `_answer(prompt: str, model: str) -> dict | list`; add `def chat(prompt: str, model: str, timeout: float | None = None) -> dict:` returning `{"message": {"content": json.dumps(_answer(prompt, model))}, "prompt_eval_count": 1, "eval_count": 1}`. Bind `llm._send = chat` in the stand-in setup and remove any old `llm.chat_json = chat` binding.
- `tests/test_rehearsal.py` and `tests/conftest.py`: if they contain the stand-in binding, change only the monkeypatch target from `llm.chat_json` to `llm._send`; do not alter any test function or assertion.
- Add the tests below to the named test files without changing existing test functions.

**Definition of done:**
- [ ] `tests/test_llm.py`, `test_chat_json_records_the_call`: use existing `service` fixture, set notes and `RUN_URL`, call `llm.chat_json("hello", "m")` inside `trace.stage("find")`; assert the `Ask the model` span has `call.model == "m"`, `call.prompt == "hello"`, `call.answer` equal to the parsed answer, `call.requests == 1`, and token keys are `null` or integers from the reply.
- [ ] `tests/test_llm.py`, `test_chat_json_private_prompt_is_empty`: call `llm.chat_json("secret prompt", "m")` inside `trace.span("private", private="story")`; assert saved `call.prompt == ""`, `call.prompt_letters == 0`, `call.prompt_sha256 == ""`, and `"secret prompt"` is absent from the file.
- [ ] `tests/test_llm.py`, `test_chat_json_continuation_keeps_only_the_remainder`: in one stage call `chat_json("first prompt", "m")` then `chat_json("first prompt plus more", "m")`; assert the second call stores `" plus more"` and `continues` equals the first `Ask the model` span id.
- [ ] `tests/test_llm.py`, `test_chat_json_other_articles_keeps_length_and_fingerprint`: open `trace.span("Other")`, call `trace.note(reason="other articles")`, call `chat_json("other article text", "m")`; assert saved `prompt == ""`, `prompt_letters == len("other article text")`, `prompt_sha256` is its SHA-256, and the span attribute `reason == "other articles"`.
- [ ] `tests/test_llm.py`, `test_chat_json_error_records_type_not_words`: make the service return non-JSON twice; assert `LlmError` is raised, saved span `description == "LlmError"`, and the error message words are absent from the file.
- [ ] `tests/test_llm.py`, `test_chat_json_without_run_notes_makes_no_file`: unset `RUN_NOTES`, call once, assert one service request and no notes file.
- [ ] `tests/test_llm.py`, `test_no_request_header_or_show_setting_is_saved`: after a recorded call, assert the notes text does not contain `Authorization`, `Bearer`, `show.toml`, or the fixture show name.
- [ ] `tests/test_topics.py`, `test_model_call_is_under_a_private_choose_the_stories_span`: copy the setup of `test_suggest_returns_eight_stories_with_fields`, set notes, run `topics.suggest(...)`, and assert an `Ask the model` child under `Choose the stories` has empty `call.prompt`.
- [ ] `tests/test_topics.py`, `test_model_call_is_under_a_private_find_repeats_span`: copy the setup of `test_repeats_last_marks_and_puts_repeats_last`, set notes, run `topics.repeats_last(...)`, and assert the same for `Find repeats`.
- [ ] `tests/test_short.py`, `test_the_model_call_and_clips_are_recorded`: copy the setup of `test_the_models_ranking_is_kept_without_what_is_no_clip`, set notes, run `short.choose(...)`, and assert an `Ask the model` child under `Choose the Short's clips`, and the span attributes `clips` and `why` contain the returned clip JSON and model reasons.
- [ ] `tests/test_write.py`, `test_story_and_try_spans_are_nested`: copy the setup of `test_a_second_try_sees_its_last_answer_and_can_pass`, set notes, run write, and assert one story span contains its try spans and each try span contains its `Ask the model` child.
- [ ] `tests/test_write.py`, `test_failed_story_before_a_passing_one_keeps_both`: copy the setup of `test_a_language_that_fails_is_left_out_and_reported` with two stories, set notes, run write, and assert both story spans and all their try spans remain, with the failed story span still present.
- [ ] `tests/test_write.py`, `test_a_refused_try_keeps_its_answer`: copy the setup of `test_a_second_try_sees_its_last_answer_and_can_pass`, set notes, and assert the first `Ask the model` call has `call.answer` equal to the refused script.
- [ ] `tests/test_trace.py`, `test_private_story_becomes_public_when_marked`: open `span("story", private="story")`, set a `record.Call` with `prompt="x"`, call `trace.mark_public(span)`, exit, and assert saved `call.prompt == "x"`.
- [ ] `tests/test_rehearsal.py` passes with the stand-in now bound to `llm._send`.

**Verify:**
```bash
python -m pytest tests/test_llm.py tests/test_topics.py tests/test_short.py tests/test_write.py tests/test_trace.py tests/test_record.py tests/test_rehearsal.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: OPA (chapter 7): every rule says what it needed and what it found.
<!-- phase: 4 -->
<!-- targets: vdlc_shows/scripts.py, vdlc_shows/trace.py, vdlc_shows/write.py, vdlc_shows/topics.py, vdlc_shows/short.py, tests/test_scripts.py, tests/test_write.py, tests/test_topics.py, tests/test_short.py, tests/test_record.py, tests/test_trace.py -->
<!-- frozen: tests/actions.py, tests/conftest.py, tests/stand_in.py, tests/test_aloud.py, tests/test_book.py, tests/test_check.py, tests/test_episode.py, tests/test_film.py, tests/test_llm.py, tests/test_mail.py, tests/test_numbers.py, tests/test_project.py, tests/test_rehearsal.py, tests/test_report.py, tests/test_settings.py, tests/test_sfx.py, tests/test_tall.py, tests/test_template.py, tests/test_timing.py, tests/test_voice.py, tests/test_words.py, tests/test_workflow.py, tests/test_youtube.py, tests/test_youtube_workflow.py -->

**Goal:** `scripts.rules` returns the six rule records in the fixed order, `check` returns exactly its old `(problems, names)`, and enough-facts, new-news and fits-the-Short rules are recorded at the design’s points.

**Changes:**
- `vdlc_shows/trace.py`: add `record_rule(rule: record.Rule) -> None`; if a span is open, append `rule` to `open.span.rules`; otherwise do nothing. Add `record_rules(rules: list[record.Rule]) -> None` that calls `record_rule` for each.
- `vdlc_shows/scripts.py`: add
  ```python
  def rules(show: Show, script: dict, facts: dict, language: str) -> list[record.Rule]:
  ```
  Return exactly six `record.Rule` objects in this order: `"facts"`, `"shape"`, `"length"`, `"language"`, `"numbers"`, `"the show's own"`. Each `problems` list must be produced by the same existing checks that `check` uses today, with `"numbers"` covering both numbers in texts and numbers on cards. Use the Open questions assumption for `needed`/`found`: descriptive text for `needed`, and the count or text already available for `found`; `passed = not problems`.
  Change `check(show: Show, script: dict, facts: dict, language: str)` to call `rules(...)`, call `trace.record_rules(rule_list)`, and return `([problem for rule in rule_list for problem in rule.problems], existing_names)`, where `existing_names` is computed exactly as before. Do not change the problem wording, order, or `names` content.
- `vdlc_shows/write.py`: where the existing too-little-news condition is evaluated for a story, call `trace.record_rule(record.Rule(name="Enough facts", needed="enough facts", found=<existing count/text>, passed=<existing boolean>, problems=<existing problem list>))`. Do this for the story being written and for each story the model chose.
- `vdlc_shows/topics.py`: where `repeats_last` marks a story that repeats an earlier episode, call `trace.record_rule(record.Rule(name="new news", needed="new news", found=story.get("title", ""), passed=False, problems=["repeats an earlier episode"]))`.
- `vdlc_shows/short.py`: where `choose` refuses a model clip because it is not a clip or does not fit, call `trace.record_rule(record.Rule(name="fits the Short", needed="a clip that fits", found=<clip JSON/text>, passed=False, problems=[<existing refusal text>]))`.
- Add the tests below without changing existing test functions.

**Definition of done:**
- [ ] `tests/test_scripts.py`, `test_rules_are_named_and_in_order`: call `scripts.rules(show, valid("en"), FACTS, "en")`; assert names equal `["facts", "shape", "length", "language", "numbers", "the show's own"]` and each rule has `needed`, `found`, `passed`, `problems`.
- [ ] `tests/test_scripts.py`, `test_check_returns_the_same_answers_and_records_rules`: compute `check` outside and inside `with trace.stage("write"): with trace.span("Try the script"):` for the same valid and invalid scripts; assert the returned `(problems, names)` tuples are equal, and the try span has the six rule records.
- [ ] `tests/test_write.py`, `test_enough_facts_rule_is_recorded`: copy the setup of `test_too_little_news_stops_it`, set notes, run write, and assert a `Rule` named `Enough facts` appears on the story span.
- [ ] `tests/test_topics.py`, `test_new_news_rule_is_recorded_for_a_repeat`: copy the setup of `test_repeats_last_marks_and_puts_repeats_last`, set notes, run `repeats_last`, and assert a `Rule` named `new news` appears under `Find repeats`.
- [ ] `tests/test_short.py`, `test_fits_the_short_rule_is_recorded_for_a_refused_clip`: copy the setup of `test_what_is_no_clip`, set notes, run `short.choose`, and assert a `Rule` named `fits the Short` appears under `Choose the Short's clips`.
- [ ] `tests/test_record.py`, `test_rule_validation`: a valid `Rule` round-trips; `needed=None` raises `ValidationError`; an unknown extra field raises `ValidationError`.
- [ ] `tests/test_trace.py`, `test_record_rule_without_a_span_does_nothing`: call `trace.record_rule(record.Rule(...))` outside any span and assert no exception and no file.

**Verify:**
```bash
python -m pytest tests/test_scripts.py tests/test_write.py tests/test_topics.py tests/test_short.py tests/test_trace.py tests/test_record.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- `__main__.py` wrapping could change existing exit codes; Phase 1’s `test_problem_output_marks_command_error` and existing `test_workflow.py` caught it.
- `report.say`/`report.warning` hooks could recurse through trace warnings; Phase 1’s unwritable-folder test warns exactly once and does not raise.
- Redaction can miss a secret inside nested dicts/lists or prompt answers; Phase 1’s secret test and Phase 3’s key-in-prompt test cover both.
- Strict Pydantic can reject valid-looking values such as `bool` versus `int`; Phase 2’s `test_record.py` and fallback test catch that.
- The stand-in binding is easy to leave on `llm.chat_json`; Phase 3’s `test_rehearsal.py` and `test_llm.py` catch a wrong binding or wrong reply shape.
- `write.py` nesting is the riskiest recording point; Phase 3’s two `test_write.py` tests assert both a passing and a failed-then-passing story.
- Rule order and unchanged `check` answers are easy to drift; Phase 4’s `test_scripts.py` compares the old and recorded paths.

## Open questions
- Assumed command span names are the workflow titles: `find` → “Find the stories”, `pick`/`write` → “Write the script”, `voice` → “Record the voice”, `film`/`short` → “Film the video”, `book` → “Make the script book”.
- Assumed `trace_id` is the first 32 lowercase hex digits of `sha256(RUN_URL)`, with a random 32-hex id only when `RUN_URL` is unset.
- Assumed `span(..., private="...")` uses the non-empty string as the private reason; empty means public. Other-article redaction is marked by `trace.note(reason="other articles")` and saves length, fingerprint and that reason while emptying the prompt.
- Assumed `record.Rule.needed` and `record.Rule.found` values are descriptive rather than semantically fixed; tests assert names, order, `passed` and `problems`.
- Assumed the stand-in binding may live in `tests/stand_in.py`, `tests/test_rehearsal.py` or `tests/conftest.py`; all three are targets in Phase 3, and only the binding line may change in the latter two.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/008-run-trace-piece-1-the-run/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/008-run-trace-piece-1-the-run`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

