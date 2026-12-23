<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-2@9ca2297 -->
## Approach
Build the smallest complete topics-and-scripts stage in four reviewable phases: pure `numbers`/`timing` modules first, then settings plus `topics` and the `find`/`pick` commands, then `scripts` plus the extended `check`, then `write`, the README and project checks. Every phase adds offline pytest coverage against `tests/fixtures/show`, and later phases only depend on the public shapes already fixed by the approved spec.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `topics.py` and `find` list the day's stories: `find` writes `topics.md`, leaving out stories already made, filtering and arranging through `sources.py`, keeping at most 8, laying out `prompts.INTRO`, each story, any optional `above`/`below`, and the `<prefix>-topics` comment, and writes a valid file with no stories too; with nothing else asked it uses every language of the show and today in UTC. | 9–17, 23–24 | 2 |
| `pick` accepts a review body or a `/pick` comment, reads language words only for a show with two languages, and gives the number, languages and note; damaged data raises `ValueError`. | 18–22, 25 | 2 |
| `write` turns a pick into per-language episode folders containing `facts.json`, `script.json` and `check.json`, plus a `made.json` with episode, day, number, marker, books and failures; it uses up to 3 tries per language, leaves no folder for a failed language, warns when the marker is empty, and exits 1 when no book is made. | 26–35 | 4 |
| `scripts.tidy` and `scripts.check` enforce the script shape, `show.seconds`, beats, language rules, `checks.CARDS`, `checks.HOOK`, proof, `checks.problems`, names and adaptations; `numbers` recognises amounts in figures, English words and Chinese numerals and reports invented ones; `timing` gives script length, beats and clock. | 1–8, 36–47 | 1, 3 |
| `check --episode` also checks a script a person changed, `check.MODULES` and `tests/fixtures/show` include the new names, and tests replace `llm.chat_json` offline using the invented show. | 46–48 | 3 |
| The existing tests still pass. | 49–51 | 1–4 |

## Phase 1: Numbers and timing
<!-- phase: 1 -->
<!-- targets: vdlc_shows/numbers.py, vdlc_shows/timing.py, tests/test_numbers.py, tests/test_timing.py -->
<!-- frozen: vdlc_shows/__main__.py, vdlc_shows/check.py, vdlc_shows/llm.py, vdlc_shows/mail.py, vdlc_shows/report.py, vdlc_shows/settings.py, tests/conftest.py, tests/test_check.py, tests/test_llm.py, tests/test_mail.py, tests/test_project.py, tests/test_report.py, tests/test_settings.py -->

**Goal:** `numbers` and `timing` match every approved example and are fully covered by new offline unit tests.

**Changes:**
- `vdlc_shows/numbers.py` (new): add `def numbers(text: str) -> set` and `def invented(text: str, known: set) -> list`.
  - `numbers("")` returns `set()`; `invented("", known)` returns `[]`.
  - Figure parsing: find decimal/integer figures with optional `K`, `M` or `B` suffix. Add the base amount and the multiplied amount, so `4K` contributes both `4` and `4000`.
  - English parsing: recognise number words and phrases including `twenty-one` -> `21`, `nineteen eighty-four` -> `1984`, `half a million` -> `500000`.
  - Chinese parsing: recognise `三万五` -> `35000`, `1亿5000万` -> `150000000`, `两点五` -> `2.5`, `百分之五十` -> `50`.
  - `invented` returns amounts from `numbers(text)` not in `known`, sorted, excluding `0` through `3`; `4K` is satisfied when `4000` is known; `三点一个` is satisfied when either its time form or `3.1` is known.
- `vdlc_shows/timing.py` (new): add:
  - `BEATS: tuple[str, ...] = ("laugh", "applause", "cheer", "groan", "gasp", "shout", "roar", "rimshot", "trombone", "air horn", "error chime", "dial-up")`
  - `def length(script: dict) -> float`: return `0.0` for a missing or invalid script; otherwise use `script.get("lang", "en")`, count English words with `re.findall(r"[A-Za-z0-9']+", text)` or Chinese characters with `[\u3400-\u4dbf\u4e00-\u9fff]`, divide by `2.6` or `4.2`, add `0.35` per line and `0.4` between segments.
  - `def beat_seconds(beat: str) -> float`: `2.2` for `big`, `applause`, `cheer`, `roar`; `1.9` for `trombone`, `dial-up`; `1.6` for `laugh`, `groan`, `shout`; else `1.2`.
  - `def clock(seconds: float) -> str`: round to whole seconds, then return `f"{total // 60}:{total % 60:02d}"`, so `125` gives `2:05`.

