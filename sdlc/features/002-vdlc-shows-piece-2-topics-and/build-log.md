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

## Phase 4: Write, README and project checks

Status: built. Files changed: vdlc_shows/write.py, vdlc_shows/__main__.py, README.md, tests/test_write.py, tests/test_project.py.

`write` makes the script of a picked story in each of its languages, up to three tries each, and `made.json` says what there is and what failed.

**Checks**

- `python -m pytest tests/test_write.py tests/test_project.py -v`: 37 passed
- `sdlc_stage.py verify --phase 4`: exit 0

**Deviations**

- A refused try goes back with its problems and the last answer, added by the engine below the show's own prompt. The plan puts the problems into the facts, where a show's prompt might not show them.
- The wait after a failed service is 20 seconds, then 40, as in both shows, and there is none after the last try.
- The pitch stands directly under `story` in the facts, as both shows have it, with `fetched` to the minute.
- One free name is found for all languages together, so `<episode>-2` and `<episode>-2-zh` belong to each other.
- The marker's warning has the show's name as its title. A marker that could break out of its comment counts as empty.
- The README names a show's files, the commands and the settings, not the engine's own modules.
