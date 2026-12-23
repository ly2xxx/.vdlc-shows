<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/no-repeats.md#rules-for-every-piece,docs/no-repeats.md#facts-the-plan-must-not-guess,docs/no-repeats.md#piece-1@7acbcd6 -->
# Intent: The next story when the news repeats

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Show producers and their audience get a daily news-comedy episode built from a ranked story list. The run can currently choose a story whose event was already told in the previous or same day's episode, so the show spends its writing, voice and video work on stale news. Viewers get a repeat instead of the next story, and the show loses freshness.

## Outcome
Once done, a daily run keeps a non-repeat first when one exists: stories whose event was already covered in the last day's or the same day's episodes are marked as repeats and moved behind new stories, while a run with only repeats keeps its old order, warns, and still makes story 1. Episodes expose what they were about—title, logline and source titles—through the existing made data and pull-request/report pages, so later runs can recognize repeats without exposing article text. The change extends existing topic, write, episode and find-command behavior; no show file or workflow changes.

## Done when
- The daily story list treats a story as a repeat only when the same event was told again, including by another outlet or through reactions, analysis or a review; a new event about the same club, person, company or product is not a repeat, and unclear cases are not repeats.
- Only episodes from the same day or the day before are considered; older episodes, other shows and damaged data are ignored without error, and the same episode appearing more than once is considered once.
- The order puts repeats after non-repeats, re-applies the show’s first-story arrangement rules for non-repeats, leaves out stories that arrangement adds, keeps stories it drops after the rest, and when all stories repeat preserves the old order, marks them, warns, and makes story 1.
- The issue marks each repeat with the approved note, `/pick` still makes a repeat, the all-repeat wording says it comes after new stories, and a missing, failing or nonsensical model leaves the list as it was without stopping the run.
- `made.json`, `pr.md` and `report.md` carry the episode’s about line while `summary.md` does not, an old `made.json` still works, the run page notes each story moved as a repeat, and article text stays out of issues, pull requests and comments.
- The existing tests still pass.

## Not in scope
- Skipping stories only because they share a club, company, person, product, sport, feed or subject; the rule is about the same event.
- A longer memory than the previous day and the same day, new settings, or changes to show folders, feeds, names, prompts or workflow files.
- Redesigning `topics.py`, `write.py`, `episode.py` or `__main__.py`, adding show-specific behavior to the engine, or changing the existing script-failure fallback or general `/pick` behavior.
- Publishing article text, secrets or model error messages beyond the allowed error kind, or changing what existing tests assert.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/no-repeats.md#rules-for-every-piece`
- `docs/no-repeats.md#facts-the-plan-must-not-guess`
- `docs/no-repeats.md#piece-1`

