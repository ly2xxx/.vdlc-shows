<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/calendar.md#rules-for-every-piece,docs/calendar.md#facts-the-plan-must-not-guess,docs/calendar.md#piece-1@cc4c8fd -->
## Approach
Carry a code-computed `day` from `write.collect` into every saved script, validate a declared calendar card’s count and position in `scripts._shape`, keep calendar parts out of every Short path while carrying the card into `short.cut`, then add `tall.heading`, `tall.PAGE`, `Short.HEADER` and `Short.page` so the upright closing screen draws the page between the question and the full-show strip without changing a calendar-free Short.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| A run’s fact sheet and script carry the viewer’s calendar day for a run at 20:17 UTC, at 01:29 UTC, and across 31 December. | 1–5 | Phase 1 |
| A set with two calendars is refused, a calendar outside the last segment but one is refused with its place, a calendar text that is too long is refused, and a set with no calendar passes. | 6–11 | Phase 2 |
| A calendar segment is never taken from the model’s clips, the fixed rule, or a hand-written Short list, and the Short’s prompt leaves out that part’s text while the other parts keep their numbers. | 12–16 | Phase 3 |
| The heading gives the uppercase date such as `SATURDAY 2 JANUARY`, and `TODAY'S CALENDAR` for a missing or empty day. | 21–23 | Phase 4 |
| The Short’s closing screen is unchanged without a calendar; with one it shows the page between the question and the full-show strip, keeps the caption, uses a show’s own page when provided, fits a 30-letter text inside the page, and the Short stays at most 45 seconds. | 17–20, 24–33 | Phase 3 (calendar key, `EDGES`, length), Phase 4 (page and closing screen) |
| The existing tests still pass. | 34 | Phases 1–4 |

## Phase 1: The calendar day in write
<!-- phase: 1 -->
<!-- targets: vdlc_shows/write.py, tests/test_write.py -->
<!-- frozen: vdlc_shows/scripts.py, vdlc_shows/short.py, vdlc_shows/tall.py, tests/test_scripts.py, tests/test_short.py, tests/test_tall.py -->

**Goal:** `write.collect` adds the viewer’s `YYYY-MM-DD` day from `fetched` plus four UTC hours, and every passing saved `script.json` carries that day rather than the model’s value.

**Changes:**
- `vdlc_shows/write.py`: add module-level helper `def _day(fetched: str) -> str:` returning `(dt.datetime.strptime(fetched, "%Y-%m-%dT%H:%MZ") + dt.timedelta(hours=4)).strftime("%Y-%m-%d")`.
- `vdlc_shows/write.py`, `collect`: compute `fetched = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")` once, then return `{"fetched": fetched, "day": _day(fetched), "rule": RULE, "story": story} | show.module("sources").facts(topic)`. Keep the existing `story` construction and the existing source facts union.
- `vdlc_shows/write.py`, `_story`: after `scripts.check(show, script, facts, language)` returns no problems and immediately before `_save(made / "script.json", script)`, assign `script["day"] = facts["day"]`. Do not read or preserve a top-level `day` from the model answer.
- `tests/test_write.py`: update `test_the_facts_are_the_shows_with_the_pitch_beside_them` so its expected fact-sheet keys include `"day"`; assert `facts["day"] == write._day(facts["fetched"])` and that it matches `%Y-%m-%d`.
- `tests/test_write.py`: add `test_the_day_is_four_hours_after_the_run(monkeypatch, clock, expected)` parametrized with `("2027-01-01T20:17:00+00:00", "2027-01-02")`, `("2027-01-02T01:29:00+00:00", "2027-01-02")`, `("2027-12-31T20:17:00+00:00", "2028-01-01")`. Monkeypatch `write.dt.datetime` with a `dt.datetime` subclass whose `now(cls, tz=None)` returns the fixed instant, call `write.collect` with a minimal show whose `module("sources").facts(topic)` returns `{}`, and assert `result["day"] == expected`.
- `tests/test_write.py`: add `test_the_saved_script_carries_the_fact_sheets_day(desk, tmp_path)` following the existing `desk` pattern used by `test_write_makes_a_book_in_each_language`: run one English story whose model answer includes a top-level `"day": "1999-01-01"`, read the produced `script.json`, and assert its `day` is the fact sheet’s `day` (`YYYY-MM-DD`) and is not `"1999-01-01"` when the fact sheet day differs.

