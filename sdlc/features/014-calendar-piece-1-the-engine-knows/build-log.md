# Build log

## Phase 1: The calendar day in write

Status: built.
Files changed: `vdlc_shows/write.py`, `tests/test_write.py`.

`collect` puts `"day"` in the fact sheet, `"fetched"` plus four hours, and `_story` writes the same day into every script that passed the checks, over whatever the model wrote.

Commands and results:

- `python -m pytest tests/test_write.py`: 57 passed.
- `ruff check .`: All checks passed.

Deviations from the plan: none.
