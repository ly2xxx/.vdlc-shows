<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/calendar.md#rules-for-every-piece,docs/calendar.md#facts-the-plan-must-not-guess,docs/calendar.md#piece-1@e156e05 -->
# Intent: Calendar piece 1 — the engine knows the calendar

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The shows are daily, but the engine has no reliable notion of the day the viewer sees, so a calendar segment can lack its date, sit after the closing question, or be spoken in a Short where there is no room. This costs the shows a trustworthy dated closing page and risks a wrong or malformed calendar reaching a viewer. A missing calendar must never lose an episode, but a wrong one must be refused.

## Outcome
The engine carries the viewer’s day as a code-drawn date, accepts at most one calendar segment in the last segment but one, and allows a set with none. The upright Short never plays a spoken calendar; when a calendar exists, its closing screen shows the page silently with the date in the heading, and the default page draws its heading and `GOOD FOR` / `AVOID` text inside its bounds. A show may draw its own page, and earlier scripts without a calendar or day still work as before.

## Done when
- A run’s fact sheet and script carry the viewer’s calendar day for a run at 20:17 UTC, at 01:29 UTC, and across 31 December.
- A set with two calendars is refused, a calendar outside the last segment but one is refused with its place, a calendar text that is too long is refused, and a set with no calendar passes.
- A calendar segment is never taken from the model’s clips, the fixed rule, or a hand-written Short list, and the Short’s prompt leaves out that part’s text while the other parts keep their numbers.
- The heading gives the uppercase date such as `SATURDAY 2 JANUARY`, and `TODAY'S CALENDAR` for a missing or empty day.
- The Short’s closing screen is unchanged without a calendar; with one it shows the page between the question and the full-show strip, keeps the caption, uses a show’s own page when provided, fits a 30-letter text inside the page, and the Short stays at most 45 seconds.
- The existing tests still pass.

## Not in scope
- A calendar that stays in a corner, or a calendar at the start of a set.
- A new package for the runs.
- Workflow changes apart from the engine’s version.
- `docs/example-run`.

## Open questions
- The maximum length of a calendar text is not fixed here; assumption: the show’s existing card-width checks define “too long”, and a 30-letter text must fit the page.
- Whether a show’s own page must use the new default header colour; assumption: it may draw its own look, while the engine’s default page uses that colour.
- Whether an earlier script with a top-level `day` but no calendar needs migration; assumption: it stays as it is, since a missing calendar is allowed and a top-level `day` is not checked as a number.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/calendar.md#rules-for-every-piece`
- `docs/calendar.md#facts-the-plan-must-not-guess`
- `docs/calendar.md#piece-1`

