<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-2@162ae04 -->
## Approach
Add the smallest set of modules and command wiring that turns the existing show-checking engine into the Piece 2 topics-and-scripts stage: parse numbers and timings first, then topics plus `find`/`pick`, then script validation plus `check --episode`, then `write` and `made.json`. Every phase is independently testable offline with the invented fixture show, and existing tests stay unchanged.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `topics.py` and `find` list the day's stories: `find` writes `topics.md`, leaving out stories already made, filtering and arranging through `sources.py`, keeping at most 8, laying out `prompts.INTRO`, each story, any optional `above`/`below`, and the `<prefix>-topics` comment, and writes a valid file with no stories too. | 1-9, 43 | 2 |
| `pick` accepts a review body or a `/pick` comment, reads language words only for a show with two languages, and gives the number, languages and note; damaged data raises `ValueError`. | 12-15, 39 | 2 |
| `write` turns a pick into per-language episode folders containing `facts.json`, `script.json` and `check.json`, plus a `made.json` with episode, day, number, marker, books and failures; it uses up to 3 tries per language, leaves no folder for a failed language, warns when the marker is empty, and exits 1 when no book is made. | 33-38 | 4 |
| `scripts.tidy` and `scripts.check` enforce the script shape, `show.seconds`, beats, language rules, `checks.CARDS`, `checks.HOOK`, proof, `checks.problems`, names and adaptations; `numbers` recognises amounts in figures, English words and Chinese numerals and reports invented ones; `timing` gives script length, beats and clock. | 16-32, 41-42 | 1, 3 |
| `check --episode` also checks a script a person changed, `check.MODULES` and `tests/fixtures/show` include the new names, and tests replace `llm.chat_json` offline using the invented show. | 40-44 | 3 |
| The existing tests still pass. | 45 | 1-4 |

## Phase 1: Numbers and timing

<!-- phase: 1 -->
<!-- targets: vdlc_shows/numbers.py, vdlc_shows/timing.py, tests/test_numbers.py, tests/test_timing.py -->
<!-- frozen: tests/conftest.py, tests/test_check.py, tests/test_llm.py, tests/test_mail.py, tests/test_project.py, tests/test_report.py, tests/test_settings.py -->

**Goal:** `numbers` and `timing` expose the approved parsing and duration helpers, with offline tests for every example in the spec.

**Changes:**
- `vdlc_shows/numbers.py` (new): add `def numbers(text: str) -> set` and `def invented(text: str, known: set) -> list`. Use `re` and standard-library only. Parse Arabic figures, English number words and Chinese numerals, and return a set of `int`/`float` values. Add internal helpers `_amounts(text) -> list[tuple[float, str, str]]`, `_arabic`, `_english`, `_chinese`, `_cjk`, and `_letters`. Recognise at least: `4K` as `{4, 4000}`, `twenty-one` as `{21}`, `nineteen eighty-four` as `{1984}`, `half a million` as `{500000}`, `三万五` as `{35000}`, `1亿5000万` as `{150000000}`, `两点五` as `{2.5}`, `百分之五十` as `{50}`. `invented` preserves first-seen order, removes duplicates, skips values from 0 to 3 inclusive, treats `4K` as known when `4000 in known`, and treats `三点一个` as known when either `3.1 in known` or `190 in known`. Raise no custom exceptions; bad input returns an empty set/list.
- `vdlc_shows/timing.py` (new): add `BEATS` containing exactly `laugh`, `applause`, `cheer`, `groan`, `gasp`, `shout`, `roar`, `rimshot`, `trombone`, `air horn`, `error chime`, `dial-up`. Add `def length(script: dict) -> float`, `def beat_seconds(beat: str) -> float`, and `def clock(seconds: float) -> str`. `length` iterates `script.get("segments", [])`, then each segment’s `lines`; for each line text, if it contains CJK characters use `cjk_count / 4.2`, otherwise use `english_word_count / 2.6`; add `0.35` after each line, `0.4 * max(0, segment_count - 1)` between segments, and `beat_seconds(line["beat"])` for each line with a beat. `beat_seconds` lowercases and strips; returns `2.2` for `big`, `applause`, `cheer`, `roar`; `1.9` for `trombone`, `dial-up`; `1.6` for `laugh`, `groan`, `shout`; otherwise `1.2`. `clock` rounds to the nearest whole second, clamps to zero, and returns `m:ss` such as `2:05`.
- `tests/test_numbers.py` (new): cover every number example and the `invented` exceptions.
- `tests/test_timing.py` (new): cover beat mapping, clock, and an exact mixed Chinese/English script length using `pytest.approx`.

