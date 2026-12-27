# Build log

## Phase 1: RAG (chapter 6): the fact behind every line.

Status: done.

Files: `vdlc_shows/sourced.py`, `vdlc_shows/record.py`, `vdlc_shows/trace.py`, `vdlc_shows/write.py`, `README.md`, `tests/test_sourced.py`, `tests/test_write.py`, `tests/test_record.py`.

`sourced.py` numbers the facts, asks the model which of them stand behind each line about the news, and keeps only what exists. `write` asks this once for each finished set, and only when notes are saved; the set itself is never changed or refused.

- `python -m pytest tests/test_sourced.py tests/test_write.py tests/test_record.py -v`: 78 passed.

Deviations:

- The question has a span of its own, "Name the facts", inside the story's span, and the evidence and its two rules are there and not on "Try 1". So the time and tokens of the question are its own, and a failed question doesn't make a passed try look failed. The test keeps the plan's name.
- `sourced.evidence` records the evidence and the two rules itself, on the step that is open, so `trace.record_evidence` is not needed.
- `sourced.evidence` also catches its own failures, whatever they are, with one warning. So `write` has no second net around it.
- `trace.saving()` says whether this command really saves, not whether `RUN_NOTES` is set: when the folder can't be written, nothing extra is asked either.
- `sourced.prompt(script, facts)` and `_evidence(answer, script, facts)` are functions of their own, so that what is asked and what is believed can be read and tested apart.

