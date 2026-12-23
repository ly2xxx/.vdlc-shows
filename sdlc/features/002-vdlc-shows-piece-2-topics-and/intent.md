<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,intent.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-2@ce4a997 -->
# Intent: VDLC Shows Piece 2: Topics and Scripts

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Show runners using `vdlc_shows` can check a show and send mail, but cannot yet find the day's stories, choose one, or write a script. The daily show workflow therefore stops before the work that matters, forcing people to select topics and write scripts by hand and risking unchecked facts.

## Outcome
The engine can run the topics-and-scripts stage: it lists the day's stories even when there are none, picks one from a review body or comment, and writes its script in each chosen language with fact, shape, language, timing and show-specific checks. The stage is carried by `numbers.py`, `timing.py`, `topics.py`, `scripts.py` and `write.py`, with `find`, `pick`, `write` and an extended `check` command, and it uses the show's own `sources.py`, `prompts.py` and `checks.py` while keeping the approved data shapes, no-show rule, secret handling, GitHub warning form and offline tests.

## Done when
- `topics.py` and `find` list the day's stories: `find` writes `topics.md`, leaving out stories already made, filtering and arranging through `sources.py`, keeping at most 8, laying out `prompts.INTRO`, each story, any optional `above`/`below`, and the `<prefix>-topics` comment, and writes a valid file with no stories too; with nothing else asked it uses every language of the show and today in UTC.
- `pick` accepts a review body or a `/pick` comment, reads language words only for a show with two languages, and gives the number, languages and note; damaged data raises `ValueError`.
- `write` turns a pick into per-language episode folders containing `facts.json`, `script.json` and `check.json`, plus a `made.json` with episode, day, number, marker, books and failures; it uses up to 3 tries per language, leaves no folder for a failed language, warns when the marker is empty, and exits 1 when no book is made.
- `scripts.tidy` and `scripts.check` enforce the script shape, `show.seconds`, beats, language rules, `checks.CARDS`, `checks.HOOK`, proof, `checks.problems`, names and adaptations; `numbers` recognises amounts in figures, English words and Chinese numerals and reports invented ones; `timing` gives script length, beats and clock.
- `check --episode` also checks a script a person changed, `check.MODULES` and `tests/fixtures/show` include the new names, and tests replace `llm.chat_json` offline using the invented show.
- The existing tests still pass.

## Not in scope
- Later pieces for recording voice, filming video, making the script book, opening pull requests, and the workflow that runs all of this.
- Real show names, hosts, sports, feeds or jokes in the engine; show-specific needs stay in show folders.
- Changes to the shows themselves, 3D hosts, new voices, posting to video sites, and the films engine.

## Open questions
- The idea replaces the earlier design with the plainer approved sections (`rules-for-every-piece`, `facts-the-plan-must-not-guess`, `done`, `piece-2`). The intent now points only at those sections, and the Done-when checks were kept only where they follow from them; nothing else changed. Assumed: the later spec and plan are rewritten to match the plainer design rather than the earlier one.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-shows.md#rules-for-every-piece`
- `docs/vdlc-shows.md#facts-the-plan-must-not-guess`
- `docs/vdlc-shows.md#done`
- `docs/vdlc-shows.md#piece-2`