**Definition of done:**
- [ ] `tests/test_numbers.py`, `test_numbers_recognises_the_spec_examples`: asserts `numbers("4K") == {4, 4000}`, `numbers("twenty-one") == {21}`, `numbers("nineteen eighty-four") == {1984}`, `numbers("half a million") == {500000}`, `numbers("三万五") == {35000}`, `numbers("1亿5000万") == {150000000}`, `numbers("两点五") == {2.5}`, `numbers("百分之五十") == {50}`.
- [ ] `tests/test_numbers.py`, `test_invented_ignores_small_and_special_cases`: asserts `invented("zero one two three four", set()) == [4]`, `invented("4K", {4000}) == []`, `invented("三点一个", {3.1}) == []`, `invented("三点一个", {190}) == []`, and `invented("5", {5}) == []`.
- [ ] `tests/test_timing.py`, `test_beat_seconds_and_clock`: asserts every mapping in spec behaviour 31 and `clock(125) == "2:05"`, `clock(0) == "0:00"`.
- [ ] `tests/test_timing.py`, `test_length_counts_lines_and_beats`: builds two segments, asserts `length(...) == pytest.approx(10 / 2.6 + 5 / 4.2 + 3 * 0.35 + 0.4 + 1.6)`, using `beat="laugh"` on the Chinese line.

