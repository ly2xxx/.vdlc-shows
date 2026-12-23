# Build log

## Phase 1: Words and settings

Status: built. Files changed: vdlc_shows/words.py, vdlc_shows/settings.py, tests/fixtures/show/show.toml, tests/fixtures/show/look.py, tests/fixtures/show/stage.py, tests/test_words.py, tests/test_settings.py.

`words` holds everything a script book says around the script, in English and Chinese, and fills in the places in braces. A show can say any of it its own way in `[book.en]` and `[book.zh]` of `show.toml`.

**Checks**

- `python -m pytest tests/test_words.py tests/test_settings.py -v`: 60 passed
- `sdlc_stage.py verify --phase 1`: exit 0

**Deviations**

- The words are the two shows' own, so their books keep their text. The plan has a shorter list of its own, with sounds such as `ha` and `ba-dum`.
- `PLACES` has what the shows' texts use, such as `{voice}`, `{fetched}` and `{source}`. The plan leaves these out and adds places that no text has.
- A word that the book doesn't have, and a place that it can't fill in, are settings problems, as the design says. The plan takes both.
- A sound is found by its word, such as `laugh` in `audience laughs`, as elsewhere in the engine. The plan needs the exact word.
- The fixture keeps `look.MARKER`, which another test uses to tell two shows' modules apart, and gets a paper colour beside it.
