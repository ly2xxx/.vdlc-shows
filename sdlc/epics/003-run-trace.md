# Run trace: status

Design: [`docs/run-trace.md`](../../docs/run-trace.md) · Base branch: `main` · State: in progress

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: The run's notes | `008-run-trace-piece-1-the-run` | [72](https://github.com/ly2xxx/.vdlc-shows/issues/72) | [77](https://github.com/ly2xxx/.vdlc-shows/pull/77) | merged |
| 2: The page in every pull request | | | | planned |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Next

Start piece 2.

## Deviations and follow-ups

Piece 1 (each with its reason in the [build log](../features/008-run-trace-piece-1-the-run/build-log.md)):

- The exit code alone says whether a command failed: `write` names a problem and still succeeds when a second story passes.
- `private` is a field of the saved span and holds the reason; the question's length and fingerprint stay.
- "Read the pick" and "Film the Short" have names of their own, though they share a stage with another command.
- Times are times with a zone, not text, so a damaged one is refused.
- `continues` names the first question with the same words, whose text is always whole.
- "the show's own" rule is listed as not asked when the shape is wrong.
