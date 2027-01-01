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

## Phase 4: The calendar page and closing screen

Status: built.
Files changed: `vdlc_shows/tall.py`, `tests/test_tall.py`, `README.md`, `docs/vdlc-shows.md`.

On the closing screen of a Short with a calendar, the question stands on top, the page with the date below it, and under that where the full show is. A show can draw its own `page`. Without a calendar nothing changes.

Commands and results:

- `python -m pytest tests/test_tall.py`: 16 passed.
- The 31 test files of `tests/`, in parallel: all passed.
- `ruff check .`: All checks passed.
- Looked at the closing screens of both studio shows with their own pages.

Deviations from the plan, and why each stands:

- The page is pasted in the middle, 100 from the left, not at 0: it is 880 wide and the picture 1080.
- The question is drawn in the band by `frame`, where the show's name is without a calendar. `_question` stays as it is.
- The header is 76 high with an ink line around it, so its colour is tested at (20, 40), not at (0, 0), which is a clear corner.
- `advice(d, card, box)` draws the two labels and texts, so that a show with its own page can use it.
- The 30-letter test also compares the drawn pixels: a box inside the page does not prove that the letters are.
