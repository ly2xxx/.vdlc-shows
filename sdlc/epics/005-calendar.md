# The tear-off calendar: status

Design: [`docs/calendar.md`](../../docs/calendar.md) · Base branch: `main` · State: complete

| Piece | Repository | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- | :-- |
| 1: The engine knows the calendar | .vdlc-shows | `014-calendar-piece-1-the-engine-knows` | [109](https://github.com/ly2xxx/.vdlc-shows/issues/109) | [114](https://github.com/ly2xxx/.vdlc-shows/pull/114) | merged |
| 2: The two shows have the page | yang_film_studio | none, by hand | none | [303](https://github.com/ly2xxx/yang_film_studio/pull/303) | merged |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Deviations

Piece 1: no card limit of its own, because the engine already checks each field of a card; the calendar is found by one public helper, `scripts.calendars`, and all clips are refused in one place, `short.problem`.

Piece 2: both shows' longest set is 10 seconds longer, because recent ones came within 2 seconds of the old limit. The owner also asked for three hashtags about the calendar, which are in each `show.toml`.

## Next

Nothing to build. The first real sets with a calendar are those of the evening of 2027-01-01: read their jokes. After two weeks, keep it or take it out of the prompts, as the design says. The owner approved the design on 2027-01-01 and wants each piece merged when green.
