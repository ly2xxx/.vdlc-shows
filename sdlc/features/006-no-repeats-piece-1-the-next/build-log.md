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
