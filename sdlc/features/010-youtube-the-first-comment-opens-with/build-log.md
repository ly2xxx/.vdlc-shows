# Build log

## Phase 1: The optional under list in show.toml

**Status:** done. **Files changed:** `vdlc_shows/settings.py`, `tests/test_under.py`.

A show may name lines for its new YouTube descriptions in `under`. Without it, or with an empty list, there are none; anything but a list of texts is refused with a problem that names it.

- `sdlc_stage.py verify --feature 010-youtube-the-first-comment-opens-with --phase 1`: exit 0, 55 passed.
- `ruff check .` (0.17.8): no findings.

**Deviations from the plan:** none.
