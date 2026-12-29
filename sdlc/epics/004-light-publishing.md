# Light publishing: status

Design: [`docs/light-publishing.md`](../../docs/light-publishing.md) · Base branch: `main` · State: complete

| Piece | Repository | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- | :-- |
| 1: Install only to draw | .vdlc-shows | `011-light-publishing-piece-1-install-only` | [90](https://github.com/ly2xxx/.vdlc-shows/issues/90) | [92](https://github.com/ly2xxx/.vdlc-shows/pull/92) | merged |
| 2: The two shows use it | yang_film_studio | none, version change only | none | [277](https://github.com/ly2xxx/yang_film_studio/pull/277) | merged |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Next

Nothing is left to build. One thing is left to see, in the closing checklist.

## Deviations and follow-ups

- Piece 1: built as planned, no deviations.
- Piece 2: the pull request also mended three of Bounce Back's script tests, which failed on the studio's `main` with the old engine too. They fixed a date, and each new episode changes which finished set that date shows. They now find the set by its name.

## Closing checklist

- The first real `/publish public` after 2026-12-29 12:21 UTC: its run should skip Install ffmpeg and the fonts, and the answer should say that the video is public.
