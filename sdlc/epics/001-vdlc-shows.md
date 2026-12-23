# VDLC shows, the engine: status

Design: [`docs/vdlc-shows.md`](../../docs/vdlc-shows.md) · Base branch: `main` · State: building

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: The base | `001-vdlc-shows-piece-1-the-base` | [2](https://github.com/ly2xxx/.vdlc-shows/issues/2) | [7](https://github.com/ly2xxx/.vdlc-shows/pull/7) | merged |
| 2: Topics and scripts | `002-vdlc-shows-piece-2-topics-and` | [15](https://github.com/ly2xxx/.vdlc-shows/issues/15) | [21](https://github.com/ly2xxx/.vdlc-shows/pull/21) | merged |
| 3: Voice, sound and video | `003-vdlc-shows-piece-3-voice-sound` | [24](https://github.com/ly2xxx/.vdlc-shows/issues/24) | [29](https://github.com/ly2xxx/.vdlc-shows/pull/29) | merged |
| 4: Script book and report | `004-vdlc-shows-piece-4-script-book` | [32](https://github.com/ly2xxx/.vdlc-shows/issues/32) | [37](https://github.com/ly2xxx/.vdlc-shows/pull/37) | merged |
| 5: The staged workflow | `005-vdlc-shows-piece-5-the-staged` | [42](https://github.com/ly2xxx/.vdlc-shows/issues/42) | [48](https://github.com/ly2xxx/.vdlc-shows/pull/48) | merged |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Next

The engine is complete for the two shows. They move onto it one after the other, in their own repository: pieces 6 and 7 of the [whole plan](https://github.com/ly2xxx/yang_film_studio/blob/main/docs/vdlc-shows.md). What they show to be missing here is fixed here first.

## Deviations and follow-ups

Piece 1, all in its [build log](../features/001-vdlc-shows-piece-1-the-base/build-log.md):

- `Show.module` gives the same module each time, where the plan made a new copy for each call.
- `check` doesn't look for `duration` on a show's `Show` class: the shows set it when a `Show` is made.
- The email code is the shows' own, moved. A missing attachment is left out without a note, as the design says and the plan didn't.
- `warning(title, text)` is in `report.py`, for every later piece.
- The first review found that a mail warning could repeat a mail setting. Fixed before the merge: it now gives only the kind of error and the server's code.

Piece 2, all in its [build log](../features/002-vdlc-shows-piece-2-topics-and/build-log.md):

- The first plan couldn't be built: it froze a test that has to change with the piece. The design was made plainer and the plan written again.
- `length` counts the 0.4 second pause between two segments, as the videos have it. One show's own check doesn't count it, so its limit in `show.toml` must be 3 seconds higher when it moves, to give the same verdicts.
- `4K` is 4 and 4000 in both languages. One of the shows read only the whole amount; no committed text reads differently.
- The pipeline's pull request was merged before its own `tests` run had started: a run on a pull request that the pipeline's bot opens waits, and ends as failed when the pull request closes. The same code had passed on phase 4's pull request and in the pipeline, and passed again on `main`.

Piece 3, all in its [build log](../features/003-vdlc-shows-piece-3-voice-sound/build-log.md):

- The words that only one show needs read differently are in its `show.toml`, under `[aloud]`; the engine keeps only general Mandarin readings.
- A closing quote after a full stop is the end of a sentence, so the voice breathes there. One of the shows went straight on; two committed lines change.
- A real episode of each show, in English and Chinese, was recorded and filmed with it before the plan was written.

Piece 4, all in its [build log](../features/004-vdlc-shows-piece-4-script-book/build-log.md):

- Both shows' books have one layout, the newer show's, whose two committed books come out the same, pixel for pixel. The other show's book keeps its text and pictures and changes its look a little.
- What a show's book says about its host and how to read it stands in its `show.toml`, under `[book.en]` and `[book.zh]`.
- The report reads a script's tries and names from `check.json`; the plan looked in `script.json`.

Piece 5, all in its [build log](../features/005-vdlc-shows-piece-5-the-staged/build-log.md):

- Its first run started a moment before the design was merged, so it was cancelled (issue 40) and started again on the same feature (issue 42).
- The workflow was tried on GitHub before the plan was written, with an invented show and stand-ins for the model, the issue and the push. The real model, issue and pull request are first used when Safe Mode moves.
- `report` doesn't use the engine or its actions, so it also works when they are what failed.
- The plan guessed what `episode.said` and `film.loudness` do, and the engine's repository name; the code and the design were followed.