**Definition of done:**
- [ ] `tests/test_numbers.py`, `test_figures_and_suffixes`: prove spec 1; assert `numbers("4K") == {4, 4000}` and ordinary figures are present.
- [ ] `tests/test_numbers.py`, `test_english_number_phrases`: prove spec 2; assert `21`, `1984` and `500000` are in the returned sets for the approved examples.
- [ ] `tests/test_numbers.py`, `test_chinese_numerals`: prove spec 3; assert `35000`, `150000000`, `2.5` and `50` are present.
- [ ] `tests/test_numbers.py`, `test_empty_text`: prove spec 4; assert `numbers("") == set()` and `invented("", {1}) == []`.
- [ ] `tests/test_numbers.py`, `test_invented_rules`: prove spec 5; assert `0..3` are ignored, `4K` is satisfied by `{4000}`, and `三点一个` is satisfied by either time or `3.1`.
- [ ] `tests/test_timing.py`, `test_length_english_and_chinese`: prove spec 6; use a tiny two-segment script and assert exact expected float with `pytest.approx`.
- [ ] `tests/test_timing.py`, `test_beat_seconds_and_beats`: prove spec 7; assert each mapping and exact `BEATS` tuple.
- [ ] `tests/test_timing.py`, `test_clock`: prove spec 8; assert `clock(125) == "2:05"`.
- [ ] No CLI check in this phase; tests are pure and need no network, key or services.

