# Run trace: status

Design: [`docs/run-trace.md`](../../docs/run-trace.md) · Base branch: `main` · State: complete

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: The run's notes | `008-run-trace-piece-1-the-run` | [72](https://github.com/ly2xxx/.vdlc-shows/issues/72) | [77](https://github.com/ly2xxx/.vdlc-shows/pull/77) | merged |
| 2: The page in every pull request | `009-run-trace-piece-2-the-page` | [79](https://github.com/ly2xxx/.vdlc-shows/issues/79) | [83](https://github.com/ly2xxx/.vdlc-shows/pull/83) | merged |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Next

Nothing is left to build. The shows use it from the engine commit that their workflows name. [The study guide](../../docs/study-guide.md) says which module has which idea of the book, with the pull requests.

## Deviations and follow-ups

Piece 1 (each with its reason in the [build log](../features/008-run-trace-piece-1-the-run/build-log.md)):

- The exit code alone says whether a command failed: `write` names a problem and still succeeds when a second story passes.
- `private` is a field of the saved span and holds the reason; the question's length and fingerprint stay.
- "Read the pick" and "Film the Short" have names of their own, though they share a stage with another command.
- Times are times with a zone, not text, so a damaged one is refused.
- `continues` names the first question with the same words, whose text is always whole.
- "the show's own" rule is listed as not asked when the shape is wrong.

Piece 2 (each with its reason in the [build log](../features/009-run-trace-piece-2-the-page/build-log.md)):

- The evidence and its two rules are on a span of their own, "Name the facts", not on the try.
- Notes of another run count as unreadable, and a run without any notes has no page.
- `trace` ends with an error when it fails; the workflow turns that into a warning and goes on.
- Each language's job has an artifact of its own, so that English and Chinese don't overwrite each other.
- Fetching the notes for the failure comment may fail without costing the comment.

## Closing checklist

- The first traces of a real evening: look at the page of the next episode of each show.
- The rules are still in Python. Moving them to a file (chapter 7) would be the next step, if one is wanted.
