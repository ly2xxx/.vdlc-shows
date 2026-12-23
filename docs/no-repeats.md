# No repeats

A show's daily run makes story 1 of its list. The exact match or article of an earlier episode is already left off that list, but the same news can come back in another article: a second report of the same launch, or reactions to yesterday's match. After this, a story that tells the last episode's news again goes to the end of the list, so the daily run makes the next one. It stays on the list, marked, for anyone who wants to `/pick` it.
It is built in 1 piece, one SDLC feature, in the engine only. The shows get it when they point at the new engine commit.

## Rules for every piece

- **What counts as a repeat**: the same event told again, also by another outlet, or only reactions to it, analysis or a review of it. A new event about the same club, person, company or product is not a repeat. When it is unclear, it is not a repeat.
- **How far back**: episodes of the day before and of the same day. An older one never counts.
- **A run always has a story**: nothing here stops a run or empties the list. When the model is missing, fails or answers nonsense, the list stays as it was. When every story is a repeat, the order stays as it was, with a warning, and story 1 is made.
- **Only the daily order changes**: `/pick` makes any story on the list, a repeat too. The move to the next story when a script fails (`write.run`, up to story 3) stays as it is.
- **No show in the engine**: no name, sport, feed or company of a real show in `vdlc_shows/`. No file of a show changes and no show needs a new function.
- **Extend, don't redesign**: `topics.py`, `write.py`, `episode.py`, `__main__.py`. The workflow files don't change. `topics.suggest(show, items, made)` keeps its three arguments, because the tests' stand-in replaces it.
- **Article text never leaves the run**: it goes to the model, never into an issue, a pull request or a comment. `topics.without_text` and the item's `"title"` are what may be published.
- **Secrets**: a warning about the model gives only the kind of error (`type(error).__name__`), never its words.
- **Tests**: pytest, offline, in the existing `tests/test_<module>.py`, with the invented show of `tests/fixtures/show`. Never change what an existing test asserts.
- **Never in scope**: skipping the same club, company or subject, a longer memory, new settings, changes to the shows.

## Facts the plan must not guess

Read from the code on 2026-12-23. Use these exactly.

- `.github/workflows/vdlc-github-show.yml`, step "List the stories already made", writes to `out/done.txt` the whole text of the show's earlier pull requests, newest first, and of the engine's comments that hold `<!-- <prefix>-story `. `find` gets it with `--done`. A new hidden comment in both texts reaches `find` without any change there. The same episode is then usually in it twice.
- `vdlc_shows/__main__.py`, `_find`: `earlier` is that text, `done = topics.made(show, earlier)`, `items = sources.items(done)`, `stories = topics.suggest(show, items, done)`, then `topics.markdown(show, args.date, stories, languages)`. `args.date` is a `datetime.date`, today in UTC without `--date`.
- A story is `{"items": [numbers from 1 into items], "title", "why", "angle", "hook", "joke", "sources": [its items without "text"]}`. An item has `"title"` and `"text"`, a list of paragraphs. `tests/test_topics.py` pins these exact keys for a story that is not a repeat.
- `sources.arrange(stories, items, made)` gives the show's final order, and may add stories from the other items, drop some, and move another one to the top. Its rules for the first story (one show never starts with some sports, the other changes subject after an episode about AI) must hold after the repeats have moved too.
- `llm.chat_json(prompt, model) -> dict | list` raises on any failure; `llm.available()` says whether there is a key. Topics use `show.text_model`. Tests replace both with `monkeypatch`, called with two positional arguments.
- `topics.markdown` writes its data comment with `json.dumps(..., ensure_ascii=False, separators=(",", ":"))` and `.replace('--', '-' + chr(92) + 'u002d')`, because `--` would end the comment. `topics.read_topics` reads it with `rf"<!-- {show.prefix}-topics ({DAY}) (.*) -->"`.
- `vdlc_shows/write.py`, `_story`: `picked` is `{"episode", "day", "number", "languages", "topic"}`; `source` is the first script that passed, with `"title"` and `"logline"`; `made.json` is `{"episode", "day", "number", "marker", "books", "failed"}`.
- `vdlc_shows/episode.py`, `report`: `marker` is the last line of `pr.md` and of `report.md`; `summary.md` has none. `said(text)` makes outside text safe to show on GitHub. `mail.py` leaves every `<!-- ... -->` out of an email. `episode.py` doesn't import `topics.py`.
- `vdlc_shows/report.py`: `warning(title, text)` for every warning; `say(text)` adds a line to the run's page.
- `tests/stand_in.py` replaces `llm.chat_json` in the rehearsal: a prompt that starts with `Pick stories` gets stories, every other prompt a script. `tests/stand_in_gh.py` stands in for `gh`, with the earlier pull requests' text.
- The pipeline installs `requirements.txt` and pytest, and runs `python -m pytest -q` from the root.