**Verify:**
```bash
python -m pytest tests/test_numbers.py tests/test_timing.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Topics, find and pick

<!-- phase: 2 -->
<!-- targets: vdlc_shows/settings.py, vdlc_shows/topics.py, vdlc_shows/__main__.py, tests/fixtures/show/sources.py, tests/fixtures/show/prompts.py, tests/test_topics.py, tests/test_cli_find_pick.py -->
<!-- frozen: tests/conftest.py, tests/test_check.py, tests/test_llm.py, tests/test_mail.py, tests/test_project.py, tests/test_report.py, tests/test_settings.py -->

**Goal:** `topics` renders and reads the topics comment, `find` writes `topics.md`, `pick` writes its JSON result, and `show.toml` accepts optional `min_words`.

**Changes:**
- `vdlc_shows/settings.py`: add `min_words: int = 0` to `Show` after `model`; add `"min_words"` to `KEYS`; in `_problems`, allow `min_words` to be absent, otherwise require `isinstance(data["min_words"], int)`, not `bool`, and `>= 0`, else append `"min_words must be a whole number that isn't negative"`; in `load`, construct `Show(..., min_words=data.get("min_words", 0))`.
- `vdlc_shows/topics.py` (new): import `json`, `re`, `llm`. Add:
  - `def made(show: settings.Show, text: str) -> list[str]`: regex `<!--\s*<escaped-prefix>-story\s+(.*?)\s*-->` with `re.S`, return stripped contents; empty text returns `[]`.
  - `def story(numbers: list[int], items: list[dict], title: str = "", pitch: dict = {}) -> dict`: return `{"items": list(numbers), "title": title.strip() or first_item.get("title", ""), "why": pitch.get("why", ""), "angle": pitch.get("angle", ""), "hook": pitch.get("hook", ""), "joke": pitch.get("joke", ""), "sources": [item without "text" for each chosen item]}`; raise `ValueError` on out-of-range item numbers.
  - `def suggest(show: settings.Show, items: list[dict], made: list[str]) -> list[dict]`: call `llm.chat_json(show.module("prompts").topics(items), show.text_model)`; on any `Exception`, empty answer, or no stories use `[]`. Keep only stories with a non-empty list of known 1-based item numbers, no duplicate item across stories, at most 6 items per story, at most 8 stories, and when `show.min_words > 0` at least that many words across the chosen items’ `title` and `text` paragraphs. Build each with `story(...)`, then return `show.module("sources").arrange(stories, items, made)[:8]`.
  - `def markdown(show: settings.Show, day: str, stories: list[dict], languages: list[str]) -> str`: render `show.module("prompts").INTRO.replace("{language}", label)` where label is `All` if more than one language, else `English`/`Chinese`; for each story optionally call `sources.above(story)` before the pitch, render title and non-empty `why`/`angle`/`hook`/`joke`, optionally call `sources.below(story)` in place of source lines, otherwise render one line per `sources` entry using `title` and `url` when present. Finish with `<!-- {prefix}-topics {day} {json} -->` where JSON is `{"languages": languages, "stories": stories}` recursively stripped of every `"text"` key and with `--` replaced by `\u002d\u002d` inside the JSON payload.
  - `def read_topics(show: settings.Show, body: str) -> tuple[str, list[str], list[dict]]`: find the last matching topics comment, parse its JSON, validate `languages` is a list of strings and `stories` is a list of dicts; raise `ValueError` when missing or damaged.
  - `def parse_pick(show: settings.Show, comment: str) -> tuple[int, list[str], str]`: use the text after `/pick` if present, else the whole comment; first token must be an integer or raise `ValueError`; if the show has exactly two languages, remove language words `all`, `both`, `english`, `en`, `chinese`, `zh`, `英文`, `中文`, `双语` from the note and map to all languages, `["en"]`, or `["zh"]`; if both English and Chinese words appear, use all languages; if no language word, use all languages. One-language shows keep language words in the note and return the show’s only language. Return `(number, languages, note)`.
- `vdlc_shows/__main__.py`: add `_find` and `_pick`, plus a local `_languages(show, word)` helper. `_find` loads the show, uses `args.date or datetime.date.today().isoformat()`, reads `--done` through `topics.made` when present, calls `show.module("sources").items(made)`, then `topics.suggest`, then writes `topics.md` under `args.out_dir` with `topics.markdown`. `_pick` reads `args.comment` or `args.body_file`, constructs `/pick <n> <language> <note>` when `--pick` is given, calls `topics.parse_pick`, writes `{"number": number, "languages": languages, "note": note}` as pretty JSON to `args.out`, and if the body contains a `<!-- <prefix>-topics` comment also adds `"day"` and the 1-based selected `"story"` from `topics.read_topics`; out-of-range numbers raise `ValueError`. Register `find` with `--out-dir` required, `--done`, `--language`, `--date`; register `pick` with `--body-file` required, `--pick`, `--note`, `--language`, `--comment`, `--out` required.
- `tests/fixtures/show/sources.py`: add `def arrange(stories, items, made): return stories` and `def mark(topic, facts, day): return "test-night-story"`.
- `tests/fixtures/show/prompts.py`: add `INTRO = "Test Night topics for {language}\n"`, `def topics(items): return "Choose stories from these items."`, and `def script(facts, language, source): return f"Write a {language} script from {source!r}."`.

**Definition of done:**
- [ ] `tests/test_topics.py`, `test_made_reads_story_comments`: asserts two `<!-- test-night-story ... -->` comments return their texts and empty text returns `[]`.
- [ ] `tests/test_topics.py`, `test_story_and_markdown_round_trip`: asserts `story([1], items)` has `sources` without `text`, empty title becomes the first item title, `markdown` contains `prompts.INTRO` with `All`, the story, and a final comment; `read_topics` returns the same day/languages/stories; missing/damaged comment raises `ValueError`; monkeypatched `sources.above`/`below` replace the source line.
- [ ] `tests/test_topics.py`, `test_suggest_filters_and_falls_back`: monkeypatches `llm.chat_json` to return duplicate/unknown/oversized/too-short/9-story answers and asserts only the valid 8 remain, empty titles are filled, each item appears once, at most 6 items per story, and `show.min_words` is enforced; monkeypatches `llm.chat_json` to raise and asserts `sources.arrange([], items, made)` is returned without raising.
- [ ] `tests/test_topics.py`, `test_parse_pick_two_and_one_language`: asserts `/pick 2 chinese focus on the price` gives `(2, ["zh"], "focus on the price")`; every language word from spec behaviour 13 is removed and mapped; one-language shows keep language words in the note; missing/non-integer number raises `ValueError`.
- [ ] `tests/test_cli_find_pick.py`, `test_find_writes_topics_with_no_stories`: runs `main(["find", "--show", str(folder), "--out-dir", str(tmp_path)])`; asserts `topics.md` exists, contains `Test Night topics for All` and a valid `<!-- test-night-topics ... -->` comment, and has no story headings.
- [ ] `tests/test_cli_find_pick.py`, `test_find_uses_done_and_pick_writes_json`: monkeypatches `sources.items` to record `made`, writes a done file with one story comment, runs `find --done`, asserts `made` was passed; runs `pick --body-file ... --comment "/pick 2 chinese focus" --out ...`, asserts JSON has `number=2`, `languages=["zh"]`, `note="focus"`; damaged pick returns exit code 2.

**Verify:**
```bash
python -m pytest tests/test_topics.py tests/test_cli_find_pick.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Script checks and check --episode

