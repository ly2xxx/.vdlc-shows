<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/short-opening.md#rules,docs/short-opening.md#facts-the-plan-must-not-guess,docs/short-opening.md#the-change@881c6d2 -->
## Approach
Add the news opening as a small set of helpers in `vdlc_shows/short.py`, pass every chosen clip list through the opening rule, teach `problem`, `_choose`, `cut` and `prompt` about it, then update `README.md` and only the approved Short/rehearsal tests. One phase is enough because the design names one phase and the changed surface is limited.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| The opening is part 1, line 1 only, and it is accepted even though it has no laugh when it takes at most 15 seconds. | 1, 2, 3, 8, 9, 19 | 1 |
| When clips are chosen by the model or by the fixed rule and the best clip is not from part 1, the opening is placed first and any other clip from part 1 is left out; the notes say `the news first`. | 6, 10, 11, 12, 13 | 1 |
| No opening is added when the best clip is already from part 1, when the opening is too long, when there are no clips, or when `script.json` has a hand-written `"short"` list; that list plays as written. | 4, 5, 7, 11, 14, 15 | 1 |
| A Short still always has a joke: when the opening leaves no laughing clip fitting, the fixed rule is tried, and only when that also gives none does today’s error stand; the Short stays within the show’s `short` seconds. | 16, 17, 18 | 1 |
| The Short prompt uses the new opening-aware line only when an opening exists, `README.md`’s Shorts steps describe the opening, play order and hand-edited lists, and the approved Short and rehearsal tests are updated or added as specified. | 20, 21, 22, 23, 24, 25 | 1 |
| The existing tests still pass. | 26 | 1 |

## Phase 1: The news opens the Short
<!-- phase: 1 -->
<!-- targets: vdlc_shows/short.py, tests/test_short.py, tests/test_rehearsal.py, README.md -->
<!-- frozen: tests/stand_in.py, vdlc_shows/check.py, vdlc_shows/film.py, vdlc_shows/tall.py, vdlc_shows/timing.py, tests/conftest.py, tests/test_check.py, tests/test_film.py, tests/test_readme.py -->

**Goal:** A reviewer can run the Short and rehearsal tests and see the news opening appear only when the approved rules allow it, with the prompt and README describing it.

**Changes:**
- `vdlc_shows/short.py`: add `OPENING = 15.0` beside the existing constants.
- `vdlc_shows/short.py`: add `def opening(script: dict) -> dict | None`:
  - Read `segments = script.get("segments") or []`.
  - Return `None` when `segments` is empty, `segments[0]` has no `"lines"`, or the first line is absent.
  - Form `news = {"part": 1, "from": 1, "to": 1}`.
  - Return `news` only when `_seconds(script, news) <= OPENING`; otherwise return `None`.
- `vdlc_shows/short.py`: add `def opened(script: dict, clips: list[dict]) -> list[dict]`:
  - `news = opening(script)`.
  - Return `clips` unchanged when `news is None` or `clips` is empty.
  - Return `clips` unchanged when `clips[0].get("part") == 1`.
  - Otherwise return `[news] + [clip for clip in clips if clip.get("part") != 1]`, keeping the original order of all non-part-1 clips and not mutating the input list.
- `vdlc_shows/short.py`: change `def problem(show: Show, script: dict, clip: object) -> str`:
  - Keep the existing whole-number and line-range checks first.
  - Compute `news = opening(script)` and `is_opening = news is not None and all(clip.get(key) == news[key] for key in ("part", "from", "to"))`.
  - Skip only the no-laugh rejection when `is_opening` is true; all other clips still require `_laughs(_lines(script, clip)[-1])`.
  - Keep the existing length check for every clip, including the opening, using the same `room = show.short - EDGES[0] - EDGES[2]` and `_seconds(script, clip)` logic. Return `""` only when the clip passes all checks.
- `vdlc_shows/short.py`: change `def _choose(show: Show, script: dict) -> tuple[list[dict], str, dict[int, str]]`:
  - In the model branch, after the existing validation and limiting to `RANKED`, save `first_part = clips[0].get("part") if clips else None`, then replace `clips` with `opened(script, clips)`.
  - In the fixed-rule branch, save `first_part = rule_clips[0].get("part") if rule_clips else None` for `rule_clips = by_rule(show, script)`, then replace `rule_clips` with `opened(script, rule_clips)`.
  - In either branch, when `opening(script)` is not `None`, `first_part != 1`, and the returned list starts with that opening, set `why[1] = "the news first"`. Do not set that text when the original first clip was already from part 1.
