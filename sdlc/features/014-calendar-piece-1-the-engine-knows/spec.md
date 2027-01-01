<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/calendar.md#rules-for-every-piece,docs/calendar.md#facts-the-plan-must-not-guess,docs/calendar.md#piece-1@45055ca -->
## Summary
The engine will compute and carry the viewer’s calendar day in the fact sheet and each saved script, validate at most one calendar card in the last segment but one, and keep calendar segments out of Shorts. The upright Short’s closing screen will show the default or show-provided calendar page with a date heading, while calendar-free sets and earlier scripts keep their current behaviour.

## Behaviour
1. Given `write.collect` is called when the UTC clock reads `2027-01-01T20:17Z`, when it returns, then `fact_sheet["day"]` is `"2027-01-02"`.
2. Given `write.collect` is called when the UTC clock reads `2027-01-02T01:29Z`, when it returns, then `fact_sheet["day"]` is `"2027-01-02"`.
3. Given `write.collect` is called when the UTC clock reads `2027-12-31T20:17Z`, when it returns, then `fact_sheet["day"]` is `"2028-01-01"`.
4. Given a passing script for a fact sheet produced by any of the runs in criteria 1–3, when `write._story` saves `script.json`, then the saved script’s top-level `day` equals that fact sheet’s `day`.
5. Given a model answer contains a top-level `day` that differs from the fact sheet’s `day`, when `write._story` saves the passing script, then the saved script’s `day` is the fact sheet’s `day`, not the model’s value.
6. Given a script with two calendar cards, when `scripts._shape` runs, then its problems include `a set has one calendar at most`.
7. Given a script with one calendar card outside the last segment but one, when `scripts._shape` runs, then its problems include `segment {i}: the calendar belongs in the last segment but one`, with `{i}` the calendar segment’s index.
8. Given a script with exactly one calendar card in the last segment but one and 6 to 9 segments in total, when `scripts._shape` runs, then no calendar problem and no segment-count problem is returned.
9. Given an otherwise valid script with no calendar card, when `scripts._shape` runs, then no problem mentions the calendar.
10. Given a calendar card whose `good` or `avoid` text exceeds the show’s existing card-width limit, when `scripts.check` runs, then at least one problem is returned.
11. Given a script with a top-level `day` and no calendar card, when `scripts.check` runs, then no problem is returned for the top-level `day`.
12. Given a clip from the calendar segment, when `short.problem` judges it, then it returns `part {part}, lines {from} to {to}: the calendar is on the closing screen`.
13. Given the model ranks a clip from the calendar segment, when `short.choose` returns, then no returned clip’s `part` is the calendar segment.
14. Given a script with a calendar segment, when `short.by_rule` returns, then none of its clips has `part` equal to the calendar segment.
15. Given a hand-written `script["short"]` includes a clip from the calendar segment, when `short.cut` returns, then no segment in the returned script is the calendar segment.
16. Given a script with a calendar segment, when `short.prompt` returns, then no line text from the calendar segment appears and the other parts keep their original `Part {n}` labels.
17. Given a script with a calendar segment, when `short.cut` returns, then the returned dict’s `calendar` key equals that segment’s card.
18. Given a script with no calendar segment, when `short.cut` returns, then the returned dict has no `calendar` key.
19. Given `short.EDGES` is read, when it is compared with `(0.35, 0.0, 4.0)`, then it is equal.
20. Given a show with `short = 45` and a script returned by `short.cut`, when `short.length` is called, then the result is at most `45.0` seconds.
21. Given `tall.heading("2027-01-02")` is called, when it returns, then the result is `"SATURDAY 2 JANUARY"`.
22. Given `tall.heading(None)` is called, when it returns, then the result is `"TODAY'S CALENDAR"`.
23. Given `tall.heading("")` is called, when it returns, then the result is `"TODAY'S CALENDAR"`.
24. Given `tall.PAGE` is read, when it is compared with `(880, 360)`, then it is equal.
25. Given `tall.Short.HEADER` is read, when it is compared with `(190, 44, 44)`, then it is equal.
26. Given a calendar card and a day, when `tall.Short.page(card, day)` is called, then the returned image has mode `"RGBA"` and size `PAGE`.
27. Given a calendar card whose `good` and `avoid` texts are each 30 letters, when `tall.Short.page(card, day)` draws them, then every drawn text box lies inside `PAGE`, and the page draws `GOOD FOR` with the good text and `AVOID` with the avoid text.
28. Given a calendar card and day `"2027-01-02"`, when `tall.Short.page(card, day)` draws its header, then the header band is filled with `Short.HEADER` and contains `tall.heading(day)`.
29. Given a calendar card and a missing or empty day, when `tall.Short.page(card, day)` draws its header, then it contains `"TODAY'S CALENDAR"`.
30. Given a script with `calendar`, when `tall.Short(script).frame(t)` is called at the closing screen, then the question is drawn in `BAND`, the page image starts at y=300, and the full-show strip `The full show is on our channel, {NAME}` is drawn below the page and extends down to y=760.
31. Given a script with `calendar`, when `tall.Short(script).frame(t)` is called at the closing screen, then the caption from the second line of `end_card` is still drawn.
32. Given a script without `calendar`, when `tall.Short(script).frame(t)` is called at the closing screen, then no page and no full-show strip are drawn, and the question is drawn in `CARD`.
33. Given a show’s `Short` subclass overrides `page`, when `tall.Short(script).frame(t)` reaches the closing screen with a calendar, then the overridden page is used.
34. Given the repository test suite, when it is run, then no test is removed and all tests pass; `tests/test_write.py` names `day` among the fact-sheet keys and `tests/test_short.py` expects the Short’s closing to be `4.0` seconds.