## Done

**Piece 1** (`006-no-repeats-piece-1-the-next`):

- `topics.py`: `about(show, day, topic, script)` writes the hidden line `<!-- <prefix>-about <day> {"title", "logline", "news"} -->`; `recent(show, text, day)` reads back those of the day and the day before; `repeats_last(show, stories, items, made, episodes)` asks the model with the prompt `REPEATS` and puts repeats last, each with `"repeats"`, the episode's title. `_data` writes JSON for any hidden comment.
- `made.json` has `"about"`. `pr.md` and `report.md` end with it.
- `find` says on the run's page which stories moved. The issue says under a repeat why it waits.
- A show's `arrange` is called a second time, without the repeats, on a day that has some.
- Episodes made by an older engine have no such line, so nothing is compared with them.

## Piece 1: The next story when the news repeats

The daily run makes the first story whose news the last episode didn't tell.

- **What an episode was about.** `topics.about(show, day, topic, script) -> str` gives one line, `<!-- <prefix>-about <day> {"title": ..., "logline": ..., "news": [...]} -->`: the script's title and logline, and the title of each source of the topic, at most 6, each on one line. It is written as data the way `markdown` writes its own, so no text can end the comment. `write` puts it in `made.json` as `"about"`, `""` without a book. `episode.report` writes it after the marker in `pr.md` and `report.md`, never in `summary.md`; a `made.json` without it still works.
- **The last episodes.** `topics.recent(show, text, day) -> list[dict]` gives `{"day", "title", "logline", "news"}` of each `about` line dated `day` or the day before, each once, in the text's order. Another show's lines, other days and damaged data are left out without an error.
- **The question.** `topics.repeats_last(show, stories, items, made, episodes) -> list[dict]` gives the list with the repeats last. Without episodes, stories or `llm.available()` it gives `stories` back and asks nothing. Otherwise it asks `show.text_model` once, in the engine's own prompt, which says what counts as a repeat (see the rules) and starts with "Find repeats". It gives the model the episodes and, for each story, its number, title, why, its items' titles and about 60 words of each item's text. The answer is `{"same": [{"n": <story>, "episode": <episode>}]}`, both from 1. Numbers that don't exist and other shapes are ignored. When the call fails there is one warning and the list stays.
- **The order.** A repeat gets `"repeats": <the episode's title>`; no other story has that key. The others go through the show's `arrange` again, for its rules about the first story; stories it adds that weren't on the list are left out, and any it drops come after the rest. The repeats follow, in their old order. All repeats: the old order, marked, and a warning.
- **On the issue.** `markdown` writes under a repeat's title: `*The same news as the last episode, <title>, so it is not made today. Reply /pick <n> to make it anyway.*` The title goes through `said`. When every story is a repeat, it says `so it comes after new stories` instead of `so it is not made today`. `read_topics` and `pick` give the story back as before.
- **In the run.** `_find` calls `recent` and `repeats_last` after `suggest`, and adds one line to the run's page for each story that moved: its title and the episode's.
- **README**: a sentence in the part about `find`, and `made.json`'s new key where that file is described.
- **Tests**: `test_topics.py`: `about` and `recent` give back what was written, with `-->` and `--` in a title, today and yesterday but not the day before that, twice in the text but once in the answer, another show and damaged data; the order with one repeat first, with all, with none, with nonsense and a failing model (the error's words not shown), nothing asked without episodes; a show whose `arrange` moves a story up still has its way, and what it adds stays out; the note on the issue and the way back through `pick`; `find` as a command with a `--done` file. `test_write.py`: `made.json` has the line. `test_episode.py`: both pages have it, the summary has not, and an old `made.json` works. `test_rehearsal.py`: a daily run after an episode with the same news makes the next story, with `stand_in.py` answering the question and `stand_in_gh.py` giving the earlier episode's text.
