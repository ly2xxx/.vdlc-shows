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
