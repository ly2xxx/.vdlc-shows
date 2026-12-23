<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/no-repeats.md#rules-for-every-piece,docs/no-repeats.md#facts-the-plan-must-not-guess,docs/no-repeats.md#piece-1@a80d68e -->
## Summary
The daily find step now reads `about` lines from episodes of the same day and the day before, marks stories that repeat the same event, and moves them after new stories while preserving the show’s arrange rules and all-repeat/failure behavior. Episodes expose a one-line `about` record in `made.json`, `pr.md` and `report.md` so later runs can recognize repeats without publishing article text. Show producers and reviewers see repeat notes on the issue and moved-story lines on the run page.

## Behaviour
1. Given a show, day, topic with source titles and a script with title/logline, when `topics.about(show, day, topic, script)` is called, then it returns one line `<!-- <prefix>-about <day> {"title": ..., "logline": ..., "news": [...]} -->` whose JSON has exactly `"title"`, `"logline"` and `"news"`, where `"news"` is the topic’s source titles normalized to one line each and limited to six, and the line is JSON-encoded like `topics.markdown`’s data comment so title or source titles containing `-->` or `--` cannot end the comment.

2. Given an episode with at least one book, when `write._story` finishes writing `made.json`, then the file has `"about"` equal to the `topics.about` line for the picked day/topic and the first script that passed; given no book, then `"about"` is `""`.

3. Given a `made.json` with `"about"` and a non-empty marker, when `episode.report` writes the pages, then `pr.md` and `report.md` contain that about line after the marker line, and `summary.md` does not contain that about line.

4. Given a `made.json` without `"about"`, when `episode.report` writes the pages, then it succeeds without an about line and without raising.

5. Given a text containing about lines for this show from today, yesterday, the day before, another show, and malformed JSON, when `topics.recent(show, text, day)` is called, then it returns only the today and yesterday lines for this show as `{"day": str, "title": str, "logline": str, "news": list[str]}` dicts in text order, and does not raise for the others.

6. Given the same episode’s about line appears twice in the text, when `topics.recent(show, text, day)` is called, then that episode appears once.

7. Given empty text, when `topics.recent(show, "", day)` is called, then it returns an empty list.

8. Given `topics.repeats_last` is called with no episodes, no stories, or `llm.available()` false, when it runs, then it returns `stories` unchanged and does not call `llm.chat_json`.

9. Given episodes, stories and an available model, when `topics.repeats_last` asks the model, then it calls `llm.chat_json(prompt, show.text_model)` exactly once, the prompt starts with `Find repeats`, states the repeat rules (same event including another outlet or reactions/analysis/review; not a new event about the same club/person/company/product; unclear is not a repeat), and includes the episodes plus each story’s number, title, why, its items’ titles, and a truncated text sample of about 60 words from each item.

10. Given the model returns `{"same": [{"n": <story>, "episode": <episode>}]}` with valid 1-based indices, when `topics.repeats_last` returns, then each matched story has `"repeats"` set to that episode’s title and every other story has no `"repeats"` key.

11. Given the model returns a `"same"` list containing some valid indices and some missing indices or invalid entries, when `topics.repeats_last` returns, then only the valid entries mark stories and invalid entries are ignored.

12. Given the model answer is not an object with a `"same"` list, when `topics.repeats_last` returns, then it returns the original `stories` unchanged.

13. Given the model call raises an error, when `topics.repeats_last` runs, then it emits exactly one warning containing only `type(error).__name__` and not the error’s message, and returns the original `stories` unchanged.

14. Given some but not all stories repeat, when `topics.repeats_last` orders them, then all marked repeats follow the non-repeats in their old relative order, and no non-repeat has a `"repeats"` key.

15. Given non-repeats and a show whose `arrange` moves one to the top or changes the first story, when `topics.repeats_last` orders them, then the non-repeats follow `show.arrange(stories, items, made)` for the first-story rules, any story `arrange` adds that was not in the input is absent, and any input non-repeat `arrange` drops appears after the kept non-repeats and before the repeats.

16. Given all stories repeat, when `topics.repeats_last` returns, then the list keeps the original order, every story has `"repeats"`, a warning is emitted, and the first story remains first.