**Definition of done:**
- [ ] `tests/test_write.py`, `test_the_day_is_four_hours_after_the_run`: proves spec behaviours 1–3 with the three fixed UTC clocks and exact `day` strings.
- [ ] `tests/test_write.py`, `test_the_saved_script_carries_the_fact_sheets_day`: proves spec behaviours 4–5 by reading the saved `script.json` and checking the saved `day` equals the fact sheet’s `day`, not the model’s.
- [ ] `tests/test_write.py`, `test_the_facts_are_the_shows_with_the_pitch_beside_them`: still names every fact-sheet key and now includes `day`.

**Verify:**
```bash
python -m pytest tests/test_write.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Calendar count and place in the shape
<!-- phase: 2 -->
<!-- targets: vdlc_shows/scripts.py, tests/test_scripts.py, tests/fixtures/show/checks.py -->
<!-- frozen: vdlc_shows/write.py, vdlc_shows/short.py, vdlc_shows/tall.py, tests/test_write.py, tests/test_short.py, tests/test_tall.py -->

**Goal:** `scripts._shape` rejects two calendars and one calendar outside the last segment but one with the exact messages, rejects a too-long calendar `good` or `avoid` text through the show’s card-width rule, and still passes a set with no calendar.

**Changes:**
- `vdlc_shows/scripts.py`: add helper `def _calendar_parts(segments: object) -> list[int]:`; return `[]` unless `segments` is a list, otherwise return the 1-based indexes `i` where `isinstance(segment, dict)` and `isinstance(segment.get("card"), dict)` and `segment["card"].get("type") == "calendar"`.
- `vdlc_shows/scripts.py`: add helper `def _card_limit(cards: dict, name: str) -> int | None:`; accept `cards.get(name)` as an `int` limit or as a dict with an integer `"width"` key, returning `None` otherwise.
- `vdlc_shows/scripts.py`, `_shape`: after the existing segment-count check, compute `parts = _calendar_parts(segments)` using the same `segments` list already read by `_shape`. If `len(parts) > 1`, append exactly `a set has one calendar at most`. If `len(parts) == 1` and the segment count is at least 2 and `parts[0] != len(segments) - 1`, append exactly `segment {i}: the calendar belongs in the last segment but one` with `{i}` the 1-based calendar segment index. If there is no calendar, append no calendar problem.
- `vdlc_shows/scripts.py`, `_card`: after the existing card structure problems, when `card` is a dict with `card.get("type") == "calendar"`, validate `good` and `avoid` with `scripts._text(card.get(key), f"{where}.{key}", limit)` where `limit = _card_limit(cards, "calendar")`. This makes an over-width text return at least one problem; it must not reject a set with no calendar.
- `tests/fixtures/show/checks.py`: add `"calendar": {"width": 60}` to `CARDS`, so the fixture show declares the calendar card with an existing-width style limit. Do not change other card specs.
- `tests/test_scripts.py`: add `test_two_calendars_are_refused`, building a script with two calendar cards and asserting `a set has one calendar at most` is in `scripts._shape(script, cards, hook)`.
- `tests/test_scripts.py`: add `test_a_calendar_out_of_place_is_named`, using a script with 7 segments and one calendar in segment 2, asserting exactly `segment 2: the calendar belongs in the last segment but one`.
- `tests/test_scripts.py`: add `test_one_calendar_in_the_last_segment_but_one_passes`, using 6 to 9 segments with one calendar at `len(segments) - 1` (1-based), asserting no problem contains `calendar` and no segment-count problem is returned.
- `tests/test_scripts.py`: add `test_a_set_without_a_calendar_passes`, asserting no problem mentions `calendar`.
- `tests/test_scripts.py`: add `test_a_long_calendar_text_is_refused`, using the fixture `show` and a calendar card whose `good` is `"x" * 61`, calling `scripts.check(show, script, facts, "en")`, and asserting at least one problem is returned.
- `tests/test_scripts.py`: add `test_a_top_level_day_is_not_a_problem`, with top-level `"day": "2027-01-02"` and no calendar card, asserting `scripts.check(...)` returns no problem for `day`.

**Definition of done:**
- [ ] `tests/test_scripts.py`, `test_two_calendars_are_refused`: proves spec behaviour 6 with the exact message.
- [ ] `tests/test_scripts.py`, `test_a_calendar_out_of_place_is_named`: proves spec behaviour 7 with the 1-based segment index in the exact message.
- [ ] `tests/test_scripts.py`, `test_one_calendar_in_the_last_segment_but_one_passes`: proves spec behaviour 8.
- [ ] `tests/test_scripts.py`, `test_a_set_without_a_calendar_passes`: proves spec behaviour 9.
- [ ] `tests/test_scripts.py`, `test_a_long_calendar_text_is_refused`: proves spec behaviour 10 using the fixture show’s `CARDS["calendar"]["width"]`.
- [ ] `tests/test_scripts.py`, `test_a_top_level_day_is_not_a_problem`: proves spec behaviour 11.

**Verify:**
```bash
python -m pytest tests/test_scripts.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: The Short never plays the calendar
<!-- phase: 3 -->
<!-- targets: vdlc_shows/short.py, tests/test_short.py -->
<!-- frozen: vdlc_shows/write.py, vdlc_shows/scripts.py, vdlc_shows/tall.py, vdlc_shows/film.py, tests/test_write.py, tests/test_scripts.py, tests/test_tall.py -->

