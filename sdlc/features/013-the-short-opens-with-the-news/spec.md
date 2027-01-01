<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/short-opening.md#rules,docs/short-opening.md#facts-the-plan-must-not-guess,docs/short-opening.md#the-change@39ccfbc -->
## Summary
`vdlc_shows/short.py` will add the news (part 1, line 1) in front of model- or fixed-rule-chosen Short clips when it takes at most `OPENING` (15.0) seconds and the best clip is not already from part 1. Hand-written `"short"` lists remain without an added opening, the Short prompt and `README.md` Shorts steps are updated, and a Short still always has a joke and stays within `show.short`.

## Behaviour
1. Given a `script` whose part 1 first line takes at most `OPENING` seconds by `_seconds`, when `opening(script)` is called, then it returns `{"part": 1, "from": 1, "to": 1}`.
2. Given a `script` with no part 1 first line, when `opening(script)` is called, then it returns `None`.
3. Given a `script` whose part 1 first line takes more than `OPENING` seconds by `_seconds`, when `opening(script)` is called, then it returns `None`.
4. Given `opening(script)` returns `None`, when `opened(script, clips)` is called, then it returns the same `clips`.
5. Given `clips` is empty, when `opened(script, clips)` is called, then it returns the same empty list.
6. Given `opening(script)` returns the opening and the first clip in `clips` has `"part"` other than `1`, when `opened(script, clips)` is called, then the result has the opening first, no other clip with `"part" == 1`, and the remaining non-part-1 clips in their original order.
7. Given `opening(script)` returns the opening and the first clip in `clips` has `"part" == 1`, when `opened(script, clips)` is called, then it returns the same `clips`.
8. Given `opening(script)` returns the opening, when `problem(show, script, opening(script))` is called, then it returns `""` even though that line has no laugh.
9. Given part 1 line 1 is missing or takes more than `OPENING` seconds, when `problem(show, script, {"part": 1, "from": 1, "to": 1})` is called on a line with no laugh, then it returns a non-empty problem and does not treat that clip as the opening.
10. Given the model path in `_choose` returns usable clips and `opened(script, those clips)` inserts the opening, when `_choose` returns, then the returned clips are `opened(script, those clips)` and `why[1] == "the news first"`.
11. Given the model path in `_choose` returns clips whose first clip is from part 1, when `_choose` returns, then no opening is inserted and `"the news first"` is not added.
12. Given the model gives no usable clips and the fixed rule gives clips, when `_choose` returns, then it returns `opened(script, by_rule(show, script))` and, when the opening is inserted, `why[1] == "the news first"`.
13. Given `choose` inserts the opening, when it writes the trace notes, then the opening clip’s note is `part 1, lines 1 to 1: the news first`.
14. Given `script["short"]` has no usable clip, when `cut(show, script)` is called, then it uses `opened(script, by_rule(show, script))` as its ranked clips.
15. Given `script["short"]` has a usable clip, when `cut(show, script)` is called, then no opening is inserted before the hand-written list.
16. Given `cut` using `opened(script, by_rule(show, script))` would take only the opening and no clip ending on a laugh fits, when `cut(show, script)` is called, then it retries with only `by_rule(show, script)` and returns a Short containing at least one clip whose last line has a laugh if the fixed rule has one.
17. Given neither the opened fixed-rule clips nor the fixed-rule clips alone can give a clip ending on a laugh, when `cut(show, script)` is called, then it raises the existing `ValueError` with the message `no part of the set ends on a laugh within {show.short} seconds, so there is no Short`.
18. Given a Short is produced by `cut`, then it never consists only of the opening and `length(cut_script) <= show.short`.
19. Given `script["short"]` contains `{"part": 1, "from": 1, "to": 1}` and `opening(script)` returns it, when `check` checks the Short clips, then the opening is accepted with no Short problem for it.
20. Given `opening(script)` returns the opening, when `prompt(show, script)` is called, then it contains `The video first plays line 1 of part 1, the news, and then your clips. So everybody has heard that line, and no other. Name part 1 only when its clip is the funniest of all, and then put it first.` and not the old opening sentence.
21. Given `opening(script)` returns `None`, when `prompt(show, script)` is called, then it contains `The first clip decides whether anyone stays: a stranger must see at once what it is about.` and not the new opening-aware sentence.
22. Given `README.md`’s Shorts section, when read, then step 1 says that the first line of part 1, the news, goes in front of the clips when it takes at most 15 seconds and the best clip is not from part 1 already, and that it needs no laugh.
23. Given `README.md`’s Shorts section, when read, then step 2 says that the news plays first and then the best clips.
24. Given `README.md`’s Shorts section, when read, then step 3 says that a changed list plays as it is written.
25. Given `tests/test_short.py` and `tests/test_rehearsal.py`, when the change is applied, then the existing tests named in the approved facts are updated exactly as stated there and the new `tests/test_short.py` tests cover the opening for the model’s clips and the fixed rule’s, no opening when the best clip is from part 1, no opening when the line is longer than 15 seconds, a hand-written list without the opening, an opening followed by no laughing clip, the prompt with and without an opening, and a hand-written opening passing `check`.
26. Given the full existing test suite with the approved updated and added tests, when run without network access, secrets or manual steps, then all tests pass.

## Interfaces
### `vdlc_shows/short.py`
- Add `OPENING = 15.0`.
- Add `def opening(script: dict) -> dict | None`.
- Add `def opened(script: dict, clips: list[dict]) -> list[dict]`.
- Change `def problem(show: Show, script: dict, clip: object) -> str` so that it accepts a clip whose `part`, `from` and `to` equal `opening(script)` when `opening(script)` is not `None`, although that line has no laugh; all its other checks stay and its signature stays.
- Change `def _choose(show: Show, script: dict) -> tuple[list[dict], str, dict[int, str]]` so that the model’s clips, after being limited to `RANKED`, and the fixed rule’s clips pass through `opened(...)`, and `why[1]` is `"the news first"` when the opening is put in front; its signature stays.
- Change `def cut(show: Show, script: dict) -> dict` so that it uses `opened(script, by_rule(show, script))` when `script["short"]` has no usable clip, retries with only `by_rule(show, script)` when the opened clips hold no laugh, and otherwise keeps today’s error; its signature stays.
- Change `def prompt(show: Show, script: dict) -> str` so that it uses the opening-aware sentence when `opening(script)` is not `None` and keeps the old sentence when it is `None`; its signature stays.

### `README.md`
- Change the Shorts section’s steps 1, 2 and 3 as described in Behaviour criteria 22–24.

### `tests/test_short.py`
- Update the existing tests named in the approved facts and add the new opening tests named in the approved design.

### `tests/test_rehearsal.py`
- Update `test_the_short_is_made_of_the_chosen_parts` as stated in the approved facts: the page says `part 1 (A short hook), part 3 (A short hook)`, and the script has `[{"part": 1, "from": 1, "to": 1}, {"part": 3, "from": 1, "to": 4}]`.

## Out of scope
What the host says, a show’s `prompts.py`, any new line or voice, `tall.py`, `film.py`, the workflows, the titles, and `docs/example-run` are untouched. `tests/stand_in.py` stays as it is. Tests beyond those named in the approved design are not rewritten or removed. No change is made to `vdlc_shows/check.py`; it continues to call `short.problem` for each clip of `script["short"]`.

## Open questions
None.