**Verify:**
```bash
python -m pytest tests/test_numbers.py tests/test_timing.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Settings, topics, find and pick
<!-- phase: 2 -->
<!-- targets: vdlc_shows/settings.py, vdlc_shows/topics.py, vdlc_shows/__main__.py, tests/fixtures/show/sources.py, tests/fixtures/show/prompts.py, tests/test_settings.py, tests/test_topics.py -->
<!-- frozen: vdlc_shows/numbers.py, vdlc_shows/timing.py, vdlc_shows/check.py, vdlc_shows/llm.py, vdlc_shows/mail.py, vdlc_shows/report.py, tests/conftest.py, tests/fixtures/show/checks.py, tests/fixtures/show/look.py, tests/fixtures/show/show.toml, tests/fixtures/show/stage.py, tests/test_check.py, tests/test_llm.py, tests/test_mail.py, tests/test_numbers.py, tests/test_project.py, tests/test_report.py, tests/test_timing.py -->

**Goal:** A copied invented show can load `min_words`, list topics without a live model, and write and read `topics.md` and pick JSON through `find` and `pick`.

**Changes:**
- `vdlc_shows/settings.py`: add optional `min_words` to `show.toml`, default `0`.
  - Add `Show.min_words: int`.
  - Add `min_words` to the allowed keys in `_problems`.
  - Validation: when present, it must be an `int`, not `bool`, and `>= 0`; otherwise add a `SettingsError.problems` entry and do not raise during `_problems`.
- `vdlc_shows/topics.py` (new):
  - `def made(show: settings.Show, text: str) -> list[str]`: return every text body from `<!-- <show.prefix>-story ... -->` markers; return `[]` when there are none.
  - `def suggest(show: settings.Show, items: list[dict], made: list[str]) -> list[dict]`: if `llm.available()` is false, return `sources.arrange([], items, made)[:8]`; otherwise call `llm.chat_json(prompts.topics(items), show.text_model())`. Catch `llm.LlmError`, `KeyError`, `TypeError`, `ValueError`, and answers without a usable `stories` list, and return `sources.arrange([], items, made)[:8]`. For each raw story, keep only integer item numbers in `1..len(items)`, no duplicate numbers, each number used in one story only, at most 6 numbers per story, title filled from the first selected item when empty, and combined title plus selected item `text` at least `show.min_words` words. Build with `story(...)`, keep at most 8 raw stories, then return `sources.arrange(stories, items, made)[:8]`.
  - `def story(numbers: list[int], items: list[dict], title: str = "", pitch: dict = {}) -> dict`: return `{"items", "title", "why", "angle", "hook", "joke", "sources"}` where `sources` is each selected item copied without the `"text"` key.
  - `def markdown(show: settings.Show, day: str, stories: list[dict], languages: list[str]) -> str`: fill `prompts.INTRO` with `{language}` using `All` for both show languages, `English` for `["en"]`, `Chinese` for `["zh"]`, and `" and ".join(languages)` otherwise; include each story; call optional `sources.above(story)` above the pitch and optional `sources.below(story)` in place of the source line; when `stories == []`, include a plain notice such as `No stories were suggested.`; end with a valid comment `<!-- <prefix>-topics <day> {"date": day, "languages": languages, "topics": stories_without_text} -->`. Remove `"text"` from story sources, and replace `--` inside the serialised comment JSON with `—` so the HTML comment is valid.
  - `def read_topics(show: settings.Show, body: str) -> tuple[str, list[str], list[dict]]`: find the last topics comment, parse JSON, validate `date` is `str`, `languages` is `list[str]`, `topics` is `list[dict]`; raise `ValueError` if the marker is missing or damaged.
  - `def parse_pick(show: settings.Show, comment: str) -> tuple[int, list[str], str]`: search for `/pick <number>`; raise `ValueError` if absent or the number is not positive. Read a language word only when `len(show.languages) == 2` and it is the first word after the number: `all`, `both`, `双语` -> all show languages; `english`, `en`, `英文` -> `["en"]`; `chinese`, `zh`, `中文` -> `["zh"]`. Otherwise `languages` is `[]` and the remaining text is the note.
  - `def pick(show: settings.Show, body: str, number: int, languages: list[str], note: str) -> dict`: call `read_topics`; validate `1 <= number <= len(stories)`; use `languages or body_languages`; build `{"episode": f"{day}-{_slug(title)}", "day", "number", "languages", "topic": story}` and add `"note"` only when non-empty. `_slug` lowercases, keeps ASCII letters/digits, joins with `-`, truncates to at most 60 characters only between whole words, and falls back to `"episode"`.
- `vdlc_shows/__main__.py`:
  - Add `def _find(args: argparse.Namespace) -> int`: load show, resolve `day = args.date or datetime.now(timezone.utc).date().isoformat()`, resolve `languages = topics._language_words(show, args.language) if args.language else show.languages`, read optional `--done` text, call `topics.made`, `sources.items(made)`, `topics.suggest`, `topics.markdown`, write `<out-dir>/topics.md`, create parent directories, return `0`.
  - Add `def _pick(args: argparse.Namespace) -> int`: read body file, use `topics.parse_pick(show, args.comment)` for `--comment`, otherwise use `args.pick`, `topics._language_words(show, args.language) if args.language else []`, and `args.note`; call `topics.pick`, write JSON to `--out` with `json.dump(..., ensure_ascii=False, indent=2)`, return `0`.
  - Add commands in `main`: `find --out-dir` required, `--done` optional, `--language` optional, `--date` optional; `pick --body-file` required, mutually exclusive `--pick`/`--comment`, `--note` default `""`, `--language` default `""`, `--out` required.
- `tests/fixtures/show/sources.py`: add `items(done)`, `facts(topic)`, `arrange(stories, items, made)`, `mark(topic, facts, day)`.
  - `items(done)` returns an invented list of item dicts `{"key", "source", "title", "url", "date", "text"}` and filters out any item whose `key` appears in one of the `done` marker strings.
  - `facts(topic)` returns `{"sections": [{"title": ..., "lines": [...]}]}`.
  - `arrange(stories, items, made)` returns `stories`.
  - `mark(topic, facts, day)` returns a non-empty `<!-- test-night-story ... -->` marker by default.
- `tests/fixtures/show/prompts.py`: add `INTRO = "Tonight ({language}):"`, `def topics(items: list[dict]) -> str`, and `def script(facts: dict, language: str, source: dict | None) -> str` returning deterministic plain strings for offline tests.
- `tests/test_settings.py`: extend for `min_words` default and validation.
- `tests/test_topics.py` (new): cover all topic, pick and CLI behaviour below.

**Definition of done:**
- [ ] `tests/test_settings.py`, `test_min_words_defaults_to_zero`: load the fixture and assert `show.min_words == 0`.
- [ ] `tests/test_settings.py`, `test_min_words_validation`: use the existing `write(folder, **changes)` helper; assert negative, string, boolean and float values are refused with the problem list.
- [ ] `tests/test_topics.py`, `test_made_reads_story_markers`: prove spec 9; assert multiple marker bodies are returned and text without markers gives `[]`.
- [ ] `tests/test_topics.py`, `test_suggest_passes_made_to_sources`: prove spec 10; monkeypatch `sources.items` to record `made` and assert it receives `topics.made(...)`.
- [ ] `tests/test_topics.py`, `test_suggest_filters_stories`: prove spec 11; monkeypatch `llm.available` to `True` and `llm.chat_json` to return invalid numbers, duplicate numbers, over-6 stories, short stories and an empty title; assert known numbers only, one story per item, at most 6 items, `min_words` respected and first-item title fallback.
- [ ] `tests/test_topics.py`, `test_suggest_calls_arrange_and_truncates`: prove spec 12; monkeypatch `sources.arrange` to prepend a sentinel and assert the final list comes from `arrange` and has at most 8 entries.
- [ ] `tests/test_topics.py`, `test_suggest_without_model_returns_arrange_empty`: prove spec 13; exercise missing key, `llm.LlmError`, empty answer and `{"stories": []}`, asserting no raise and `sources.arrange([], items, made)` is returned.
- [ ] `tests/test_topics.py`, `test_story_shape`: prove spec 14; assert `items`, `title`, `why`, `angle`, `hook`, `joke`, `sources`, and that each source lacks `text`.
- [ ] `tests/test_topics.py`, `test_markdown_layout_and_comment`: prove spec 15; monkeypatch optional `sources.above`/`below`, assert `{language}` is filled with `All`/`English`/`Chinese`, above/below placement, and round-trip the trailing comment with `json.loads`; assert no `text` key and no `--` inside the comment.
- [ ] `tests/test_topics.py`, `test_markdown_empty_stories`: prove spec 16; assert the notice is present and the comment contains `"topics": []`.
- [ ] `tests/test_topics.py`, `test_read_topics_round_trip_and_errors`: prove spec 17; assert `day`, `languages`, `stories` round-trip; missing/damaged markers raise `ValueError`.
- [ ] `tests/test_topics.py`, `test_parse_pick_two_languages`: prove specs 18–19; assert `/pick 2 chinese focus on the price` gives `(2, ["zh"], "focus on the price")` and all approved language words are accepted.
- [ ] `tests/test_topics.py`, `test_parse_pick_one_language_and_no_word`: prove spec 20; assert a one-language show returns `[]` even with a language word, and missing language returns `[]`.
- [ ] `tests/test_topics.py`, `test_parse_pick_damaged_data`: prove spec 21; missing `/pick`, non-numeric and zero/negative numbers raise `ValueError`.
- [ ] `tests/test_topics.py`, `test_pick_builds_episode_and_note`: prove spec 22; assert the returned keys, resolved languages, note presence/absence, and episode slug length `<= 60` ending at a whole word.
- [ ] `tests/test_topics.py`, `test_find_defaults_and_done`: prove specs 23–24; call `main(["find", "--show", str(folder), "--out-dir", str(tmp_path)])`, assert `topics.md` exists, the comment uses show languages and UTC today, and an empty-stories run still writes a valid file; separately call `--done` and `--date` to assert explicit values.
- [ ] `tests/test_topics.py`, `test_pick_command_writes_json`: prove spec 25; call `main(["pick", "--show", str(folder), "--body-file", body, "--pick", "2", "--language", "chinese", "--note", "focus on the price", "--out", out])`, assert the JSON matches `topics.pick`, and cover `--comment` too.
- [ ] No network, key, mail server or model download is used; `tmp_path` and the `folder` copy are cleaned by pytest, and monkeypatches are undone automatically.

**Verify:**
```bash
python -m pytest tests/test_settings.py tests/test_topics.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Scripts and extended check
<!-- phase: 3 -->
<!-- targets: vdlc_shows/scripts.py, vdlc_shows/check.py, vdlc_shows/__main__.py, tests/fixtures/show/checks.py, tests/test_scripts.py, tests/test_check.py -->
<!-- frozen: vdlc_shows/numbers.py, vdlc_shows/timing.py, vdlc_shows/topics.py, vdlc_shows/settings.py, vdlc_shows/llm.py, vdlc_shows/mail.py, vdlc_shows/report.py, tests/conftest.py, tests/fixtures/show/look.py, tests/fixtures/show/prompts.py, tests/fixtures/show/show.toml, tests/fixtures/show/sources.py, tests/fixtures/show/stage.py, tests/test_llm.py, tests/test_mail.py, tests/test_numbers.py, tests/test_report.py, tests/test_settings.py, tests/test_timing.py, tests/test_topics.py -->

