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

## Phase 3: The first comment opens with the end-card question

**Status:** done. **Files changed:** `vdlc_shows/youtube.py`, `tests/test_youtube.py`, `README.md`.

The first comment is now the question of the end card, a blank line, and the `Sources:` block with its heading. The show's `under` lines are not in it.

- `sdlc_stage.py verify --feature 010-youtube-the-first-comment-opens-with --phase 3 --full`: exit 0. All three Verify blocks passed, and the whole suite: 849 passed.
- `ruff check .` (0.17.8): no findings.

**Deviations from the plan:**

- The question is the first two lines of the script's `end_card`, as in the description. There is no `question` in a script; the plan says to use the real key.
- The old comment is asserted in `test_it_is_private_until_someone_asks_and_never_there_twice`, not where the plan guessed. That one line is updated, as the intent asks, and still compares the whole comment. Nothing else in that test changed.
- A Short that is made public gets its comment from the same call, so its comment opens with the question too.
- An episode without a source still gets no comment, as before.
- The README's row for `/publish public` no longer says that the comment holds only the sources.