**Goal:** every Short path excludes the calendar segment, the prompt omits its lines without renumbering other parts, `cut` carries `calendar`, and `EDGES` gives every Short a 4.0-second closing screen.

**Changes:**
- `vdlc_shows/short.py`: change `EDGES` to exactly `(0.35, 0.0, 4.0)`.
- `vdlc_shows/short.py`: add helper `def _calendar_part(script: dict) -> int | None:` returning the 1-based index of the first segment whose `card` is a dict with `type == "calendar"`, or `None`. Reuse it in the functions below.
- `vdlc_shows/short.py`, `problem`: when `_calendar_part(script)` equals `clip.get("part")`, return exactly `f"part {clip.get('part')}, lines {clip.get('from')} to {clip.get('to')}: the calendar is on the closing screen"` before any other clip checks.
- `vdlc_shows/short.py`, `by_rule`: compute `calendar = _calendar_part(script)` and filter its returned clips so no clip has `part == calendar`; return the remaining clips.
- `vdlc_shows/short.py`, `choose`: after `_choose` returns `(clips, how, why)`, remove any clip whose `part` equals `_calendar_part(script)` before returning. If that leaves no model clip, let the existing rule fallback run; `by_rule` already filters.
- `vdlc_shows/short.py`, `prompt`: when building the prompt, skip the calendar part’s line text entirely. Other parts keep their existing `Part {n}` labels and original numbers; do not renumber after the skipped part.
- `vdlc_shows/short.py`, `cut`: compute `calendar = _calendar_part(script)` and the card `script["segments"][calendar - 1]["card"]` when present. Filter hand-written `script.get("short", [])` clips so no clip has `part == calendar`. Build the returned script only from the remaining clips. If a calendar exists, set `out["calendar"] = card`; if not, ensure `"calendar"` is absent from `out` (use `out.pop("calendar", None)`).
- `tests/test_short.py`: update the existing length assertion that writes the Short’s closing screen as `3.0` seconds to `4.0`; do not remove or rename the test.
- `tests/test_short.py`: add `test_the_short_edges_end_at_four`, asserting `short.EDGES == (0.35, 0.0, 4.0)`.
- `tests/test_short.py`: add `test_problem_names_the_calendar_clip`, using `a_set()` and setting `script["segments"][-2]["card"] = {"type": "calendar", "good": "g", "avoid": "a"}`, then asserting `short.problem(show, script, clip(calendar_part, 1, 1)) == f"part {calendar_part}, lines 1 to 1: the calendar is on the closing screen"`.
- `tests/test_short.py`: add `test_the_model_cannot_pick_the_calendar`, using the existing `model` fixture to rank the calendar part first, then asserting no returned clip from `short.choose(show, script)[0]` has `part == calendar_part`.
- `tests/test_short.py`: add `test_the_rule_never_picks_the_calendar`, asserting no clip from `short.by_rule(show, script)` has `part == calendar_part`.
- `tests/test_short.py`: add `test_the_prompt_leaves_out_the_calendar_lines`, putting unique text such as `"CALENDAR SECRET"` in the calendar segment, asserting `"CALENDAR SECRET" not in short.prompt(show, script)` and that other parts keep their `Part {n}` labels.
- `tests/test_short.py`: add `test_cut_keeps_the_calendar_card_and_drops_its_clip`, with a hand-written `script["short"]` containing the calendar part and another part; assert `out["calendar"] == card`, `names(out)` contains no calendar part, and `"calendar" not in short.cut(show, script_without_calendar)`.
- `tests/test_short.py`: add `test_a_short_with_a_calendar_is_at_most_45_seconds`, using the existing `show` fixture with `short = 45`, asserting `short.length(short.cut(show, script)) <= 45.0`.