**Goal:** `scripts.tidy` and `scripts.check` enforce the approved script rules without raising, and `check --episode` reports a changed script through the existing `Report`.

**Changes:**
- `vdlc_shows/scripts.py` (new):
  - `def tidy(answer: dict, cards: dict) -> dict`: keep only script fields `lang`, `title`, `logline`, `end_card`, `segments` and optional `adaptation`; keep segment fields `name`, `hook`, `card`, `lines`; keep line fields `text`, `mood`, optional `direction`, optional `beat`; drop empty optional fields (`logline` when empty, `adaptation` when empty, `direction` and `beat` when empty). Return `{}` for non-dict input; drop non-dict segments/lines.
  - `def check(show: settings.Show, script: dict, facts: dict, language: str) -> tuple[list[str], list[dict]]`: never raise. Collect problems for missing/wrongly typed `script` or `facts`; `end_card` not 1–3 strings; `segments` not 6–9; each segment missing/not a dict or lines not 1–4; each line missing/not a dict, `text` not a string, or `mood` not one of `happy`, `excited`, `shock`, `deadpan`; optional `beat` not in `timing.BEATS`; `timing.length(script)` outside `show.seconds`; Chinese lines without a Chinese character for `language == "zh"`; English lines containing a Chinese character for `language == "en"`.
  - Card rules: treat `segment["card"]` as a dict with a `"type"` key naming a key in `checks.CARDS`; validate fields with `checks.CARDS[type]`: a number is max letters for a string, `int` is a whole number, `(least, most, letters)` is a list length and per-item letter limit, an object recurses, and a field name ending `?` is optional. Count Chinese characters as two letters, all other characters as one. Validate `segment["hook"]` as a string of at most `checks.HOOK` letters.
  - Proof: build text from each fact section’s `title` and `lines`, plus `checks.proof(facts)` when the module has a callable `proof`; never include `facts["story"]["pitch"]`. Collect every number in all script strings with `numbers.numbers` and add a problem for each value returned by `numbers.invented(script_text, proof_amounts)`.
  - Names: for English, return `names` as a list of `{"en": word, "zh": ""}` for capitalised words in script text not present in proof. For Chinese, if `script.get("names")` is a list of dicts with `en` and `zh`, return it as `names` and add a problem for each `en` not in proof; otherwise return `[]`.
  - Adaptation: when `script.get("adaptation")` exists, require a list of 5–16 dicts each with `en`, `zh`, `why` strings; otherwise add a problem.
  - Call `checks.problems(script, facts, language)` and extend problems; catch exceptions from a show’s check and add a problem instead of raising.
