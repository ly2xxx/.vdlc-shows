# VDLC shows, the engine: status

Design: [`docs/vdlc-shows.md`](../../docs/vdlc-shows.md) · Base branch: `main` · State: building

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: The base | `001-vdlc-shows-piece-1-the-base` | [2](https://github.com/ly2xxx/.vdlc-shows/issues/2) | [7](https://github.com/ly2xxx/.vdlc-shows/pull/7) | merged |
| 2: Topics and scripts | | | | planned |
| 3: Voice, sound and video | | | | planned |
| 4: Script book and report | | | | planned |
| 5: The staged workflow | | | | planned |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Next

Piece 2: its section needs its exact names first. After piece 5, the two shows move onto the engine: pieces 6 and 7 of the [whole plan](https://github.com/ly2xxx/yang_film_studio/blob/main/docs/vdlc-shows.md).

## Deviations and follow-ups

Piece 1, all in its [build log](../features/001-vdlc-shows-piece-1-the-base/build-log.md):

- `Show.module` gives the same module each time, where the plan made a new copy for each call.
- `check` doesn't look for `duration` on a show's `Show` class: the shows set it when a `Show` is made.
- The email code is the shows' own, moved. A missing attachment is left out without a note, as the design says and the plan didn't.
- `warning(title, text)` is in `report.py`, for every later piece.
- The first review found that a mail warning could repeat a mail setting. Fixed before the merge: it now gives only the kind of error and the server's code.