- `vdlc_shows/short.py`: change `def cut(show: Show, script: dict) -> dict`:
  - Read `hand = script.get("short") or []` and `usable = [clip for clip in hand if not problem(show, script, clip)]`.
  - When `usable` is non-empty, keep today’s hand-written-list path: use `usable` as written, fill with `by_rule(show, script)` exactly as today, and never call `opened(script, usable)`.
  - When `usable` is empty, use `opened(script, by_rule(show, script))` as the ranked clips, then build the cut script with today’s existing length/fitting loop.
  - Keep the existing building loop and `length(cut_script) <= show.short` accounting unchanged; it is acceptable to extract that loop into a local `def build(clips: list[dict]) -> dict:` inside `cut` so it can run twice.
  - If the built Short contains no clip whose last line has a laugh, and the opened fixed-rule path was used, rebuild once with only `by_rule(show, script)`.
  - If neither the opened fixed-rule build nor the plain fixed-rule build contains a laughing clip, raise `ValueError(f"no part of the set ends on a laugh within {show.short} seconds, so there is no Short")`.
  - The returned Short must never consist only of the opening, and its `length(cut_script)` must stay `<= show.short`.
- `vdlc_shows/short.py`: change `def prompt(show: Show, script: dict) -> str`:
  - When `opening(script) is not None`, use exactly:
    `The video first plays line 1 of part 1, the news, and then your clips. So everybody has heard that line, and no other. Name part 1 only when its clip is the funniest of all, and then put it first.`
  - When `opening(script) is None`, keep exactly:
    `The first clip decides whether anyone stays: a stranger must see at once what it is about.`
  - Do not include both sentences in the same prompt.
- `README.md`: rewrite the three Shorts steps to these exact texts:
  - Step 1: `**Choosing.** When the script has passed its checks, the model reads the finished set with the lengths and the laughs, and ranks its five best clips: one part from its first line, so with the set-up, to a punchline. For each it says whether a stranger must have heard another part, and such a clip goes to the end. They go into script.json, the best first: "short": [{"part": 4, "from": 1, "to": 2}], with the numbers of the part and of its first and last line. The first line of part 1, the news, goes in front of the clips when it takes at most 15 seconds and the best clip is not from part 1 already, and it needs no laugh. When the model gives none, a fixed rule takes the loudest laughs with the shortest way to them. So the choice never costs an episode.`
  - Step 2: `**Filming.** After the voice, the news first and then the best clips, as many more as fit by their recorded lengths, then the closing question. A clip never stops in the middle of a joke.`
  - Step 3: `**Changing it.** Edit "short" in the pull request's script.json, where a clip may start at any line, or take it out for the fixed rule, and reply /publish short refilm. A changed list plays as it is written. check --episode names a clip that doesn't work.`
- `tests/test_short.py`: update the named existing tests exactly as listed in Definition of done and add the new opening tests listed there. Add `from pathlib import Path` only if it is not already imported.
- `tests/test_rehearsal.py`: update only `test_the_short_is_made_of_the_chosen_parts` exactly as listed in Definition of done.