<!-- phase: 3 -->
<!-- targets: vdlc_shows/scripts.py, vdlc_shows/check.py, vdlc_shows/__main__.py, tests/fixtures/show/checks.py, tests/test_scripts.py, tests/test_check_episode.py -->
<!-- frozen: tests/conftest.py, tests/test_check.py, tests/test_llm.py, tests/test_mail.py, tests/test_project.py, tests/test_report.py, tests/test_settings.py -->

**Goal:** `scripts.tidy` and `scripts.check` enforce the approved script rules, `check` requires the new show names, and `check --episode` reports problems and names for a person-changed episode script.

**Changes:**
- `vdlc_shows/scripts.py` (new): import `re`, `numbers`, `timing`. Add `def tidy(answer: dict, cards: dict) -> dict` and `def check(show: settings.Show, script: dict, facts: object, language: str) -> tuple[list[str], list]`.
  - `tidy` keeps only top-level `lang`, `title`, `logline`, `end_card`, `segments`, `names`, `adaptation`; only segment `name`, `hook`, `card`, `lines`; only line `text`, `mood`, `direction`, `beat`; drops empty `direction`, `beat`, `names`, `adaptation`; for card dicts with a `type` in `cards`, keeps only schema fields and drops empty optional `?` fields.
  - `check` raises `ValueError` when `script` is missing/empty or not a dict, `facts` is missing/empty, or `language` is empty. Otherwise collect problems and return `(problems, names)`.
  - Shape: require non-empty `title`, `logline`, `end_card` list length 1-3 of strings, `segments` list length 6-9; each segment requires non-empty `name`, `hook`, `card`, and `lines` length 1-4; each line requires non-empty `text` and `mood` in `happy`, `excited`, `shock`, `deadpan`; optional `direction` must be text; optional `beat` must be in `timing.BEATS`.
  - Proof: build from fact sections. If `facts` is a list, treat each dict as a section; if `facts` is a dict, use `facts["sections"]` or `facts["facts"]` when present, otherwise the dict itself when it has `title`/`lines`. Add each section’s `title` and each entry in `lines`; add `checks.proof(facts)` when callable; add a problem for a fact section with neither a non-empty title nor non-empty lines; never add `facts["story"]`.
  - Numbers: concatenate all script strings, compute `known = numbers.numbers(proof_text)`, and add one problem for each value from `numbers.invented(script_text, known)`.
  - Hook: if `checks.HOOK` is an `int`, add a problem for each segment hook whose `_letters(hook) > checks.HOOK`; `_letters` counts each CJK character as 2.
  - Cards: when `checks.CARDS` is a non-empty dict, validate each segment card. Support `{"type": name, ...fields}` against `checks.CARDS[name]`, and a one-key mapping `{name: fields}` against `checks.CARDS[name]`; if the card is a direct dict and `checks.CARDS` itself looks like a schema, validate directly. Schema rules: a schema value `int` means whole number; a schema value that is an `int` instance means maximum letters of a text; a 3-tuple `(least, most, letters)` means list length `least..most` and each entry within `letters`; a dict means nested schema; a field name ending `?` is optional; missing required fields and type/length failures are problems.
  - Timing: if `timing.length(script)` is outside `show.seconds`, add `f"script is {timing.clock(seconds)}; show wants {show.seconds[0]} to {show.seconds[1]} seconds"`.
  - Language: for `zh`, every line text must contain at least one CJK character; for `en`, no line text may contain a CJK character; otherwise add problems.
  - `checks.problems`: when callable, call `checks.problems(script, facts, language)` and extend problems with its returned list.
  - Names: for `zh`, if `names` is present it must be a list of dicts with string `en` and `zh`; every `en` must appear in proof; return the listed names. For `en`, return sorted unique capitalised word tokens from all script text that are not in proof, using regex `\b[A-Z][a-z]+\b`. For `zh`, if `adaptation` is present it must be a list length 5-16 of dicts with string `en`, `zh`, `why`; add problems for wrong shape.