## Interfaces

### `vdlc_shows/write.py`
- `def collect(show: Show, topic: dict, note: str) -> dict:` unchanged signature; the returned fact sheet adds `"day": str` in `YYYY-MM-DD` form, computed from `fetched` plus 4 hours in UTC.
- `def _story(show: Show, picked: dict, root: Path, made: Path) -> int:` unchanged signature; each saved passing `script.json` gets top-level `"day": str` from the fact sheet after the checks pass.

### `vdlc_shows/scripts.py`
- `def _shape(script: dict, cards: dict, hook: int) -> list[str]:` unchanged signature; returns the exact calendar problems `a set has one calendar at most` and `segment {i}: the calendar belongs in the last segment but one`.

### `vdlc_shows/short.py`
- `EDGES: tuple[float, float, float] = (0.35, 0.0, 4.0)`.
- `def problem(show: Show, script: dict, clip: object) -> str:` unchanged signature; returns `{name}: the calendar is on the closing screen` for a clip from the calendar segment.
- `def by_rule(show: Show, script: dict) -> list[dict]:` unchanged signature; never returns a calendar-segment clip.
- `def prompt(show: Show, script: dict) -> str:` unchanged signature; omits the calendar segment’s line text while other parts keep their original numbers.
- `def cut(show: Show, script: dict) -> dict:` unchanged signature; when the source script has a calendar segment, the returned script includes `"calendar"` with that segment’s calendar card; when it has none, the returned dict has no `"calendar"` key.

### `vdlc_shows/tall.py`
- `PAGE = (880, 360)`.
- `def heading(day: str | None) -> str:` returns `SATURDAY 2 JANUARY` for `"2027-01-02"`, and `TODAY'S CALENDAR` for `None` or `""`.
- `class Short:` new class attribute `HEADER = (190, 44, 44)`.
- `def page(self, card: dict, day: str | None) -> Image.Image:` new method on `Short`; `card` is the calendar card `{"type": "calendar", "good": str, "avoid": str}`.
- `def frame(self, t: float) -> Image.Image:` unchanged signature; uses `script["calendar"]` and `script.get("day")` when present.
- `def __init__(self, script: dict):` unchanged signature; accepts an optional `calendar` card and top-level `day` in `script`.

### Show `stage.py`
- A show’s `Short` subclass may override `def page(self, card: dict, day: str | None) -> Image.Image:` to draw its own page; otherwise it inherits `vdlc_shows.tall.Short.page`.

## Out of scope
- A calendar that stays in a corner, or a calendar at the start of a set.
- A new package for the runs.
- Workflow changes apart from the engine’s version.
- `docs/example-run`.
- Changing the 6 to 9 segment count, the existing card-width rules, or the existing Short selection order beyond excluding calendar segments.
- Adding a spoken calendar to the Short.
- Migrating earlier scripts or adding a `day` to `docs/example-run`.
- New documentation pages beyond updating the existing `README.md` and `docs/vdlc-shows.md` as named by the approved design.

## Open questions
- The maximum length of a calendar text is not fixed; assumption: the show’s existing card-width checks define “too long”, and a 30-letter text must fit the default page.
- The exact green and red RGB values for `GOOD FOR` and `AVOID` are not given; assumption: the default page may use any legible green and red, and tests assert the labels and layout rather than exact RGB values.
- Whether a show’s own page must use `Short.HEADER`; assumption: it may draw its own look, while the default page uses `HEADER`.
- Whether a show must add `calendar` to `checks.CARDS`; assumption: shows that use calendars declare the card there, and this piece only adds count and place validation for a declared calendar card.
- Whether an earlier script with a top-level `day` but no calendar needs migration; assumption: it stays as it is, since a missing calendar is allowed and a top-level `day` is not checked as a number.
- The exact segment index in the placement error is not stated as 0- or 1-based; assumption: use the same 1-based numbering as `Part {n}` in prompts and messages.