**Definition of done:**
- [ ] `tests/test_short.py`, `test_the_opening_is_the_news_when_it_is_short`: prove spec 1. Call `short.opening(a_set())` and assert the result is `clip(1, 1, 1)`.
- [ ] `tests/test_short.py`, `test_there_is_no_opening_without_a_part_1_line`: prove spec 2. Copy `a_set()`, set `script["segments"][0]["lines"] = []`, and assert `short.opening(script) is None`.
- [ ] `tests/test_short.py`, `test_there_is_no_opening_when_the_news_is_too_long`: prove spec 3 and 4. Copy `a_set()`, set the part 1 first line’s existing duration field used by `_seconds` to `16.0`, assert `short.opening(script) is None`, and assert `short.opened(script, [clip(2, 1, 2)]) == [clip(2, 1, 2)]`.
- [ ] `tests/test_short.py`, `test_an_empty_clip_list_is_unchanged`: prove spec 5. Assert `short.opened(a_set(), []) == []`.
- [ ] `tests/test_short.py`, `test_the_opening_needs_no_laugh`: prove spec 8. Assert `short.problem(show, a_set(), clip(1, 1, 1)) == ""`.
- [ ] `tests/test_short.py`, `test_the_opening_is_refused_when_the_news_is_too_long`: prove spec 9. Copy `a_set()`, set the part 1 first line’s duration to `16.0`, and assert `short.problem(show, script, clip(1, 1, 1))` is non-empty and contains `doesn't end on a line with a laugh`. Repeat with the part 1 lines emptied and assert the same.
- [ ] `tests/test_short.py`, `test_the_news_is_put_before_the_models_clips`: prove spec 6 and 10. Use the existing `model` fixture with `model.use([clip(2, 1, 2), clip(5, 1, 2)])`, call `clips, how, why = short._choose(show, a_set())`, and assert `clips == [clip(1, 1, 1), clip(2, 1, 2), clip(5, 1, 2)]` and `why[1] == "the news first"`.
- [ ] `tests/test_short.py`, `test_the_news_is_put_before_the_rules_clips`: prove spec 6 and 12. Make the model give no usable clips using the same empty-answer invocation as `test_without_the_model_a_rule_chooses`, call `_choose`, and assert `clips == [clip(1, 1, 1), clip(2, 1, 2), clip(5, 1, 2)]` and `why[1] == "the news first"`.
- [ ] `tests/test_short.py`, `test_the_news_is_not_put_before_a_part_1_clip`: prove spec 7 and 11. Use `model.use([clip(1, 1, 1), clip(2, 1, 3)])`, call `_choose`, assert the returned clips are exactly `[clip(1, 1, 1), clip(2, 1, 3)]`, and assert `why.get(1) != "the news first"`.
- [ ] `tests/test_short.py`, `test_a_list_by_hand_plays_as_written`: prove spec 15. Set `script = a_set()`, `script["short"] = [clip(2, 1, 2)]`, call `best = short.cut(show, script)`, and assert `names(best)[0] == "Two"` and `"One" not in names(best)` so no opening was prepended.
- [ ] `tests/test_short.py`, `test_the_rule_is_tried_when_the_opening_leaves_no_laugh`: prove spec 16 and 18. Copy `a_set()`, set `script["segments"][1]["lines"][0]["speech"] = 17.5`, `script["segments"][1]["lines"][1]["speech"] = 17.5`, and the same two line fields in `script["segments"][4]` so `by_rule` clips `clip(2, 1, 2)` and `clip(5, 1, 2)` each take 35.0 seconds. Assert `short.opening(script) == clip(1, 1, 1)`, call `best = short.cut(show, script)`, assert `names(best) == ["Two"]`, assert the selected segment’s last line has `short._laughs(...) is True`, and assert `short.length(best) <= show.short`.
- [ ] `tests/test_short.py`, `test_the_prompt_has_the_news_first_when_there_is_an_opening`: prove spec 20. Assert `short.prompt(show, a_set())` contains the exact new sentence and does not contain the old opening sentence.
- [ ] `tests/test_short.py`, `test_the_prompt_keeps_the_old_line_without_an_opening`: prove spec 21. Copy `a_set()`, set the part 1 first line duration to `16.0`, assert the prompt contains the exact old sentence and does not contain the new opening-aware sentence.
- [ ] `tests/test_short.py`, `test_a_hand_written_opening_passes_check`: prove spec 19. Mirror the setup of `test_a_wrong_clip_by_hand_is_named`, write a valid `script.json` whose `"short"` list is `[clip(1, 1, 1)]`, run `check.run(folder, folder)`, and assert the captured output has no failure for `the Short's part 1, lines 1 to 1` and no failure text `doesn't end on a line with a laugh` for that clip.
- [ ] `tests/test_short.py`, `test_the_readme_shorts_steps_name_the_news_first`: prove spec 22–24. Read `README.md` with `Path("README.md").read_text(encoding="utf-8")` and assert it contains the exact strings `The first line of part 1, the news, goes in front of the clips when it takes at most 15 seconds and the best clip is not from part 1 already, and it needs no laugh.`, `the news first and then the best clips`, and `A changed list plays as it is written.`.
- [ ] `tests/test_short.py`, `test_what_is_no_clip`: update the case from `clip(1, 1, 1)` to `clip(2, 1, 1)` with the same expected words, proving a non-opening line without a laugh is still refused.
- [ ] `tests/test_short.py`, `test_the_models_ranking_is_kept_without_what_is_no_clip`: give the model `[clip(1, 1, 1), clip(2, 1, 3)]` and assert the returned clips are `[clip(1, 1, 1), clip(2, 1, 3)]`, proving no duplicate opening is inserted when the best clip is already from part 1.
- [ ] `tests/test_short.py`, `test_the_model_call_and_clips_are_recorded`: update the expected notes so the recorded clips are `part 1, lines 1 to 1: the news first` and `part 2, lines 1 to 3: the best twist`, proving spec 13.
- [ ] `tests/test_short.py`, `test_a_clip_always_has_its_set_up`: update the expected ranked clips to `[clip(1, 1, 1), clip(2, 1, 3)]`.
- [ ] `tests/test_short.py`, `test_a_joke_that_needs_another_part_goes_to_the_end`: keep the first answer unchanged because its best clip is from part 1; update the second expected answer to `[clip(1, 1, 1), clip(5, 1, 2)]`.
- [ ] `tests/test_short.py`, `test_without_the_model_a_rule_chooses`: update the expected clips to `[clip(1, 1, 1), clip(2, 1, 2), clip(5, 1, 2)]` and expect `why[1] == "the news first"` when the rule inserts the opening.
- [ ] `tests/test_short.py`, `test_a_set_from_before_or_with_a_wrong_list_still_has_one`: update the expected names to `["One", "Two", "Five"]`, proving the no-usable-hand-list path uses `opened(script, by_rule(show, script))`.
- [ ] `tests/test_short.py`, `test_a_set_without_a_laugh_has_none` (unchanged): still assert `short.cut` raises `ValueError("no part of the set ends on a laugh within 45 seconds, so there is no Short")` when neither opened nor plain fixed-rule clips have a laugh, proving spec 17.
- [ ] `tests/test_short.py`, `test_it_is_never_longer_than_the_setting` (unchanged): still assert `short.length(short.cut(show, script)) <= show.short`, proving spec 18.
- [ ] `tests/test_rehearsal.py`, `test_the_short_is_made_of_the_chosen_parts`: update the page assertion to `part 1 (A short hook), part 3 (A short hook)` and the expected `script.json` short list to `[{"part": 1, "from": 1, "to": 1}, {"part": 3, "from": 1, "to": 4}]`, proving the rehearsal Short has the opening first and no other part-1 clip. The existing `runs` temporary-folder fixture remains the teardown boundary.
- [ ] Any other observable check: the README assertions above are the only non-test observable check; no dependency or lockfile changes are needed.

