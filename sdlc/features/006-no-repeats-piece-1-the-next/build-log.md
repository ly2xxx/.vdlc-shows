# Build log

## Phase 1: About lines and episode pages

Status: done. Files: `vdlc_shows/topics.py`, `vdlc_shows/write.py`, `vdlc_shows/episode.py`, `tests/test_topics.py`, `tests/test_write.py`, `tests/test_episode.py`.

An episode now notes what it told, in one hidden line: `write` keeps it in `made.json`, and the pull request and the comment on the issue carry it after the marker. `topics.recent` reads the lines of the day and the day before back from that text.

- `python -m pytest tests/test_topics.py tests/test_write.py tests/test_episode.py -v`: 121 passed.
- `ruff check .`: all checks passed.

Deviations:

- `about` and `markdown` share `_data`, which writes JSON for a hidden comment, so that the escaping stands in one place.
- Tests beyond the plan: Windows line ends, a later day, five kinds of damaged data, and that the story marker is still read beside the new line.