**Definition of done:**
- [ ] `tests/test_short.py`, `test_problem_names_the_calendar_clip`: proves spec behaviour 12 with the exact message.
- [ ] `tests/test_short.py`, `test_the_model_cannot_pick_the_calendar`: proves spec behaviour 13.
- [ ] `tests/test_short.py`, `test_the_rule_never_picks_the_calendar`: proves spec behaviour 14.
- [ ] `tests/test_short.py`, `test_cut_keeps_the_calendar_card_and_drops_its_clip`: proves spec behaviours 15, 17 and 18.
- [ ] `tests/test_short.py`, `test_the_prompt_leaves_out_the_calendar_lines`: proves spec behaviour 16.
- [ ] `tests/test_short.py`, `test_the_short_edges_end_at_four`: proves spec behaviour 19.
- [ ] `tests/test_short.py`, `test_a_short_with_a_calendar_is_at_most_45_seconds`: proves spec behaviour 20.
- [ ] The existing `tests/test_short.py` length assertion now expects the 4.0-second closing screen, and no test is removed.

**Verify:**
```bash
python -m pytest tests/test_short.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: The calendar page and closing screen
<!-- phase: 4 -->
<!-- targets: vdlc_shows/tall.py, tests/test_tall.py, README.md, docs/vdlc-shows.md -->
<!-- frozen: vdlc_shows/write.py, vdlc_shows/scripts.py, vdlc_shows/short.py, vdlc_shows/film.py, tests/test_write.py, tests/test_scripts.py, tests/test_short.py -->

**Goal:** `tall.heading` gives the uppercase date or `TODAY'S CALENDAR`, the default page is `RGBA` at `PAGE`, and a Short with `calendar` draws that page between a `BAND` question and the full-show strip while a Short without one is unchanged.

