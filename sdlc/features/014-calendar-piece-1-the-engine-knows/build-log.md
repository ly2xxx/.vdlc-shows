# Build log

## Phase 1: The calendar day in write

Status: built.
Files changed: `vdlc_shows/write.py`, `tests/test_write.py`.

`collect` puts `"day"` in the fact sheet, `"fetched"` plus four hours, and `_story` writes the same day into every script that passed the checks, over whatever the model wrote.

Commands and results:

- `python -m pytest tests/test_write.py`: 57 passed.
- `ruff check .`: All checks passed.

Deviations from the plan: none.

## Phase 2: Calendar count and place in the shape

Status: built.
Files changed: `vdlc_shows/scripts.py`, `tests/test_scripts.py`, `tests/fixtures/show/checks.py`.

`_shape` refuses a second calendar and one outside the last segment but one, each with the design's words. A calendar that is missing is no problem.

Commands and results:

- `python -m pytest tests/test_scripts.py`: 74 passed.
- `ruff check .`: All checks passed.

Deviations from the plan, and why each stands:

- The fixture declares `"calendar": {"good": 30, "avoid": 30}`, as every other card is declared, not `{"width": 60}`. The engine already checks each field of a card against such a length, so `_card_limit` and the addition to `_card` are not needed and are left out. The long-text test uses 31 letters.
- The helper is called `calendars`, without an underscore, because `short.py` uses it in phase 3.
- A calendar in the last segment is tested as out of place too, and an invented number on the page as refused.

## Phase 3: The Short never plays the calendar

Status: built.
Files changed: `vdlc_shows/short.py`, `tests/test_short.py`.

`problem` refuses a clip of the calendar, and the model's clips, the fixed rule and a list by hand all go through it, so none of them plays it. The prompt leaves that part out and keeps the other numbers, `cut` hands the card on as `calendar`, and the closing screen lasts 4 seconds.

Commands and results:

- `python -m pytest tests/test_short.py`: 56 passed.
- `ruff check .`: All checks passed.

Deviations from the plan, and why each stands:

- No `_calendar_part` and no filters in `by_rule`, `choose` and `cut`: they already drop every clip for which `problem` has an answer, and `scripts.calendars` finds the page.
