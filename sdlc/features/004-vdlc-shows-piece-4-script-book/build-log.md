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

## Phase 2: Script book

Status: built. Files changed: vdlc_shows/book.py, requirements.in, requirements.txt, tests/conftest.py, tests/test_book.py.

`book.make` writes an episode's `script.md`, its PDF and `cover.jpg`: a title page, the host, the notes of an adapted set, a page for each segment with its picture, and the fact sheet.

**Checks**

- `python -m pytest tests/test_book.py -v`: 36 passed
- `sdlc_stage.py verify --phase 2`: exit 0

**Deviations**

- The code is one show's own, with the Chinese book of the other put in. Two committed books of the first come out the same, pixel for pixel, on all 20 pages.
- The adaptation page is a table made from the script's `adaptation`: the English line, the Chinese one and why. The plan prints `adapted_from`, which is only a folder's name.
- A source's address comes from the facts' `sources`, in the order of the sections, which is where both shows have it. The plan guessed `source` inside a section, and says so under Open questions.
- All three files are made in memory before the first is written, so there is no temporary folder.
- The tests read what ReportLab is asked to draw instead of a stand-in canvas, so the real PDF is made in each of them. One test uses the real fonts, where they are installed.
- The episode of the tests stands in `test_book.py`, and `conftest.py` has the fonts that every test may use.
- `conftest.py` also takes `REPO`, `REF`, `ISSUE`, `RUN_URL` and `PR` away from every test, for phase 3.