- `vdlc_shows/check.py`:
  - Set `MODULES` exactly to `{"sources": ("items", "facts", "arrange", "mark"), "prompts": ("INTRO", "topics", "script"), "checks": ("CARDS", "HOOK", "problems"), "stage": ("Show", "host_sheet", "Show.frame", "Show.stills")}`.
  - Change `_has(module, path)` so the final name is checked by `hasattr` when it is all uppercase (`INTRO`, `CARDS`, `HOOK`) and by `callable` otherwise; `Show` remains callable and `Show.frame` uses the attribute walk.
  - Keep `run(folder) -> Report` behaviour unchanged apart from the new `MODULES`.
- `vdlc_shows/__main__.py`:
  - Add `--episode` optional `Path` to the `check` parser.
  - Change `_check(args)` to call `check.run(args.show)`, then if `args.episode` is set, load `show`, read `script.json` and `facts.json` from that folder, choose `language = script.get("lang") or show.languages[0]`, call `scripts.check`, add `report.add("fail", "script", problem)` for each problem or `report.add("ok", "script", "")`, then `report.emit()` once and return `1 if report.failed else 0`. Catch `OSError`/`ValueError` and add a `fail` row rather than raising.
- `tests/fixtures/show/checks.py`: add `CARDS: dict`, `HOOK: int`, and `def problems(script: dict, facts: dict, language: str) -> list[str]` returning `[]` by default. Use at least one card type with a text max, one optional `?` field, one `int` field and one `(least, most, letters)` list so tests can exercise every rule.
- `tests/test_scripts.py` (new) and `tests/test_check.py` (extended).

