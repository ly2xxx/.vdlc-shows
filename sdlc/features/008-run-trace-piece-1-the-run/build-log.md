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
