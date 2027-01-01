# The tear-off calendar

Near the end of every show the screen becomes a page of a tear-off calendar, with something the day is good for and something
to avoid, as on the traditional Chinese one (宜 and 忌). Both are jokes about the day's story. In the Chinese show a real entry of the almanac
stands above each joke. It gives every episode the same small ritual, and the Short ends on the page too, without a date.
It is built in 2 pieces, in order: the engine, then the two shows.

## Rules for every piece

- **The page is a card.** A segment may have the card `{"type": "calendar", "good": "...", "avoid": "..."}`. So its lines get their voice, captions, laughs, times and fact check as every other segment's do.
- **Where it stands**: a set has at most one, in its last segment but one, so the closing question still comes last. It counts as one of the 6 to 9 segments, and the set keeps its length.
- **A missing calendar is never a reason to refuse a set.** A wrong one is: a second one, another place, a text that is too long.
- **The jokes are about the day's story.** Never advice on health, money, betting, travel safety or religion, and nothing about death, illness or having children.
- **The date is drawn by code**, never written by the model. It is the morning after the evening run: `fetched` plus 4 hours, in UTC. The run starts at about 20:17 or 21:17 UTC and often hours late, so both 20:17 and 01:29 give the day the viewer sees it.
- **The Short** never plays the calendar segment. Its closing screen shows the page in silence, and has no date, because people find a Short for weeks.
- **Earlier episodes stay as they are**: a script without a calendar or a `day` is checked, filmed and cut as before.
- **Our own drawing**, in code, in each show's colours: no product's design, no quotation, no logo.
- **Never in scope**: a calendar that stays in a corner, a calendar at the start, a new package for the runs, the workflows apart from the engine's version, and `docs/example-run`.

## Facts the plan must not guess

Read from the code and tried on 2027-01-01. Use these exactly.

- `write.collect` makes the fact sheet, and `write._story` saves `script.json`. `scripts.tidy` keeps only the fields it knows, so a `day` from the model is dropped.
- `scripts.texts` reads `title`, `logline`, `end_card` and the segments, so a `day` at the top of a script is not checked as a number. Inside a card it would be refused.
- A show's `checks.CARDS` says which cards it has: `scripts._shape` and `scripts.tidy` follow it. A width counts a Chinese character as two.
- `short.problem` judges every clip, also those of a list written by hand; `short.by_rule` gives the clips of the fixed rule; `short.prompt` shows the model the set; `short.cut` makes the Short. `short.EDGES` is used by `short.py`, `tall.py` and `film.py`.
- `tall.Short.frame` draws the closing screen: `_question` in `CARD` (from 300 to 760), the show's name in `BAND`, and the second line of `end_card` in the caption. `block` fits a text into a box.
- Shorts are English only, on both shows.
- Measured on the 30 English episodes: a Short has 1.7 jokes after the news on average. A spoken calendar of 8 seconds leaves 1.2, and some Shorts none. One more second of closing screen costs almost nothing (1.7 to 1.6).
- `tests/test_write.py`, `test_the_facts_are_the_shows_with_the_pitch_beside_them`, names every key of the fact sheet; `tests/test_short.py` has one length with the closing 3 seconds written out. Both are updated, and no test is removed.

## Done

## Piece 1: The engine knows the calendar

One phase. Targets: `vdlc_shows/write.py`, `vdlc_shows/scripts.py`, `vdlc_shows/short.py`, `vdlc_shows/tall.py`, their tests in `tests/`, `README.md`, `docs/vdlc-shows.md`.

- `write.collect` adds `"day": "YYYY-MM-DD"` to the fact sheet: `fetched` plus 4 hours. `_story` copies it to the top of the script as `day`, after the checks passed.
- `scripts.py`, in the shape: two calendars give `a set has one calendar at most`, and one in another place gives `segment {i}: the calendar belongs in the last segment but one`. A set without one passes.
- `short.problem` refuses a clip of a calendar segment: `{name}: the calendar is on the closing screen`. `by_rule` never gives one, and `prompt` leaves that part's text out while the other parts keep their numbers.
- `short.cut` puts the card of the calendar segment in the Short's script as `calendar`, when there is one.
- `short.EDGES` ends in 4.0 instead of 3.0, for every Short, so there is time to read.
- `tall.Short`: with `script["calendar"]`, the closing screen is, from top to bottom, the question in `BAND`; a page with the heading `TODAY'S CALENDAR` in the class's new colour `PAGE` (190, 44, 44), a green `GOOD FOR` and a red `AVOID` with their texts beside them; then `The full show is on our channel, {NAME}`. The caption stays. Without a calendar the closing screen stays as it is.
- Tests: the day at 20:17, at 01:29 and on 31 December; the places of a calendar; none at all; the clips of the model, of the rule and of a hand-written list; the closing screen with and without one, with texts of 30 letters inside the page; a Short of at most 45 seconds.

## Piece 2: The two shows have the page

In `yang_film_studio`, by hand, with the engine's version moved to piece 1. Targets: `checks.py`, `prompts.py`, `stage.py` and the tests of both shows, `shows/sports-daily/almanac.json`, the READMEs, `docs/vdlc-shows.md`, and the engine's version in the four workflows.

- `CARDS` gets `"calendar": {"good": 30, "avoid": 30}`; in Bounce Back also `"yi?": 8, "ji?": 8`. `describe` says it in words for the script book.
- **The prompts** ask for it in the last segment but one: one or two lines, about 8 seconds, ending on a laugh. The host tears off the page and reads both out. What is good and what to avoid must be funny without having seen the rest, because the Short shows them alone. In English the host never explains the tradition.
- **The page**, drawn where the card is: weekday and month on top, the day as a large number on the left, `GOOD FOR` and `AVOID` on the right, `Just for fun` small at the bottom. The old page comes away in the first half second. Red for Max, green for Norbert. Without a `day` it says `TODAY` and has no number.
- **The Chinese page** has 宜 and 忌, each with the real entry large and Max's joke under it, and 仅供娱乐 at the bottom. Max says the entry in plain words, then the joke.
- **`almanac.json`** holds, for each day of 2027 and 2028, the entries under 宜 and 忌, made once with [lunar-python](https://github.com/6tail/lunar-python) 1.5.2 (MIT licence). Nothing new is installed for a run. It keeps only these everyday ones: 出行 移徙 入宅 开市 交易 纳财 嫁娶 订盟 理发 会亲友 裁衣 安床 沐浴 扫舍 动土 修造 作灶 栽种 伐木 掘井 入学. A day without one of each is left out: 162 of the 731. On such a day, and after 2028, the Chinese page has only the jokes.
- The Chinese prompt lists the day's entries. The check refuses an entry that isn't in the day's list, and a page without them on a day that has them. Printed calendars differ, so nobody is told that ours is the only right one.
- Tests: each show's page with and without a day; the longest texts inside it; the Chinese page with and without entries; a wrong entry refused; every earlier episode still passes.
- Before the merge, one full video and one Short of each show, and one Chinese video, are filmed from a finished set with a calendar added, and looked at.

After two weeks: keep it if people mention it in the comments or watch to the end more often, otherwise take it out of the prompts.