17. Given a repeat story on a mixed list, when `topics.markdown` writes the issue, then under that story’s title it writes `*The same news as the last episode, <said episode title>, so it is not made today. Reply /pick <n> to make it anyway.*` with the title passed through `said`.

18. Given all stories repeat, when `topics.markdown` writes the issue, then each repeat note says `so it comes after new stories` instead of `so it is not made today`, and story 1 is still present and pickable.

19. Given an issue written with repeat notes, when `topics.read_topics` parses it and `topics.pick` selects a repeat story, then the story is returned as before and `/pick` can make it.

20. Given an item’s article text contains a sentinel and the issue and reports are produced, when `topics.markdown`, `write` and `episode.report` run, then the sentinel is absent from the issue, `pr.md`, `report.md`, and comments/emails built from `report.md`; only story/script titles, loglines and source titles may appear.

21. Given a `--done` text containing an about line for the previous day, when `_find` runs, then after `topics.suggest` it calls `topics.recent(show, earlier, args.date)` and `topics.repeats_last(show, stories, items, done, episodes)`, uses the returned list for `topics.markdown`, and writes one run-page line for each moved story containing that story’s title and the episode’s title.

22. Given the README, when read, then the `find` description mentions repeats and the `made.json` description documents the `"about"` key.

23. Given the existing test suite, when `python -m pytest -q` runs from the repository root offline, then all existing tests pass without changes to their assertions.

## Interfaces

### `vdlc_shows/topics.py`
```python
def about(show: Show, day: dt.date, topic: dict, script: dict) -> str
def recent(show: Show, text: str, day: dt.date) -> list[dict]
def repeats_last(show: Show, stories: list[dict], items: list[dict], made: list[str], episodes: list[dict]) -> list[dict]
def markdown(show: Show, day: dt.date, stories: list[dict], languages: tuple[str, ...]) -> str
def read_topics(show: Show, body: str) -> tuple[dt.date, tuple[str, ...], list[dict]]
def pick(show: Show, body: str, number: int, languages: tuple[str, ...] = (), note: str = "") -> dict
```

- `about` returns the about comment line.
- `recent` returns dicts with keys `"day"`, `"title"`, `"logline"`, `"news"`.
- `repeats_last` returns the story list; a repeat carries `"repeats": str`, no other story carries that key.
- `markdown`, `read_topics` and `pick` keep their existing signatures; `markdown` writes the repeat note and the all-repeat wording, and `read_topics`/`pick` must accept stories carrying `"repeats"`.

### `vdlc_shows/write.py`
```python
def _story(show: Show, picked: dict, root: Path, made: Path) -> int
```

Existing signature. `made.json` gains `"about": str` and keeps its existing keys:
```python
{"episode": str, "day": str, "number": int | None, "marker": str, "books": list[dict], "failed": list[dict], "about": str}
```
`"about"` is `""` when `books` is empty.

### `vdlc_shows/episode.py`
```python
def report(show: Show, made: Path, out_dir: Path, links: dict | None = None, skipped: tuple[str, ...] = ()) -> str
```

Existing signature. `report` reads optional `"about": str` from `made.json`, writes it after the marker in `pr.md` and `report.md`, and never writes it to `summary.md`. A missing `"about"` key is ignored.

### `vdlc_shows/__main__.py`
```python
def _find(args: argparse.Namespace) -> int
```

Existing signature. After `topics.suggest`, `_find` calls `topics.recent(show, earlier, args.date)` and `topics.repeats_last(show, stories, items, done, episodes)`, passes the result to `topics.markdown`, and adds one run-page line per moved story containing its title and the episode’s title.

### `README.md`
Documentation only: add a sentence to the `find` part and document `made.json`’s `"about"` key where that file is described.

## Out of scope
- Skipping stories only because they share a club, company, person, product, sport, feed or subject; the rule is about the same event.
- A longer memory than the previous day and the same day, new settings, or changes to show folders, feeds, names, prompts or workflow files.
- Redesigning `topics.py`, `write.py`, `episode.py` or `__main__.py`, adding show-specific behavior to the engine, or changing the existing script-failure fallback or general `/pick` behavior.
- Publishing article text, secrets or model error messages beyond the allowed error kind, or changing what existing tests assert.
- Adding show-specific names, sports, feeds or companies to the engine.

## Open questions
None
