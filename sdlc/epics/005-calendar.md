# The tear-off calendar: status

Design: [`docs/calendar.md`](../../docs/calendar.md) · Base branch: `main` · State: in progress

| Piece | Repository | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- | :-- |
| 1: The engine knows the calendar | .vdlc-shows | `014-calendar-piece-1-the-engine-knows` | [109](https://github.com/ly2xxx/.vdlc-shows/issues/109) | [114](https://github.com/ly2xxx/.vdlc-shows/pull/114) | merged |
| 2: The two shows have the page | yang_film_studio | none, by hand | none | | building |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Deviations

Piece 1: no card limit of its own, because the engine already checks each field of a card; the calendar is found by one public helper, `scripts.calendars`, and all clips are refused in one place, `short.problem`.

## Next

Piece 2. The owner approved the design on 2027-01-01 and wants each piece merged when green.
