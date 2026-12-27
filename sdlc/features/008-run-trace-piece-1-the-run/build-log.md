# Build log

## Phase 1: OpenTelemetry (chapter 8): a span for every step.

Status: done.

Files: `vdlc_shows/trace.py`, `vdlc_shows/report.py`, `vdlc_shows/__main__.py`, `README.md`, `tests/test_trace.py`.

`trace.py` keeps a span, in the shape of OpenTelemetry, for each step of the seven commands that make an episode, and saves them in `RUN_NOTES` at each start and end. `report.py` tells it what is said and warned, and still imports nothing of the engine.

- `python -m pytest tests/test_trace.py tests/test_project.py -v`: 20 passed.

Deviations:

- The exit code alone decides whether a command failed, as the design says. The plan would also mark a command that named a `problem` and then succeeded, which `write` does when a first story fails and a later one passes.
- `pick` is "Read the pick" and `short` is "Film the Short", so that two steps of one stage can be told apart.
- Without `RUN_URL` the trace id is made from the folder of the notes, not at random, so that commands run by hand still belong together.
- `private` is a field of the saved span: it is the reason the design asks for.
- `trace.failed(why)` and `trace.ended(code)` are two small functions more, for a step that went wrong without an error being raised.
- The spans of `write` are in phase 3, where the plan has that file.

## Phase 2: Pydantic (chapter 2): the shape of the record.

Status: done.

Files: `vdlc_shows/record.py`, `vdlc_shows/trace.py`, `requirements.in`, `requirements.txt`, `tests/test_record.py`, `tests/test_trace.py`.

`record.py` has the models `Event`, `Call`, `Rule`, `Span` and `Notes`, which refuse a field that is missing, unknown or of another kind. `trace.py` makes them and checks each span again when it saves; one that doesn't fit is saved with its name, ids, times and status alone, and a warning names the field.

- `python -m pytest tests/test_record.py tests/test_trace.py tests/test_project.py -v`: 34 passed.

Deviations:

- Times are `AwareDatetime`, not text, so a text that is no time is refused and piece 2 can compare them. In the file they look the same.
- What a bare span leaves out has a default in `Span`, so that a file with such a span can be read again.
- `Span` has the field `private` itself, so no wrapper around it is needed. `Call.answer` may also be text: the model's words when they were not the JSON that was asked for.
- `Call.prompt_letters` and `prompt_sha256` are always those of the whole question.