- `vdlc_shows/check.py`: change `MODULES` to `{"sources": ("items", "facts", "arrange", "mark"), "prompts": ("INTRO", "topics", "script"), "checks": ("CARDS", "HOOK", "problems"), "stage": ("Show", "host_sheet", "Show.frame", "Show.stills")}`. Change `_has` to use a sentinel: traverse names with `getattr(..., sentinel)` and return `False` only when the final value is the sentinel; this treats required non-callable names such as `INTRO`, `CARDS`, and `HOOK` as present.
- `vdlc_shows/__main__.py`: extend `_check` to read `args.episode` when present; load the show, read `script.json` and `facts.json` from the episode folder, take `language = script.get("lang")`, call `scripts.check(show, script, facts, language)`, add each problem as a `fail` row named `episode <folder-name>`, and add one row with `json.dumps(names, ensure_ascii=False)` so names are reported. Add `--episode` as an optional `Path` argument to the existing `check` parser.
- `tests/fixtures/show/checks.py`: add `CARDS = {"simple": {"title": 20, "score": int, "tags?": (1, 3, 10)}}`, `HOOK = 30`, and `def problems(script, facts, language): return []`.

**Definition of done:**
- [ ] `tests/test_scripts.py`, `test_tidy_keeps_only_script_fields`: asserts extra top-level/segment/line keys are dropped, empty `direction`/`beat` are dropped, and card optional fields are dropped using `CARDS`.
- [ ] `tests/test_scripts.py`, `test_check_raises_on_missing_inputs`: asserts empty/missing script, facts, and language each raise `ValueError`.
- [ ] `tests/test_scripts.py`, `test_check_shape_timing_language_hook_and_proof`: builds a valid English script with 6 segments, 4 lines each, 12 words per line, short hook, valid card, no numbers; asserts `check(...)[0] == []`; then mutates one line to lack text, one beat to `"wrong"`, one hook over 30 letters, one line to contain Chinese, and one number not in proof; asserts each produces a problem; asserts a number present only in `facts["story"]` is still reported.
- [ ] `tests/test_scripts.py`, `test_check_cards_numbers_names_and_chinese_adaptation`: asserts card schema `int`, max letters, list bounds, nested object, and optional fields; asserts a Chinese script with `names=[{"en":"Pip","zh":"皮普"}]` passes only when `Pip` is in proof, returns the listed names, and rejects an `adaptation` with 4 entries or missing keys; asserts an English script returns capitalised words not in proof.
- [ ] `tests/test_check_episode.py`, `test_check_lists_new_names_and_episode_problems`: runs `check.run(folder)` on the fixture and asserts `sources.py`, `prompts.py`, and `checks.py` are `ok`; creates `episode/script.json` and `episode/facts.json` with an invalid script, runs `main(["check", "--show", str(folder), "--episode", str(episode)])`, asserts exit code `1`, and captures stdout with a problem and the names row.
- [ ] `tests/test_check_episode.py`, `test_check_episode_valid_script_exits_zero`: writes a valid script and matching facts, runs the command, asserts exit code `0` and a names row is printed.

