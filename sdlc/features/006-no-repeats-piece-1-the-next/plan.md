<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/no-repeats.md#rules-for-every-piece,docs/no-repeats.md#facts-the-plan-must-not-guess,docs/no-repeats.md#piece-1@c780ae8 -->
## Approach
Add one hidden `about` comment per episode and parse recent ones, then ask the model once to mark same-event repeats and reorder them behind new stories while preserving the show’s `arrange` rules, then wire that result into `find`, the issue note and the run page. The work stays inside `topics.py`, `write.py`, `episode.py`, `__main__.py`, the existing pytest files and the README; no show file, workflow or dependency changes.

## Coverage
| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| The daily story list treats a story as a repeat only when the same event was told again, including by another outlet or through reactions, analysis or a review; a new event about the same club, person, company or product is not a repeat, and unclear cases are not repeats. | 8, 9, 10, 11, 12, 13 | 2 |
| Only episodes from the same day or the day before are considered; older episodes, other shows and damaged data are ignored without error, and the same episode appearing more than once is considered once. | 5, 6, 7 | 1 |
| The order puts repeats after non-repeats, re-applies the show’s first-story arrangement rules for non-repeats, leaves out stories that arrangement adds, keeps stories it drops after the rest, and when all stories repeat preserves the old order, marks them, warns, and makes story 1. | 8, 14, 15, 16 | 2 |
| The issue marks each repeat with the approved note, `/pick` still makes a repeat, the all-repeat wording says it comes after new stories, and a missing, failing or nonsensical model leaves the list as it was without stopping the run. | 8, 12, 13, 17, 18, 19 | 2 |
| `made.json`, `pr.md` and `report.md` carry the episode’s about line while `summary.md` does not, an old `made.json` still works, the run page notes each story moved as a repeat, and article text stays out of issues, pull requests and comments. | 1, 2, 3, 4, 20, 21 | 1, 3 |
| The existing tests still pass. | 23 | 1, 2, 3 |