**Changes:**
- `vdlc_shows/tall.py`: add `import datetime as dt` if it is not already imported. Add module constant `PAGE = (880, 360)`.
- `vdlc_shows/tall.py`: add `def heading(day: str | None) -> str:`. For `None` or `""`, return exactly `"TODAY'S CALENDAR"`. Otherwise parse with `dt.date.fromisoformat(day)`, then return `f"{date.strftime('%A').upper()} {date.day} {date.strftime('%B').upper()}"`.
- `vdlc_shows/tall.py`, `Short`: add class attribute `HEADER = (190, 44, 44)`. Use module-local green `(0, 128, 0)` and red `(180, 0, 0)` for the default page labels; these exact RGBs are not asserted by the spec.
- `vdlc_shows/tall.py`, `Short`: add `def page(self, card: dict, day: str | None) -> Image.Image:`. Create `img = Image.new("RGBA", PAGE, (255, 255, 255, 255))`; draw a header rectangle from `(0, 0)` to `(PAGE[0], 80)` filled with `self.HEADER`; draw `heading(day)` inside `(24, 12, PAGE[0] - 24, 68)` with white fill using `self.block`; draw `GOOD FOR` at `(24, 110, 200, 170)` in green; draw `str(card.get("good", ""))` in `(220, 110, PAGE[0] - 24, 210)` in black; draw `AVOID` at `(24, 230, 200, 290)` in red; draw `str(card.get("avoid", ""))` in `(220, 230, PAGE[0] - 24, 330)` in black. All boxes are inside `PAGE`.
- `vdlc_shows/tall.py`, `Short.__init__`: after the existing assignments, store `self.calendar = script.get("calendar")` and `self.day = script.get("day")`.
- `vdlc_shows/tall.py`, `Short._question`: draw the question in `self.BAND` when `self.calendar` is truthy, otherwise keep the existing `self.CARD` fill.
- `vdlc_shows/tall.py`, `Short.frame`: at the closing screen, when `self.calendar` is truthy, call `page = self.page(self.calendar, self.day)`, paste it at `(0, 300)` using `img.paste(page, (0, 300), page)`, then draw exactly `f"The full show is on our channel, {self.NAME}"` with `self.block` in the box `(0, 660, img.width, 760)` using `self.BAND`. Keep the existing `_caption` call unchanged. When `self.calendar` is falsy, do not call `page`, do not paste a page and do not draw the full-show strip.
- `README.md`: in the Shorts section, add one short paragraph stating that a set may have one calendar card in the last segment but one, the Short never plays it, and the closing screen shows the page silently with the date heading.
- `docs/vdlc-shows.md`: add the same calendar/Short note in the existing Shorts or calendar-adjacent section, naming `calendar`, `day`, `tall.PAGE` and `tall.heading`.
- `tests/test_tall.py`: add `test_the_heading_is_the_uppercase_day`, asserting `tall.heading("2027-01-02") == "SATURDAY 2 JANUARY"`.
- `tests/test_tall.py`: add `test_the_heading_without_a_day`, asserting both `tall.heading(None)` and `tall.heading("")` equal `"TODAY'S CALENDAR"`.
- `tests/test_tall.py`: add `test_the_page_size_and_mode`, using the fixture show’s `Short`, asserting `page.mode == "RGBA"` and `page.size == tall.PAGE` for a calendar card and day `"2027-01-02"`.
- `tests/test_tall.py`: add `test_a_30_letter_text_stays_inside_the_page`, monkeypatching the fixture `Short.block` to record `(text, box, fill)`; call `page(card, "2027-01-02")` with `"A" * 30` for both `good` and `avoid`; assert every recorded `box` satisfies `0 <= left < right <= 880` and `0 <= top < bottom <= 360`; assert recorded texts include `GOOD FOR`, the good text, `AVOID`, and the avoid text.
- `tests/test_tall.py`: add `test_the_header_is_the_page_heading`, calling `page` and asserting pixel `(0, 0)[:3] == tall.Short.HEADER` and a recorded block text includes `tall.heading(day)`.
- `tests/test_tall.py`: add `test_the_closing_screen_with_a_calendar`, using the existing closing-screen time pattern in this test file; subclass or monkeypatch `Short.page` to return a marker image, call `frame(t)`, and assert the marker is at y=300, the question block fill is `Short.BAND`, the full-show strip text/box ends at y=760, and `_caption` was still called.
- `tests/test_tall.py`: add `test_the_closing_screen_without_a_calendar_is_unchanged`, using a `Short` whose `page` raises if called; assert no page is pasted, no full-show strip text is drawn, and the question block fill is `Short.CARD`.
- `tests/test_tall.py`: add `test_a_show_draws_its_own_page`, subclassing the fixture `Short` with `page` returning a marker image; assert `frame(t)` uses that marker at the closing screen with a calendar.