**Verify:**
```bash
python -m pytest tests/test_scripts.py tests/test_check_episode.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Write episodes and made.json

<!-- phase: 4 -->
<!-- targets: vdlc_shows/write.py, vdlc_shows/__main__.py, tests/test_write.py -->
<!-- frozen: tests/conftest.py, tests/test_check.py, tests/test_llm.py, tests/test_mail.py, tests/test_project.py, tests/test_report.py, tests/test_settings.py -->

**Goal:** `write` turns a pick into per-language episode folders, writes `made.json`, retries up to three times per language without network in tests, and returns `1` when no book is made.

**Changes:**
- `vdlc_shows/write.py` (new): import `datetime`, `json`, `time`, `Path`, `llm`, `scripts`, `timing`, and `warning` from `.report`. Add `def run(show: settings.Show, pick, root: Path, made) -> int`.
  - Read pick as a dict. Required `number` as an integer; `episode = str(pick.get("episode") or pick.get("day") or datetime.date.today().isoformat())`; `day = str(pick.get("day") or episode)`; `languages = list(pick.get("languages") or show.languages)` reordered with `show.languages[0]` first when present; `note = str(pick.get("note", ""))`.
  - `topic = pick.get("story") or pick.get("topic") or {"title": pick.get("title", f"Story {number}")}`; `pitch = pick.get("pitch") or {key: topic.get(key, "") for key in ("why", "angle", "hook", "joke")}`.
  - `source_facts = show.module("sources").facts(topic)`; if it is a dict copy it, otherwise wrap it as `{"facts": source_facts}`; add `"fetched": day`, `"rule": {"min_words": show.min_words}`, and `"story": {"pitch": pitch, "note": note}`. Count words in the facts excluding `fetched`, `rule`, and `story`; if the count is less than `show.min_words`, write `made.json` with empty `books`/`failed`, return `1`, and create no episode folders.
  - If `llm.available()` is false, write `made.json` with `books=[]` and one `failed` entry per language with `["OLLAMA_API_KEY is not set"]`, then return `1`.
  - For each language in order, start `source = None`. For `tries` in `1..3`: call `prompt = show.module("prompts").script(facts, language, source)` and `answer = llm.chat_json(prompt, show.text_model)`. On `llm.LlmError`/`OSError`, append a non-secret problem such as `"model failed: LlmError"`; if `llm.available()` became false, record failure and stop all languages; otherwise call `time.sleep(20)` and retry. On an answer, `script = scripts.tidy(answer, show.module("checks").CARDS)`, set `script["lang"] = script.get("lang") or language`, call `problems, names = scripts.check(show, script, facts, language)`. If no problems, write the folder and break; otherwise set `source = {"script": script, "problems": problems}` and retry.
  - Folder naming: main language gets `<episode>`; Chinese gets `<episode>-zh`; any other language gets `<episode>-<language>`. If the chosen folder exists, append `-2`, `-3`, etc. A successful folder contains `facts.json`, `script.json`, and `check.json` with keys `problems`, `names`, `seconds` (`timing.length(script)`), and `tries`.
  - A failed language after three tries creates no folder and adds `{"language": language, "problems": problems}` to `failed`.
  - `books` entries are `{"language": language, "folder": folder.name}`. `marker = show.module("sources").mark(topic, facts, day)`; if `not str(marker).strip()`, call `warning(f"{show.name} marker", "the marker is empty")`. Write `made.json` to `made` with `{"episode": episode, "day": day, "number": number, "marker": marker, "books": books, "failed": failed}` using `ensure_ascii=False, indent=2`. Return `0` if `books` is non-empty, else `1`.
- `vdlc_shows/__main__.py`: add `_write(args)`, which loads the show, reads `args.pick` JSON, and returns `write.run(show, pick, args.root, args.made)`. Register `write` with `--pick` required `Path`, `--root` required `Path`, and `--made` required `Path`.
- `tests/test_write.py` (new): monkeypatch `llm.chat_json`, `write.time.sleep`, fixture `sources.facts`, `sources.mark`, and `prompts.script` as needed; use a local `valid_script(language)` helper with 6 segments, 4 lines each, 12 English words per line for `en`, short Chinese lines for `zh`, valid card `{"type": "simple", "title": "Score", "score": 1, "tags": ["a"]}`, and no numbers.

**Definition of done:**
- [ ] `tests/test_write.py`, `test_write_makes_english_and_chinese_folders`: writes a pick with `episode="2025-01-02"`, `number=1`, `languages=["en","zh"]`, `story={"title":"Price","why":"...","angle":"...","hook":"...","joke":"..."}`, `note="focus"`; monkeypatches `llm.chat_json` to return valid scripts with matching `lang`; asserts exit `0`, folders `2025-01-02` and `2025-01-02-zh` exist, each has `facts.json`, `script.json`, `check.json` with `problems`, `names`, `seconds`, `tries`, and `made.json` has `episode`, `day`, `number`, `marker`, `books`, `failed`.
- [ ] `tests/test_write.py`, `test_write_retries_then_leaves_no_folder_for_failed_language`: returns an invalid script three times for `zh`, asserts `llm.chat_json` called three times, no `-zh` folder, `failed` contains `zh` with problems, exit `1`; patches `write.time.sleep` and asserts it was called between tries.
- [ ] `tests/test_write.py`, `test_write_stops_without_key_and_min_words`: removes `OLLAMA_API_KEY`, runs `write.run`, asserts exit `1`, no folder, and `failed` mentions the key; then uses `dataclasses.replace(show, min_words=5)` with one-word facts, asserts exit `1`, no folder, and empty `books`.
- [ ] `tests/test_write.py`, `test_write_warns_on_empty_marker_and_avoids_folder_collision`: monkeypatches `sources.mark` to return `""` and `write.warning` to a recorder; runs once, asserts warning called; runs again with same episode, asserts the second successful folder ends with `-2`.
- [ ] `tests/test_write.py`, `test_cli_write_reads_pick_json`: writes a pick JSON file, runs `main(["write", "--show", str(folder), "--pick", str(pick_file), "--root", str(root), "--made", str(made_file)])`, asserts exit `0` and `made_file` exists.

**Verify:**
```bash
python -m pytest tests/test_write.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The `numbers` parser is the highest-risk part: mixed Arabic/Chinese forms, English year-style phrases, `half a million`, and the `三点一个` ambiguity. Phase 1’s example-by-example tests catch regressions immediately.
- `topics.suggest` has several filters and an `arrange` fallback; a mistake could drop valid stories or keep duplicate items. Phase 2 tests assert each filter separately and the no-key fallback.
- `_has` currently requires callability; changing it to a sentinel could hide missing callables. Phase 3 tests run `check.run` on the fixture and assert required callables and non-callables are all reported present.
- `scripts.check` combines shape, proof, cards, timing, language, names, and adaptations; a broad exception could mask a real problem. Phase 3 tests assert a valid script passes and each mutated rule produces a problem.
- `write` can leak long waits into tests; every Phase 4 retry test patches `write.time.sleep`. Folder collision and failed-language tests catch incorrect folder creation.
- Later phases modify `__main__.py`; Phase 2 and Phase 4 tests exercise `find`/`pick` and `write` after all later edits, so the final re-run of every phase block catches wiring regressions.

## Open questions
- Assumption: `min_words` is an optional whole-number `Show` field defaulting to 0; `suggest` counts words in the chosen items’ `title` and `text`, while `write` counts words in the fact sheet excluding `story`, `fetched`, and `rule`.
- Assumption: `pick --out` writes `{"number", "languages", "note"}` and, when the body contains a topics comment, also `"day"` and the selected `"story"`; `write --pick` accepts that shape or a richer pick with `episode`, `day`, `story`/`topic`, and `pitch`.
- Assumption: in a two-language show, no language word in a pick means all languages; both English and Chinese words also means all languages.
- Assumption: `checks.CARDS` maps card type names to schema dicts; a segment card is normally `{"type": <name>, ...fields}` and the checker also tolerates a one-key `{<name>: {...}}` form.
- Assumption: `facts` may be a list of sections or a dict with `sections`/`facts`; proof uses section `title`/`lines`, plus optional `checks.proof(facts)`, and never `facts["story"]`.
- Assumption: `timing.length` counts only line texts, using CJK character count for lines containing Chinese and English word count otherwise, plus per-line and per-segment overhead and beats.
- Assumption: `check --episode` reads `script.json` and `facts.json` from the episode folder and uses `script["lang"]` as the language.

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

