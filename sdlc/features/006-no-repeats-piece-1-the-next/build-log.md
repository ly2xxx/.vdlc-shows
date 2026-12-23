# Build log

## Phase 1: About lines and episode pages

Status: done. Files: `vdlc_shows/topics.py`, `vdlc_shows/write.py`, `vdlc_shows/episode.py`, `tests/test_topics.py`, `tests/test_write.py`, `tests/test_episode.py`.

An episode now notes what it told, in one hidden line: `write` keeps it in `made.json`, and the pull request and the comment on the issue carry it after the marker. `topics.recent` reads the lines of the day and the day before back from that text.

- `python -m pytest tests/test_topics.py tests/test_write.py tests/test_episode.py -v`: 121 passed.
- `ruff check .`: all checks passed.

Deviations:

- `about` and `markdown` share `_data`, which writes JSON for a hidden comment, so that the escaping stands in one place.
- Tests beyond the plan: Windows line ends, a later day, five kinds of damaged data, and that the story marker is still read beside the new line.

## Phase 2: Repeat detection, ordering and issue notes

Status: done. Files: `vdlc_shows/topics.py`, `tests/test_topics.py`.

`topics.repeats_last` asks the model once which of the day's stories tell a recent episode's news again, marks them and puts them last. The show's `arrange` orders the others again. `markdown` says under a repeat why it waits and how to make it anyway.

- `python -m pytest tests/test_topics.py -v`: 70 passed.
- `ruff check .`: all checks passed.

Deviations:

- The plan writes `show.arrange`; the function is in the show's `sources.py`, so the code calls `show.module("sources").arrange`, as `suggest` does.
- The prompt is the text `REPEATS` beside the other constants, filled in by `_repeat_prompt(stories, items, episodes)`. It says the rules in full sentences, with examples of what is and isn't the same news.
- `_sample` is a line inside `_repeat_prompt`: an item's text is always a list of paragraphs.
- The two warnings are full sentences. The one about the model still gives only the kind of error.
- Known limit: when the model fails to choose the day's stories but answers this question a moment later, the list is the show's own fallback, which may hold only one story that its rules allow first. If that one is a repeat, another opens the list.

## Phase 3: Find, run page, README and rehearsal

Status: done. Files: `vdlc_shows/__main__.py`, `README.md`, `tests/test_topics.py`, `tests/test_rehearsal.py`, `tests/stand_in.py`, `tests/stand_in_gh.py`.

`find` reads what the last episodes told, moves today's repeats behind the new stories, and says on the run's page which ones moved. The rehearsal runs the whole workflow on a day after an episode with the first story's news: it makes the second story, and leaves its own line for the next day.

- `python -m pytest tests/test_topics.py tests/test_rehearsal.py -v`: 89 passed.
- `grep -q 'repeats' README.md` and `grep -q 'about' README.md`: both succeed.
- `ruff check .`: all checks passed.

Deviations:

- The earlier episode in `stand_in_gh.py` has today's date, not 2026-12-21: the rehearsal's `find` runs on the real day, and an older episode would rightly be ignored.
- `_find` finds what moved by comparing the titles before and after, not the objects' ids.
- `_find` imports `said` itself, as each command imports what it needs.
- Can't be tested here: how well the real model tells a repeat from new news. The tests use a stand-in. The first real answer comes with the first run after an episode made by this version.