**Definition of done:**
- [ ] `tests/test_scripts.py`, `test_tidy_keeps_only_script_fields`: prove spec 36; extra top-level, segment and line keys are removed, empty optional `direction`/`beat`/`adaptation` are dropped.
- [ ] `tests/test_scripts.py`, `test_check_never_raises_on_bad_shapes`: prove spec 37; pass `{}`, `None`, wrong types and bad facts; assert it returns a problems list and does not raise.
- [ ] `tests/test_scripts.py`, `test_check_reports_shape_problems`: prove spec 38; assert problems for `end_card` length 0/4, segment count 5/10, line count 0/5, and invalid moods.
- [ ] `tests/test_scripts.py`, `test_check_reports_timing_and_beats`: prove spec 39; monkeypatch `timing.length` outside `show.seconds` and assert a problem; add an invalid `beat` and assert a problem.
- [ ] `tests/test_scripts.py`, `test_check_reports_language_problems`: prove spec 40; Chinese lines without Chinese and English lines containing Chinese each add a problem.
- [ ] `tests/test_scripts.py`, `test_check_enforces_cards_and_hook`: prove spec 41; use fixture `CARDS`/`HOOK`, assert too-long text, wrong `int`, bad list length, missing optional field accepted and Chinese characters counted as two letters.
- [ ] `tests/test_scripts.py`, `test_check_uses_proof_not_pitch`: prove spec 42; put an invented number only in the pitch and assert it remains a problem; put the same number in a fact section and assert no problem.
- [ ] `tests/test_scripts.py`, `test_check_adds_checks_problems`: prove spec 43; monkeypatch `checks.problems` to return a marker problem and assert it is appended.
- [ ] `tests/test_scripts.py`, `test_check_names_and_adaptation`: prove specs 44–45; English capitalised words not in proof become `{"en", "zh": ""}` names; Chinese listed names require each `en` in proof; adaptation length and missing keys add problems.
- [ ] `tests/test_check.py`, `test_check_valid_fixture_rows`: updated fixture satisfies the new `MODULES` names.
- [ ] `tests/test_check.py`, `test_check_sources_missing_names`: update the test to remove `arrange` or `mark` and assert the new missing-name row; keep the old `items`/`facts` checks.
- [ ] `tests/test_check.py`, `test_check_capital_names_are_values`: prove spec 46; remove `INTRO` or `CARDS`/`HOOK` and assert the report fails even though those names are not callable.
- [ ] `tests/test_check.py`, `test_check_episode_reports_changed_script`: prove spec 48; create `episode/script.json` and `episode/facts.json`, call `main(["check", "--show", str(folder), "--episode", str(episode)])`, assert exit `1` with a bad script and `0` with a good script.
- [ ] Tests monkeypatch `llm.chat_json` wherever a model would be called; no network, key or service is used.

