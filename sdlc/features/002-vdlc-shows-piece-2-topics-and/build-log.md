# Build log

## Phase 1: Numbers and timing

Status: built. Files changed: vdlc_shows/numbers.py, vdlc_shows/timing.py, tests/test_numbers.py, tests/test_timing.py.

`numbers` reads every amount in figures, English words and Chinese numerals, and `invented` gives those the facts don't have. `timing` estimates how long a set runs in either language.

**Checks**

- `python -m pytest tests/test_numbers.py tests/test_timing.py -v`: 77 passed
- `sdlc_stage.py verify --phase 1`: exit 0

**Deviations**

- The code is the two shows' own, put together, and their test tables came with it. On all 1,797 texts of the committed episodes it reads the same numbers as they do.
- `clock` cuts the part of a second, as both shows do, where the plan rounds it.
- Chinese or English is told from each line's own characters, not from the script's `lang`, so a mixed line is timed right.
- `timeline(script)` is there too: the later pieces need each line's start.

## Phase 2: Settings, topics, find and pick

Status: built. Files changed: vdlc_shows/settings.py, vdlc_shows/topics.py, vdlc_shows/__main__.py, tests/fixtures/show/sources.py, tests/fixtures/show/prompts.py, tests/test_settings.py, tests/test_topics.py.

`find` lists the day's stories as an issue, with or without the model, and `pick` takes one from it by a comment or by a number.

**Checks**

- `python -m pytest tests/test_settings.py tests/test_topics.py -v`: 68 passed
- `sdlc_stage.py verify --phase 2`: exit 0

**Deviations**

- Any error of the model's service falls back to the show's own list, a network error too, and prints one warning with only the kind of error. A mistake in the show's own prompt isn't hidden that way: it stops the run.
- `--` inside the data is written as an escape that JSON reads back, so a title keeps its dashes. The plan replaces them.
- The invented show's `arrange` gives its own order when the model gave nothing, as real shows do, and its `mark` gives only what stands in the marker, as the design says.
- An unknown word for `--language` gives a warning and the default: a wrong setting never stops a show. `languages` are tuples, as in `Show`.
- An issue that was edited by hand can't bring an article's text into a pick: `pick` leaves out every `text`.

## Phase 3: Scripts and extended check

Status: built. Files changed: vdlc_shows/scripts.py, vdlc_shows/check.py, vdlc_shows/__main__.py, tests/fixtures/show/checks.py, tests/test_scripts.py, tests/test_check.py.

`scripts.check` holds a script to its facts, its shape, its length, its language and the show's own rules, and `check --episode` does the same for a script that a person changed.

**Checks**

- `python -m pytest tests/test_scripts.py tests/test_check.py -v`: 62 passed
- `sdlc_stage.py verify --phase 3`: exit 0

**Deviations**

- The names to read are texts, as the design says (`Om`, or `斯特拉瓦 = Strava`), where the plan has objects.
- A Chinese script must have its `names`, and one with `adapted_from` its `adaptation`, as the design says. The plan makes both optional.
- The show's `problems` is called only when the shape is right, so that it can count on it. An error inside it is not turned into a problem for the model, which couldn't fix it.
- The day after a section's title counts only as its year: the 21 of `(2026-12-21)` is not a fact.
- `check.run` takes the episode's folder as a second argument, and an episode that can't be read is a row.