**Definition of done:**
- [ ] `tests/test_tall.py`, `test_the_heading_is_the_uppercase_day`: proves spec behaviour 21.
- [ ] `tests/test_tall.py`, `test_the_heading_without_a_day`: proves spec behaviours 22–23.
- [ ] `tests/test_tall.py`, `test_the_page_size_and_mode`: proves spec behaviours 24–26, including `tall.PAGE == (880, 360)` and `Short.HEADER == (190, 44, 44)`.
- [ ] `tests/test_tall.py`, `test_a_30_letter_text_stays_inside_the_page`: proves spec behaviour 27.
- [ ] `tests/test_tall.py`, `test_the_header_is_the_page_heading`: proves spec behaviours 28–29.
- [ ] `tests/test_tall.py`, `test_the_closing_screen_with_a_calendar`: proves spec behaviours 30–31.
- [ ] `tests/test_tall.py`, `test_the_closing_screen_without_a_calendar_is_unchanged`: proves spec behaviour 32.
- [ ] `tests/test_tall.py`, `test_a_show_draws_its_own_page`: proves spec behaviour 33.
- [ ] `README.md` and `docs/vdlc-shows.md` describe the calendar Short rule without adding new documentation pages.

**Verify:**
```bash
python -m pytest tests/test_tall.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The day is computed from the parsed `fetched` string, not from the unrounded clock, so a clock with seconds still yields the same `YYYY-MM-DD`. Phase 1’s fixed-clock tests catch a wrong `+4` or a local-time conversion.
- `scripts._shape` uses 1-based segment indexes in the placement message. Phase 2’s exact `segment 2: ...` assertion catches a 0-based mistake.
- The calendar width check must use the show’s declared card limit. Phase 2’s fixture declaration and 61-letter test catch a missing or non-enforced limit.
- `short.prompt` must skip the calendar lines without renumbering later parts. Phase 3’s prompt test catches a renumbered `Part {n}` or leaked calendar text.
- `short.cut` must both drop calendar clips from hand-written lists and add `calendar` only when a calendar exists. Phase 3’s cut test catches a carried-over clip or a stray key.
- Changing `short.EDGES` to 4.0 changes Short timing. Phase 3’s length test and the updated existing length assertion catch an over-45-second Short or a remaining 3.0 expectation.
- The default page layout must keep 30-letter texts inside `PAGE`. Phase 4’s block-box test catches text boxes that extend past 880×360.
- A calendar-free Short must remain visually unchanged. Phase 4’s no-calendar test catches an accidental page or strip.

## Open questions
- The existing card-width key is assumed to be a dict `"width"` entry, with an integer limit also accepted by `_card_limit`. Phase 2’s fixture declares `"calendar": {"width": 60}` and the long-text test uses 61 characters; if the real show fixture uses another existing shape, `_card_limit` must read that same shape.
- The calendar placement message is assumed to use the same 1-based numbering as `Part {n}`. Phase 2 asserts `segment 2` for a calendar in the second segment.
- The exact green and red RGB values for `GOOD FOR` and `AVOID` are not asserted; the default page uses legible green and red, and Phase 4 tests the labels and layout instead.
- A show’s own `page` may draw its own look; only the default page must use `HEADER`. Phase 4 tests the default header and a subclass override separately.
- A show must declare `calendar` in `checks.CARDS` if it uses calendars. Phase 2 updates the fixture `CARDS` accordingly and does not add declaration logic outside the existing card system.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/014-calendar-piece-1-the-engine-knows/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/014-calendar-piece-1-the-engine-knows`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