**Verify:**
```bash
python -m pytest tests/test_scripts.py tests/test_check.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Write, README and project checks
<!-- phase: 4 -->
<!-- targets: vdlc_shows/write.py, vdlc_shows/__main__.py, README.md, tests/test_write.py, tests/test_project.py -->
<!-- frozen: vdlc_shows/numbers.py, vdlc_shows/timing.py, vdlc_shows/topics.py, vdlc_shows/scripts.py, vdlc_shows/check.py, vdlc_shows/settings.py, vdlc_shows/llm.py, vdlc_shows/mail.py, vdlc_shows/report.py, tests/conftest.py, tests/fixtures/show/checks.py, tests/fixtures/show/look.py, tests/fixtures/show/prompts.py, tests/fixtures/show/show.toml, tests/fixtures/show/sources.py, tests/fixtures/show/stage.py, tests/test_check.py, tests/test_llm.py, tests/test_mail.py, tests/test_numbers.py, tests/test_report.py, tests/test_scripts.py, tests/test_settings.py, tests/test_timing.py, tests/test_topics.py -->

**Goal:** `write` turns a pick into checked per-language episode folders and `made.json`, and the README/project test name every new command, file and setting.

**Changes:**
- `vdlc_shows/write.py` (new): `def run(show: settings.Show, pick: dict, root: Path, made: Path) -> int`.
  - Read `topic = pick["topic"]`; build `facts = dict(show.module("sources").facts(topic) or {})`.
  - Add `facts["fetched"] = datetime.now(timezone.utc).date().isoformat()`, `facts["rule"] = "Use only the facts in this sheet."`, and `facts["story"] = {"pitch": topic, "note": pick.get("note", "")}`.
  - Count news words in `facts["sections"]` titles and lines; if fewer than `show.min_words`, write `made.json` with no books and a failed entry per language, create no episode folders, and return `1`.
  - Resolve languages from `pick.get("languages") or show.languages`, put the show’s main language first, and preserve the remaining order.
  - If `llm.available()` is false, write `made.json` with failed entries containing `OLLAMA_API_KEY is not set`, create no folders, and return `1` without sleeping.
  - For each language, try up to 3 times. Build `prompt = show.module("prompts").script(prompt_facts, language, source)` where `source` is the last successful script for the main language and `None` for the first main try. On retry, pass the previous problems back as `prompt_facts["problems"]`; do not put problems into the final `facts.json`.
  - On `llm.LlmError` with a message containing `OLLAMA_API_KEY`, stop at once; on other `llm.LlmError` or service errors, call `time.sleep(20)` for that try and continue. On an answer, call `scripts.tidy(answer, show.module("checks").CARDS)` and `scripts.check(show, script, facts, language)`.
  - On success, choose the folder: main language uses `root / episode`, each other language uses `root / f"{episode}-{language}"`, and append `-2`, `-3` if the target already exists. Create only after a successful check. Write `facts.json`, `script.json`, and `check.json` with `{"problems": problems, "names": names, "seconds": timing.length(script), "tries": tries}`.
  - On a failed language, ensure no folder remains for it; append `{"language": language, "problems": problems}` to `failed`.
  - After all languages, call `sources.mark(topic, facts, pick["day"])`; if the marker is empty, call `report.warning("empty marker", "sources.mark returned an empty marker")`. Write `made.json` with `{"episode", "day", "number", "marker", "books": [{"language", "folder"}], "failed": [{"language", "problems"}]}`. Return `0` if at least one book exists, otherwise `1`.
- `vdlc_shows/__main__.py`: add `def _write(args: argparse.Namespace) -> int` that reads the pick JSON and calls `write.run(settings.load(args.show), data, args.root, args.made)`; add command `write --pick <file> --root <episodes> --made <file>` with `--show` from the existing helper.
- `README.md`: add `find`, `pick`, `write` and `check --episode` command examples; add `numbers.py`, `timing.py`, `topics.py`, `scripts.py`, `write.py` to the show/module table or file list; add `min_words` to the `show.toml` example and explain it is a non-negative whole number, default `0`.
- `tests/test_write.py` (new): offline tests with `folder` and `tmp_path`, monkeypatching `llm.available`, `llm.chat_json`, `time.sleep`, `scripts.check`, `scripts.tidy` and fixture `sources.mark` where needed.
- `tests/test_project.py`: extend the README test names tuple to require every new command, file and setting from spec 49.

**Definition of done:**
- [ ] `tests/test_write.py`, `test_write_makes_books_and_made_json`: prove specs 26 and 31–33; monkeypatch `llm.available` true and `llm.chat_json` to return a valid script, assert the main folder and `-zh` folder contain `facts.json`, `script.json`, `check.json`, and `made.json` has `episode`, `day`, `number`, `marker`, `books` with language/folder, and `failed`; assert facts contain `fetched`, `rule` and `story` with pitch and note.
- [ ] `tests/test_write.py`, `test_write_stops_below_min_words`: prove spec 27; set `show.min_words` high or fixture facts short, assert no episode folders and return `1`.
- [ ] `tests/test_write.py`, `test_write_tries_main_language_first_and_three_times`: prove spec 28; record `prompts.script` calls and assert main language first, other language second, and `source` is the previous good script.
- [ ] `tests/test_write.py`, `test_write_retries_with_problems_and_waits`: prove spec 29; first `scripts.check` refuses, second succeeds, assert `prompt_facts["problems"]` is present on retry; monkeypatch `time.sleep` and assert `20` is used for service failure; no-key path asserts no sleep.
- [ ] `tests/test_write.py`, `test_write_folder_names_and_suffix`: prove spec 30; pre-create `episode` and assert main uses `episode-2`; assert Chinese uses `episode-zh` and `-2` when taken.
- [ ] `tests/test_write.py`, `test_write_failed_language_leaves_no_folder`: prove spec 35; make one language fail, assert its folder is absent, it appears in `failed`, and return is `0` when another book exists; fail all languages and assert return `1`.
- [ ] `tests/test_write.py`, `test_write_empty_marker_warns`: prove spec 34; monkeypatch `sources.mark` to return `""`, call `run`, capture output, assert one line starts with `::warning title=` and `made.json["marker"] == ""`.
- [ ] `tests/test_write.py`, `test_write_command`: call `main(["write", "--show", str(folder), "--pick", str(pick_file), "--root", str(root), "--made", str(made_file)])` and assert the JSON files are produced and the return code matches `write.run`.
- [ ] `tests/test_project.py`, `test_the_readme_names_every_command_setting_and_file`: prove spec 49; assert the README contains `python -m vdlc_shows find --show `, `pick --show `, `write --show `, `check --show `, `mail --show `, the new file names and `min_words`.
- [ ] `tests/test_project.py` and the new test files keep the suite offline: no network, key, mail server or model download; `tmp_path` and `folder` clean up automatically.

**Verify:**
```bash
python -m pytest tests/test_write.py tests/test_project.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- `numbers` parsing can produce false positives or miss the exact approved English/Chinese forms; Phase 1’s focused examples catch this before `scripts.check` depends on it.
- `topics.markdown` can create invalid HTML comments when story text contains `--`; Phase 2’s round-trip `read_topics` test catches it.
- `topics.suggest` filtering can let duplicate item numbers or over-8 stories through; Phase 2’s filtering and `arrange` call tests catch it.
- `check.MODULES` treating capital names as callables would incorrectly fail `INTRO`, `CARDS` and `HOOK`; Phase 3’s `_has` and fixture tests catch it.
- `scripts.check` can raise on malformed facts, cards or scripts; Phase 3’s never-raise tests and bad-shape tests catch it.
- `write.run` can leave a partial folder or sleep after a missing key; Phase 4’s cleanup, no-key and `time.sleep` tests catch it.
- Updating `test_check.py` and `test_project.py` can break the full suite if the old assertions are left in place; Phase 3 and Phase 4 run those files explicitly, and final verification reruns every phase block plus `python -m pytest -q`.

