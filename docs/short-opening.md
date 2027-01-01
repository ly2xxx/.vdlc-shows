# The Short opens with the news

A Short plays the funniest clips of a set, and most of them come from the middle of the story. So on
2026-12-30 the Short about a gel that saved an egg began with "Egg-drop competitions are a staple of
physics classes". A stranger doesn't learn what it is about, and swipes away. From now on a Short
begins with the first line of the set, which says the news in plain words, and then plays the best clips.
It is one piece, in the engine. Nothing new is written or recorded: that line already has its voice.

## Rules

- **The opening** is part 1, line 1, alone: `{"part": 1, "from": 1, "to": 1}`. It needs no laugh. It counts only when it takes at most 15 seconds (`OPENING = 15.0`), by `_seconds`.
- **When it is put in front**: whenever the clips are chosen, by the model or by the fixed rule, and the best clip is not from part 1. Any other clip of part 1 is then left out, because a part plays once.
- **When nothing changes**: the best clip is from part 1 already (it starts with the same line); the opening is too long; or there are no clips.
- **A person decides**: a `"short"` list in `script.json` plays as it is written, without an opening being added. So a person can take the opening out, and the lists of earlier episodes keep working.
- **A Short always has a joke**: the opening alone is never a Short.
- **The length stays**: at most the show's `short` seconds, by the same sums as today.
- **Never in scope**: what the host says, `prompts.py` of a show, a new line or voice, `tall.py`, `film.py`, the workflows, the titles, and `docs/example-run`, which is a record of an earlier run.

## Facts the plan must not guess

Read from the code on 2027-01-01, and tried on a copy. Use these exactly.

- All of it is in `vdlc_shows/short.py`. `_choose` gives `(clips, how, why)`, where `why` is a dict from part number to text; `choose` writes it in the notes as `part 2, lines 1 to 3: <why>`. `by_rule(show, script)` gives the clips of the fixed rule. `cut(show, script)` makes the Short from `script["short"]` and fills up with `by_rule`.
- `problem(show, script, clip)` refuses a clip that doesn't end on a laugh. `check.py` calls it for each clip of `script["short"]`, and `cut` drops what it refuses. So `problem` must accept the opening.
- `cut` uses the recorded lengths, which can differ from those at the time of choosing. An opening that turns out longer than 15 seconds is then refused by `problem`, and the Short has the other clips.
- On the 30 English episodes of both shows the first line takes 5.0 to 12.6 seconds.
- In `tests/test_short.py`, `a_set()` has five parts. Part 1's first line takes 10 seconds and has no laugh; part 3 is too long for a clip, and part 4 has none that ends on a laugh.
- The model's stand-in for the rehearsal is in `tests/stand_in.py`; it ranks part 3, then part 1. It stays as it is.
- These existing tests describe the old behaviour and are updated, no others, and none is removed:
  - `test_what_is_no_clip`: the case `clip(1, 1, 1)` becomes `clip(2, 1, 1)`, with the same words.
  - `test_the_models_ranking_is_kept_without_what_is_no_clip`: gives `[clip(1, 1, 1), clip(2, 1, 3)]`.
  - `test_the_model_call_and_clips_are_recorded`: the clips in the notes are `part 1, lines 1 to 1: the news first` and `part 2, lines 1 to 3: the best twist`.
  - `test_a_clip_always_has_its_set_up`: gives `[clip(1, 1, 1), clip(2, 1, 3)]`.
  - `test_a_joke_that_needs_another_part_goes_to_the_end`: the first answer is unchanged, because its best clip is from part 1; the second gives `[clip(1, 1, 1), clip(5, 1, 2)]`.
  - `test_without_the_model_a_rule_chooses`: gives `[clip(1, 1, 1), clip(2, 1, 2), clip(5, 1, 2)]`.
  - `test_a_set_from_before_or_with_a_wrong_list_still_has_one`: gives `["One", "Two", "Five"]`.
  - `tests/test_rehearsal.py`, `test_the_short_is_made_of_the_chosen_parts`: the page says `part 1 (A short hook), part 3 (A short hook)`, and the script has `[{"part": 1, "from": 1, "to": 1}, {"part": 3, "from": 1, "to": 4}]`.
- `tests/test_rehearsal.py` takes about a minute, and `tests/test_short.py` about 50 seconds.

## The change

One phase. Targets: `vdlc_shows/short.py`, `tests/test_short.py`, `tests/test_rehearsal.py`, `README.md`.

- `opening(script) -> dict | None`: the opening, or None when there is no such line or it takes more than `OPENING` seconds.
- `opened(script, clips) -> list[dict]`: the clips with the opening in front, as the rules say; otherwise the same clips.
- `problem` accepts a clip whose `part`, `from` and `to` are those of `opening(script)`, although it has no laugh. All its other checks stay.
- `_choose` gives `opened(...)` of the model's clips, after they are limited to `RANKED`, and of the fixed rule's clips. When it puts the opening in front, `why[1]` is `the news first`.
- `cut` uses `opened(script, by_rule(show, script))` when `script["short"]` has no usable clip. When the clips that fit hold no laugh at all, it tries again with only `by_rule(show, script)`; when that gives none either, the error is the one of today.
- `prompt`: when there is an opening, the line "The first clip decides whether anyone stays: a stranger must see at once what it is about." becomes "The video first plays line 1 of part 1, the news, and then your clips. So everybody has heard that line, and no other. Name part 1 only when its clip is the funniest of all, and then put it first." Without an opening the old line stays.
- `README.md`, "Shorts": step 1 says that the first line of part 1, the news, goes in front of the clips when it takes at most 15 seconds and the best clip isn't from part 1 already, and that it needs no laugh. Step 2 says that the news plays first and then the best clips. Step 3 says that a changed list plays as it is written.
- New tests, in `tests/test_short.py`: the opening is put in front for the model's clips and for the fixed rule's; not when the best clip is from part 1; not when the line takes more than 15 seconds; a list by hand without it stays without it; an opening after which no clip with a laugh fits gives a Short of clips with laughs; the prompt has the new line with an opening and the old one without; a hand-written opening passes `check`.
