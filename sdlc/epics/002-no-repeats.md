# No repeats: status

Design: [`docs/no-repeats.md`](../../docs/no-repeats.md) · Base branch: `main` · State: complete

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: The next story when the news repeats | `006-no-repeats-piece-1-the-next` | [53](https://github.com/ly2xxx/.vdlc-shows/issues/53) | [57](https://github.com/ly2xxx/.vdlc-shows/pull/57) | merged |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Next

Nothing left to build. Both shows in `ly2xxx/yang_film_studio` point at the merge of piece 1.

## Deviations and follow-ups

Piece 1, all in its [build log](../features/006-no-repeats-piece-1-the-next/build-log.md):

- The rehearsal's earlier episode has today's date, because `find` runs on the real day there.
- Known limit: when the model fails to choose the day's stories but answers the question about repeats a moment later, a story that the show's rules would not put first can open the list.
- Only a real run shows how well the model tells a repeat from new news: read the first few lists that have a note.