## Open questions
- The approved design names `min_words` but not the accessor on `Show`; this plan assumes `Show.min_words: int`, default `0`, validated as a non-negative whole number.
- The accepted words for `find --language` are not specified; this plan assumes the same words and helper as `topics.parse_pick`, with no `--language` meaning every show language.
- The folder suffix for a non-main language is assumed to be `-<language>`; Chinese therefore remains `-zh`, and the main language remains `<episode>`.
- The exact notice wording for “made without the model” and “no stories” and the empty-marker warning are not specified; tests assert that a notice is present and that warnings use the existing one-line GitHub warning form, not exact wording.
- The internal reporting shape for `check --episode` is not specified beyond “uses a report and exits 1 on problems”; this plan uses the existing `Report` and `report.failed`.
- `write.run`’s exact values for `facts["fetched"]` and `facts["rule"]` are not specified; this plan assumes the UTC date and the constant rule string shown above, and tests assert presence plus `facts["story"]` contents rather than a secret or external value.
- `scripts.check`’s segment `card` shape is not fully shown; this plan assumes `segment["card"]` is a dict with a `"type"` key naming a key in `checks.CARDS`, and the fixture uses that shape.
- A Chinese script’s optional `names` field is not listed in the basic script shape; this plan assumes it may be present as a list of `{"en", "zh"}` and treats it as optional.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/002-vdlc-shows-piece-2-topics-and/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/002-vdlc-shows-piece-2-topics-and`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