## Phase 1: About lines and episode pages
<!-- phase: 1 -->
<!-- targets: vdlc_shows/topics.py, vdlc_shows/write.py, vdlc_shows/episode.py, tests/test_topics.py, tests/test_write.py, tests/test_episode.py -->
<!-- frozen: tests/test_rehearsal.py, tests/stand_in.py, tests/stand_in_gh.py, tests/fixtures/show/**, vdlc_shows/__main__.py, README.md, requirements.txt -->

**Goal:** An episode writes one hidden about line into `made.json`, and the pull request and report show it while the summary and old made data do not break.

**Changes:**
- `vdlc_shows/topics.py`: add `def about(show: Show, day: dt.date, topic: dict, script: dict) -> str`.
  - Build `news = [_text(source.get("title", "")) for source in (topic.get("sources") or [])[:6]]`; do not read `source["text"]`.
  - Build `payload = {"title": _text(script.get("title", "")), "logline": _text(script.get("logline", "")), "news": news}`.
  - Encode with `json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("--", "-\\u002d")`.
  - Return exactly `f"<!-- {show.prefix}-about {day.isoformat()} {data} -->"`.
- `vdlc_shows/topics.py`: add `def recent(show: Show, text: str, day: dt.date) -> list[dict]`.
  - Use a regex for `<!-- <escaped show.prefix>-about (YYYY-MM-DD) (.*?) -->`, with `re.escape(show.prefix)` and a lazy JSON group.
  - Keep only `dt.date.fromisoformat(found_day)` equal to `day` or `day - dt.timedelta(days=1)`.
  - Parse JSON; ignore anything that is not a dict with string `"title"`, string `"logline"` and a list of strings `"news"`.
  - Deduplicate by the exact matched comment line, in first-seen text order.
  - Return `{"day": when.isoformat(), "title": _text(title), "logline": _text(logline), "news": [_text(one) for one in news]}` dicts only.
  - Empty text returns `[]`; another show, older days and damaged lines are skipped without raising.
- `vdlc_shows/write.py`: add `from . import topics` and `import datetime as dt` if absent. In `_story`, when the first passing script `source` is known, compute `about = ""` if there is no book, otherwise `topics.about(show, dt.date.fromisoformat(str(picked["day"])), picked["topic"], source)`. Add `"about": about` as the last key of the dict passed to `_save` for `made.json`; keep `"episode"`, `"day"`, `"number"`, `"marker"`, `"books"`, `"failed"` unchanged.
- `vdlc_shows/episode.py`: in `report`, after `data = _load(made)`, read `about = data.get("about", "")` and coerce non-strings to `""`. When composing `pr.md` and `report.md`, append `about` as a new final line when it is truthy; this puts it after the old marker line. Do not append it to `summary.md`. A missing `"about"` key must behave exactly like `""`.

**Definition of done:**
- [ ] `tests/test_topics.py`, test `test_about_writes_an_escaped_data_line`: call `about` with a script title/logline and six source titles containing `-->` and `--`; assert the returned line starts `<!-- test-night-about <day> ` and ends ` -->`, parse the JSON, assert keys exactly `["title", "logline", "news"]`, assert `news` has six one-line titles, and assert the raw comment has no unescaped `--` in its JSON.
- [ ] `tests/test_topics.py`, test `test_recent_keeps_today_and_yesterday_once_and_ignores_others`: write today’s about line twice, yesterday’s once, the day-before once, another show’s line, and one malformed JSON line; assert `recent` returns today then yesterday, today once, no other show, no older day, and does not raise. Also assert `recent(show, "", day) == []`.
- [ ] `tests/test_topics.py`, test `test_about_uses_titles_not_source_text`: include a source `{"title": "Safe", "text": ["SECRET ARTICLE TEXT"]}`; assert the about line contains `Safe` and not `SECRET ARTICLE TEXT`.
- [ ] `tests/test_write.py`, test `test_made_json_has_about`: reuse the existing `desk`/picked pattern from `test_write_makes_a_book_in_each_language`; read `made.json` with `json.loads`; assert `"about"` starts with `<!-- test-night-about` and contains the picked source titles, and that all old keys are still present.
- [ ] `tests/test_write.py`, test `test_made_json_about_is_empty_without_a_book`: run the existing no-book path; assert `made.json["about"] == ""` and the old no-book assertions still hold.
- [ ] `tests/test_episode.py`, test `test_episode_pages_have_about_but_summary_does_not`: use the `made` fixture’s `write(about="<!-- test-night-about 2026-12-21 {\"title\":\"T\",\"logline\":\"L\",\"news\":[\"N\"]} -->")`; call the `report` fixture’s `run`; assert the exact line is in `pr.md` and `report.md`, and absent from `summary.md`. `tmp_path` owns all files; `monkeypatch` restores any patched environment.
- [ ] `tests/test_episode.py`, test `test_old_made_without_about_still_reports`: load the made JSON, `pop("about", None)`, write it back, call `report()`; assert it succeeds and no `test-night-about` line appears.

**Verify:**
```bash
python -m pytest tests/test_topics.py tests/test_write.py tests/test_episode.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Repeat detection, ordering and issue notes
<!-- phase: 2 -->
<!-- targets: vdlc_shows/topics.py, tests/test_topics.py -->
<!-- frozen: vdlc_shows/write.py, vdlc_shows/episode.py, vdlc_shows/__main__.py, tests/test_write.py, tests/test_episode.py, tests/test_rehearsal.py, tests/stand_in.py, tests/stand_in_gh.py, README.md, requirements.txt -->

**Goal:** `repeats_last` marks same-event repeats, moves them behind non-repeats while preserving `arrange` rules, and `markdown` writes the approved repeat notes that `/pick` can still select.

**Changes:**
- `vdlc_shows/topics.py`: add imports `from . import llm`, `from .episode import said`, and `from .report import warning` if absent.
- `vdlc_shows/topics.py`: add private `_sample(item: dict) -> str` returning `" ".join(" ".join(str(part) for part in (item.get("text", []) if isinstance(item.get("text", []), list) else [item.get("text", "")])).split()[:60])`.
- `vdlc_shows/topics.py`: add private `_repeat_prompt(show: Show, stories: list[dict], items: list[dict], episodes: list[dict]) -> str`.
  - Start with `"Find repeats\n"`.
  - State the rules verbatim: same event including another outlet or reactions/analysis/review; not a new event about the same club/person/company/product; unclear is not a repeat.
  - Include episodes as JSON with `day`, `title`, `logline`, `news`.
  - Include one JSON object per story: `{"n": 1-based number, "title": story title, "why": story why, "items": [{"title": item title, "sample": _sample(item)} for each 1-based item number in story["items"] that exists]}`.
  - End with the exact answer shape `{"same": [{"n": <story number from 1>, "episode": <episode number from 1>}]}`.
- `vdlc_shows/topics.py`: add `def repeats_last(show: Show, stories: list[dict], items: list[dict], made: list[str], episodes: list[dict]) -> list[dict]`.
  - If `not stories or not episodes or not llm.available()`, return `stories` unchanged without calling `llm.chat_json`.
  - Call `llm.chat_json(_repeat_prompt(show, stories, items, episodes), show.text_model)` exactly once inside `try`.
  - On `Exception as error`, call `warning(f"{show.name} repeats", type(error).__name__)` exactly once and return `stories` unchanged; never include `str(error)`.
  - If the answer is not a dict with a list under `"same"`, return `stories` unchanged.
  - Make `marked = list(stories)` using the same story dict objects; remove any existing `"repeats"` key from each before marking.
  - For each entry in `answer["same"]`, ignore non-dicts, bools and non-ints; accept only `1 <= n <= len(stories)` and `1 <= episode <= len(episodes)`; set `marked[n - 1]["repeats"] = _text(episodes[episode - 1].get("title", ""))`.
  - If no valid entry marked anything, return `stories` unchanged.
  - `repeats = [story for story in marked if "repeats" in story]`, `non = [story for story in marked if "repeats" not in story]`.
  - If `len(repeats) == len(marked)`: call `warning(f"{show.name} repeats", "Every story is the same news as the last episode; story 1 is still made.")` once and return `marked` in its original order.
  - Otherwise call `arranged = show.arrange(non, items, made)`. Build `kept` by walking `arranged` and, for each returned story, taking the first not-yet-kept original from `non` that is identical (`is`) or equal (`==`); ignore returned stories that match no original. Build `dropped = [story for story in non if story not in kept]`. Return `kept + dropped + repeats`.
- `vdlc_shows/topics.py`: in `markdown`, compute `all_repeat = bool(stories) and all(story.get("repeats") for story in stories)`. Under each story title, when `story.get("repeats")` is truthy, write exactly one line:
  - mixed: `f"*The same news as the last episode, {said(story['repeats'])}, so it is not made today. Reply /pick {n} to make it anyway.*"`
  - all-repeat: same but `so it comes after new stories` instead of `so it is not made today`.
  Use the story’s 1-based position in `stories` for `n`.
- `vdlc_shows/topics.py`: do not strip unknown keys in `read_topics` or `pick`; a parsed story carrying `"repeats"` must be returned with that key intact. If current code rebuilds a story dict, preserve `story.get("repeats")` when present.

**Definition of done:**
- [ ] `tests/test_topics.py`, test `test_repeats_last_asks_the_model_once_with_the_rules_and_samples`: monkeypatch `llm.available` to return `True` and `llm.chat_json` to record `(prompt, model)` and return `{"same": []}`; call `repeats_last` with two stories and items containing 100-word texts; assert one call, `model == show.text_model`, prompt starts `Find repeats`, contains the three repeat rules, contains story number/title/why and item title, and each sample has at most 60 words.
- [ ] `tests/test_topics.py`, test `test_repeats_last_marks_and_puts_repeats_last`: monkeypatch `show.arrange` to return its input; model returns `{"same": [{"n": 1, "episode": 1}]}`; assert story 1 is last, carries `"repeats"` equal to episode 1 title, and stories 2 and 3 have no `"repeats"` key.
- [ ] `tests/test_topics.py`, test `test_repeats_last_ignores_invalid_model_entries`: model returns a `"same"` list with one valid entry and invalid entries (`n` out of range, missing `episode`, string `n`, bool `n`); assert only the valid entry marks a story.
- [ ] `tests/test_topics.py`, test `test_repeats_last_keeps_the_list_on_nonsense_or_error`: two sub-cases in one test or two tests: answer `{"same": "bad"}` returns the original list unchanged; fake `chat_json` raises `RuntimeError("SECRET")` and `capsys` shows exactly one `::warning` containing `RuntimeError`, not `SECRET`, and the original list is returned.
- [ ] `tests/test_topics.py`, test `test_repeats_last_asks_nothing_without_episodes_or_model`: for empty episodes, empty stories and `llm.available() is False`, monkeypatch `llm.chat_json` to raise if called; assert each returns `stories` unchanged and no call happens.
- [ ] `tests/test_topics.py`, test `test_repeats_last_keeps_arrange_first_story_and_drops_added`: stories `[A, B, C]`, repeat `[D]`; monkeypatch `show.arrange` to return `[C, A, added]` where `added` is not in the input; assert result is `[C, A, B, D]` and `added` is absent.
- [ ] `tests/test_topics.py`, test `test_all_repeats_keep_order_and_warn`: model marks every story; monkeypatch `show.arrange` to raise if called; assert result equals original order, every story has `"repeats"`, first story is still first, and one warning is emitted.
- [ ] `tests/test_topics.py`, test `test_repeat_note_and_pick_on_a_mixed_issue`: build a mixed story list with one `"repeats"` title containing `*`; call `markdown`, assert the approved mixed note appears under that story and the episode title is escaped by `said`; call `read_topics` and `pick` on the body and assert the picked story is returned with its `"repeats"` key.
- [ ] `tests/test_topics.py`, test `test_all_repeat_note_says_after_new_stories`: make every story carry `"repeats"`; call `markdown`; assert each note contains `so it comes after new stories`, does not contain `so it is not made today`, and story 1 is still present with `/pick 1`.

**Verify:**
```bash
python -m pytest tests/test_topics.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Find, run page, README and rehearsal
<!-- phase: 3 -->
<!-- targets: vdlc_shows/__main__.py, README.md, tests/test_topics.py, tests/test_rehearsal.py, tests/stand_in.py, tests/stand_in_gh.py -->
<!-- frozen: vdlc_shows/topics.py, vdlc_shows/write.py, vdlc_shows/episode.py, tests/test_write.py, tests/test_episode.py, tests/fixtures/show/**, requirements.txt -->

**Goal:** A daily `find` run asks for repeats after `suggest`, uses the reordered list for the issue, and says on the run page which stories moved and which episode they repeated.

**Changes:**
- `vdlc_shows/__main__.py`: add `from .episode import said as show_text` and `from .report import say as run_line` if absent. In `_find`, after `stories = topics.suggest(show, items, done)` and before `topics.markdown`, do:
  - `episodes = topics.recent(show, earlier, args.date)`
  - `before = {id(story): at for at, story in enumerate(stories)}`
  - `stories = topics.repeats_last(show, stories, items, done, episodes)`
  - for each `at, story in enumerate(stories)`: if `story.get("repeats")` and `before.get(id(story)) != at`, call `run_line(f"- {show_text(story.get('title', ''))} moved after new stories: the same news as {show_text(story['repeats'])}.")`
  - pass the returned `stories` to `topics.markdown`.
- `README.md`: in the daily-run table row `1 · Find the stories`, make the “Makes” cell say the issue puts new stories first and repeats after them. In the text that describes `made.json`, add that the file has `"about"`: the episode’s one-line record of script title, logline and source titles.
- `tests/stand_in.py`: in `chat(prompt, model)`, before the script fallback, add:
  ```python
  if prompt.startswith("Find repeats"):
      return {"same": [{"n": 1, "episode": 1}]}
  ```
  Keep all existing `Pick stories` and script behaviour unchanged.
- `tests/stand_in_gh.py`: keep the existing `PULLS` behaviour for every current test. Add an about line to `PULLS[0]["body"]` only when `STAND_IN_FAILS` contains the word `repeat`, using prefix `test-night`, day `2026-12-21`, and title/logline/news that name the first story and its source title. Existing tests without that token must see exactly the old text.

**Definition of done:**
- [ ] `tests/test_topics.py`, test `test_find_moves_repeats_and_says_so`: use the existing `find` helper style from `test_find_leaves_out_what_was_made`; write a `done.txt` containing an about line for today or yesterday with episode title `Yesterday`; monkeypatch `llm.available` to `True` and `llm.chat_json` so `Pick stories` returns the existing three stories and `Find repeats` returns `{"same": [{"n": 1, "episode": 1}]}`; run `find("--done", str(done))`; assert the issue body has story 2 before story 1 and story 1 carries the repeat note, and `capsys` contains a run-page line with story 1’s title and `Yesterday`. `tmp_path` owns the done file; `monkeypatch` restores `llm`.
- [ ] `tests/test_rehearsal.py`, test `test_a_run_after_the_same_news_makes_the_next_story`: use the existing `runs`/`results` rehearsal style with the repeat token in `fails`/`failed`; assert the written story is the second story, the run page names the first story and the earlier episode title, and the process exits successfully. The existing rehearsal fixture cleans its temporary git folder; no extra server or thread is started by this test.
- [ ] Observable README check: `grep -q 'repeats' README.md` and `grep -q 'about' README.md` both succeed.

**Verify:**
```bash
python -m pytest tests/test_topics.py tests/test_rehearsal.py -v
grep -q 'repeats' README.md
grep -q 'about' README.md
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The `about` JSON must not let `--` close a comment. Phase 1’s `test_about_writes_an_escaped_data_line` catches this.
- `recent` can over-match another show or damaged JSON. Phase 1’s round-trip and malformed-line tests catch it.
- `repeats_last` can leak the model error message or warn more than once. Phase 2’s error test checks one warning containing only the exception class name.
- Reapplying `show.arrange` can reorder, add or drop non-repeats incorrectly. Phase 2’s arrange test checks moved-to-top, added, and dropped stories.
- Mutating story dicts for marking can make `_find` unable to tell what moved. Phase 3 compares object identity against a snapshot before `repeats_last` and the find test checks the run-page line.
- The rehearsal stand-in change is conditional so existing rehearsal tests keep their old text. Phase 3 runs the whole `tests/test_rehearsal.py` file, and final verification runs the whole suite.

## Open questions
Phase 3 assumes the existing `Rehearsal` fixture passes its `fails` argument through to `STAND_IN_FAILS`, because `tests/stand_in_gh.py` already reads that variable. The new rehearsal test uses a `repeat` token in `fails`/`failed` to switch on the extra about line in the stand-in pull request. If the fixture exposes a separate environment mapping instead, use that same mapping to set the token; no engine behaviour changes.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/006-no-repeats-piece-1-the-next/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/006-no-repeats-piece-1-the-next`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

