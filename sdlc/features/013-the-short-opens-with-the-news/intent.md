<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/short-opening.md#rules,docs/short-opening.md#facts-the-plan-must-not-guess,docs/short-opening.md#the-change@31cd753 -->
# Intent: Open Shorts with the news

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Viewers who meet a Short without its opening lack the story’s context and may scroll away before the first joke lands. The show already has the news as its first line, but the Short does not reliably start there. This costs reach and makes the best clip do work it was not chosen to do.

## Outcome
A Short opens with part 1, line 1, the news, when that line takes at most 15 seconds and the chosen best clip is not already from part 1. The opening needs no laugh, does not displace the rule that a Short has a joke, and respects any hand-written `"short"` list as written. The behavior belongs in `vdlc_shows/short.py`, with the Shorts documentation and relevant tests kept aligned.

## Done when
- The opening is part 1, line 1 only, and it is accepted even though it has no laugh when it takes at most 15 seconds.
- When clips are chosen by the model or by the fixed rule and the best clip is not from part 1, the opening is placed first and any other clip from part 1 is left out; the notes say `the news first`.
- No opening is added when the best clip is already from part 1, when the opening is too long, when there are no clips, or when `script.json` has a hand-written `"short"` list; that list plays as written.
- A Short still always has a joke: when the opening leaves no laughing clip fitting, the fixed rule is tried, and only when that also gives none does today’s error stand; the Short stays within the show’s `short` seconds.
- The Short prompt uses the new opening-aware line only when an opening exists, `README.md`’s Shorts steps describe the opening, play order and hand-edited lists, and the approved Short and rehearsal tests are updated or added as specified.
- The existing tests still pass.

## Not in scope
What the host says, a show’s `prompts.py`, any new line or voice, `tall.py`, `film.py`, the workflows, the titles, and `docs/example-run` are untouched. The model stand-in in `tests/stand_in.py` stays as it is, and tests beyond those the design names are not rewritten or removed.

## Open questions
None.

## Read with this
The idea names these files. Follow them where they are more exact than this intent.
- `tests/test_rehearsal.py`
- `tests/test_short.py`

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/short-opening.md#rules`
- `docs/short-opening.md#facts-the-plan-must-not-guess`
- `docs/short-opening.md#the-change`