**Verify:**
```bash
python -m pytest tests/test_short.py tests/test_rehearsal.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- `problem` could accept a no-laugh clip that is not the opening. `test_what_is_no_clip` with `clip(2, 1, 1)` and `test_the_opening_is_refused_when_the_news_is_too_long` catch this.
- `_choose` could add `"the news first"` when the model already chose a part-1 clip. `test_the_news_is_not_put_before_a_part_1_clip` and `test_the_models_ranking_is_kept_without_what_is_no_clip` catch this.
- `cut` could return only the opening or exceed `show.short`. `test_the_rule_is_tried_when_the_opening_leaves_no_laugh`, `test_it_is_never_longer_than_the_setting`, and `test_a_set_without_a_laugh_has_none` catch this.
- A hand-written `"short"` list could get an unwanted opening. `test_a_list_by_hand_plays_as_written` and `test_a_hand_written_opening_passes_check` catch this.
- The prompt could contain both old and new sentences, or the README could drift from the approved wording. The two prompt tests and `test_the_readme_shorts_steps_name_the_news_first` catch this.
- The rehearsal page could show the old clip order. `test_the_short_is_made_of_the_chosen_parts` catches this.

## Open questions
None.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/013-the-short-opens-with-the-news/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/013-the-short-opens-with-the-news`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

