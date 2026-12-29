# Build log

## Phase 1: The optional under list in show.toml

**Status:** done. **Files changed:** `vdlc_shows/settings.py`, `tests/test_under.py`.

A show may name lines for its new YouTube descriptions in `under`. Without it, or with an empty list, there are none; anything but a list of texts is refused with a problem that names it.

- `sdlc_stage.py verify --feature 010-youtube-the-first-comment-opens-with --phase 1`: exit 0, 55 passed.
- `ruff check .` (0.17.8): no findings.

**Deviations from the plan:** none.

## Phase 2: Under lines in new YouTube descriptions

**Status:** done. **Files changed:** `vdlc_shows/youtube.py`, `tests/test_youtube.py`, `README.md`.

A new description, also a Short's, has the show's `under` lines right before its sources. Without `under` it is the same as before.

- `sdlc_stage.py verify --feature 010-youtube-the-first-comment-opens-with --phase 2`: exit 0, 50 passed.
- `ruff check .` (0.17.8): no findings.

**Deviations from the plan:**

- The heading `Sources:` is written by `description`, not by `sources(facts)`, so the tests use the file's real `FACTS` in place of a patched `sources`.
- The tests ask with `--comment /publish`, as the file's `post` takes it.
- Each line goes through `_plain`, as all other text of a description does, because YouTube refuses `<` and `>`.
- The loop that takes sources away now ends when none is left. With very long `under` lines it would have run for ever.
- One more test: the sources make room for the lines.
