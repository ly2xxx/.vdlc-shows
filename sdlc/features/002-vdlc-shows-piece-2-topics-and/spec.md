<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-2@0e1cdf0 -->
## Summary
Adds the topics-and-scripts stage to `vdlc_shows`: `find` lists the day's stories, `pick` records one, and `write` makes per-language scripts with checks. New engine modules are `numbers.py`, `timing.py`, `topics.py`, `scripts.py` and `write.py`, while `check`, `settings`, `__main__`, the invented fixture show and the README are extended.

## Behaviour
1. Given text containing amounts in figures, when `numbers.numbers` runs, then the result includes every figure amount, with `4K` contributing both `4` and `4000`.
2. Given text containing English number words, when `numbers.numbers` runs, then it recognises examples including `twenty-one` as `21`, `nineteen eighty-four` as `1984` and `half a million` as `500000`.
3. Given text containing Chinese numerals, when `numbers.numbers` runs, then it recognises examples including `三万五` as `35000`, `1亿5000万` as `150000000`, `两点五` as `2.5` and `百分之五十` as `50`.
4. Given empty text, when `numbers.numbers` and `numbers.invented` run, then they return an empty set and an empty list respectively.
5. Given text and known amounts, when `numbers.invented` runs, then it returns amounts not in `known`, except that `0` through `3` are not reported, `4K` is satisfied when `4000` is known, and `三点一个` is satisfied when either the time or `3.1` is known.
6. Given a script, when `timing.length` runs, then it returns seconds using 2.6 English words or 4.2 Chinese characters a second, plus 0.35 seconds after each line and 0.4 seconds between segments.
7. Given a beat, when `timing.beat_seconds` runs, then it returns 2.2 for `big`, `applause`, `cheer` or `roar`; 1.9 for `trombone` or `dial-up`; 1.6 for `laugh`, `groan` or `shout`; and 1.2 otherwise; and `timing.BEATS` lists exactly `laugh`, `applause`, `cheer`, `groan`, `gasp`, `shout`, `roar`, `rimshot`, `trombone`, `air horn`, `error chime` and `dial-up`.
8. Given `125` seconds, when `timing.clock` runs, then it returns `2:05`.
9. Given earlier pull-request text containing `<!-- <prefix>-story ... -->` markers, when `topics.made` runs, then it returns the text in each marker as a list; given text without markers, it returns an empty list.
10. Given a `--done` file for `find`, when `find` obtains items, then it passes the `topics.made` result to `sources.items(made)` so stories already made are left out.
11. Given a model answer with stories, when `topics.suggest` runs, then it keeps only known item numbers, each item in one story, at most 6 items per story, at least the show's `min_words` in the story title and text, and at most 8 stories, using the first item's title when a title is empty.
12. Given a model answer, when `topics.suggest` finishes filtering, then it returns `sources.arrange(stories, items, made)` and keeps at most 8 items from that arranged list.
13. Given no key, a failed model answer, an empty answer, or `{"stories": []}`, when `topics.suggest` runs, then it returns `sources.arrange([], items, made)` and does not raise.
14. Given item numbers, items, title and pitch, when `topics.story` runs, then it returns a story with `items`, `title`, `why`, `angle`, `hook`, `joke` and `sources`, where each source is its item without `text`.
15. Given a show, day, stories and languages, when `topics.markdown` runs, then it writes `prompts.INTRO` with `{language}` filled, each story, any optional `sources.above(story)` or `sources.below(story)` text in the required places, and last the `<!-- <prefix>-topics <day> {"date", "languages", "topics": [stories]} -->` comment with no `text` and no `--` inside.
16. Given a list made without the model or no stories at all, when `topics.markdown` runs, then the Markdown says so and still contains a valid topics comment.
17. Given generated topics Markdown, when `topics.read_topics` runs, then it returns the day, languages and stories from the comment; given missing or damaged marker data, it raises `ValueError`.
18. Given `/pick 2 chinese focus on the price` for a two-language show, when `topics.parse_pick` runs, then it returns number `2`, languages `["zh"]` and note `focus on the price`.
19. Given a language word after the number on a two-language show, when `topics.parse_pick` runs, then it accepts only `all`, `both`, `english`, `en`, `chinese`, `zh`, `英文`, `中文` and `双语`.
20. Given no language word after the number, or a one-language show even when a language word is present, when `topics.parse_pick` runs, then `languages` is empty and the issue's own languages count.
21. Given missing or damaged pick data, when `topics.parse_pick` runs, then it raises `ValueError`.
22. Given a show, body, number, languages and note, when `topics.pick` runs, then it returns a dict with `episode`, `day`, `number`, `languages`, `topic` and `note` when there is one, and the episode slug has at most 60 letters and ends at a whole word.
23. Given `find` is run without `--language` or `--date`, when it writes `topics.md`, then it uses every language of the show and today in UTC.
24. Given `find` is run with or without stories, when it writes `<out-dir>/topics.md`, then the file is valid and contains the topics comment, including `topics: []` when there are no stories.
25. Given a body file and either `--pick` or `--comment`, when the `pick` command runs, then it writes the `topics.pick` dict to the `--out` file.
26. Given `write.run` has a pick, when it builds facts, then it uses `sources.facts(topic)` with `fetched`, `rule` and `story` added, where `story` contains the pitch and note.
27. Given a story with fewer than `min_words` of news, when `write.run` runs, then it stops without creating episode folders and exits `1`.
28. Given multiple chosen languages, when `write.run` runs, then it tries the main language first and gives each language up to 3 tries of `prompts.script(facts, language, source)`, where `source` is the script already made.
29. Given a refused script try, when `write.run` retries, then the problems are passed back; given a failed service, it waits 20 seconds for that try; given no key, it stops at once.
30. Given the main language succeeds, when `write.run` creates its folder, then the folder is `<episode>`; given the other Chinese language succeeds, the folder is `<episode>-zh`; if the target folder exists, `-2` is used.
31. Given a successful language folder, when `write.run` finishes it, then the folder contains `facts.json`, `script.json` and `check.json`.
32. Given a finished language, when `check.json` is written, then it contains `problems`, `names`, `seconds` and `tries`.
33. Given `write.run` finishes, when `made.json` is written, then it contains `episode`, `day`, `number`, `marker`, `books` with `language` and `folder`, and `failed` with `language` and `problems`.
34. Given `sources.mark` returns an empty marker, when `write.run` runs, then a one-line GitHub warning is printed and `marker` in `made.json` is empty.
35. Given a language fails, when `write.run` finishes, then no folder remains for that language, it appears in `failed`, and if no book is made the exit code is `1`.
36. Given a script answer, when `scripts.tidy` runs, then it keeps only script fields and drops empty optional fields.
37. Given an empty, missing or wrongly typed script or facts, when `scripts.check` runs, then it does not raise and returns problems.
38. Given a script with an invalid shape, when `scripts.check` runs, then it reports problems for anything outside `end_card` 1 to 3 texts, 6 to 9 segments, 1 to 4 lines a segment, and allowed moods `happy`, `excited`, `shock` and `deadpan`.
39. Given a script, when `scripts.check` runs, then it reports a problem when `timing.length(script)` is outside `show.seconds` or when an optional beat is not in `timing.BEATS`.
40. Given a Chinese script, when `scripts.check` runs, then it reports a problem for a line without Chinese; given an English script, it reports a problem for a line containing Chinese.
41. Given a script with card or hook fields, when `scripts.check` runs, then it enforces `checks.CARDS` field rules, `checks.HOOK` as the hook's maximum letters, Chinese characters as two letters, and optional `?` fields as optional.
42. Given a script, when `scripts.check` runs, then proof is each section's `title` and `lines` in the facts plus `checks.proof(facts)` when present, never the pitch, and every number seen or heard that is absent from the proof becomes a problem.
43. Given a script and facts, when `scripts.check` runs, then problems returned by `checks.problems(script, facts, language)` are added to the result.
44. Given an English script, when `scripts.check` runs, then `names` contains capitalised words not in the proof; given a Chinese script, `names` contains the listed names and each listed `en` must be in the proof.
45. Given a script adapted from another, when `scripts.check` runs, then an `adaptation` must have 5 to 16 entries, each with `en`, `zh` and `why`.
46. Given `check.MODULES`, when it is read, then `sources` requires `items`, `facts`, `arrange`, `mark`; `prompts` requires `INTRO`, `topics`, `script`; `checks` requires `CARDS`, `HOOK`, `problems`; and capital names are values, not functions.
47. Given `tests/fixtures/show`, when its modules are checked, then `sources.py`, `prompts.py` and `checks.py` expose the new names required by `check.MODULES`.
48. Given `check --episode <folder>`, when the script was changed by a person, then it checks that script through `scripts.check` and exits `1` if there are problems and `0` otherwise.
49. Given the README, when `tests/test_project.py` reads it, then it names every command, new file and new setting, including `find`, `pick`, `write`, `check`, `mail`, `numbers.py`, `timing.py`, `topics.py`, `scripts.py`, `write.py` and `min_words`.
50. Given the offline test suite, when `python -m pytest -q` runs, then tests replace `vdlc_shows.llm.chat_json` for model calls and need no network, key, mail server or model download.
51. Given the existing repository, when the full test suite runs, then the existing tests still pass alongside the new tests.

## Interfaces

**`vdlc_shows/numbers.py`** (new)
```python
def numbers(text: str) -> set
def invented(text: str, known: set) -> list
```

**`vdlc_shows/timing.py`** (new)
```python
BEATS: tuple[str, ...]

def length(script: dict) -> float
def beat_seconds(beat: str) -> float
def clock(seconds: float) -> str
```

**`vdlc_shows/topics.py`** (new)
```python
def made(show: settings.Show, text: str) -> list[str]
def suggest(show: settings.Show, items: list[dict], made: list[str]) -> list[dict]
def story(numbers: list[int], items: list[dict], title: str = "", pitch: dict = {}) -> dict
def markdown(show: settings.Show, day: str, stories: list[dict], languages: list[str]) -> str
def read_topics(show: settings.Show, body: str) -> tuple[str, list[str], list[dict]]
def parse_pick(show: settings.Show, comment: str) -> tuple[int, list[str], str]
def pick(show: settings.Show, body: str, number: int, languages: list[str], note: str) -> dict
```

**`vdlc_shows/scripts.py`** (new)
```python
def tidy(answer: dict, cards: dict) -> dict
def check(show: settings.Show, script: dict, facts: dict, language: str) -> tuple[list[str], list[dict]]
```

**`vdlc_shows/write.py`** (new)
```python
def run(show: settings.Show, pick: dict, root: Path, made: Path) -> int
```

**`vdlc_shows/settings.py`** (change)
```toml
# show.toml accepts one optional setting; default 0
min_words = 0
```

**`vdlc_shows/check.py`** (change)
```python
MODULES = {
    "sources": ("items", "facts", "arrange", "mark"),
    "prompts": ("INTRO", "topics", "script"),
    "checks": ("CARDS", "HOOK", "problems"),
    "stage": ("Show", "host_sheet", "Show.frame", "Show.stills"),
}

def _has(module: object, path: str) -> bool
def run(folder: Path) -> Report
```

**`vdlc_shows/__main__.py`** (change)
```python
def _check(args: argparse.Namespace) -> int
def _find(args: argparse.Namespace) -> int
def _pick(args: argparse.Namespace) -> int
def _write(args: argparse.Namespace) -> int
def main(argv: list[str] | None = None) -> int
```

CLI shapes:
```text
find --show <folder> --out-dir <dir> [--done <file>] [--language <word>] [--date <day>]
pick --show <folder> --body-file <file> (--pick <n> [--note] [--language] | --comment <text>) --out <file>
write --show <folder> --pick <file> --root <episodes> --made <file>
check --show <folder> [--episode <folder>]
```

**`tests/fixtures/show/sources.py`** (change)
```python
def items(done: list[str]) -> list[dict]
def facts(topic: dict) -> dict
def arrange(stories: list[dict], items: list[dict], made: list[str]) -> list[dict]
def mark(topic: dict, facts: dict, day: str) -> str
```

**`tests/fixtures/show/prompts.py`** (change)
```python
INTRO: str

def topics(items: list[dict]) -> str
def script(facts: dict, language: str, source: dict | None) -> str
```

**`tests/fixtures/show/checks.py`** (change)
```python
CARDS: dict
HOOK: int

def problems(script: dict, facts: dict, language: str) -> list[str]
```

## Out of scope
Recording voice, filming video, making the script book, opening pull requests, and the workflow that runs all of this.
Real show names, hosts, sports, feeds or jokes in the engine; show-specific needs stay in show folders.
Changes to the shows themselves, 3D hosts, new voices, posting to video sites, and the films engine.

## Open questions
- The design names the `show.toml` setting `min_words` but does not name the accessor on `Show`; assumed `Show.min_words: int`, default `0`, validated as a non-negative whole number.
- The accepted words for `find --language` are not specified; assumed the same language words as `topics.parse_pick`, with no `--language` meaning every language of the show.
- The folder suffix for a second language when the show's main language is not English is not specified; assumed the main language uses `<episode>` and each non-main language uses `-<language>`, preserving `-zh` for Chinese.
- The exact notice wording for “made without the model”, “no stories” and the empty-marker warning is not specified; assumed tests assert the required notice exists and that warnings use the existing one-line GitHub warning form, not exact wording.
- The internal reporting shape for `check --episode` is not specified; assumed it uses the existing `Report` and exits `1` when `scripts.check` returns problems, `0` otherwise.
- The approved CLI text shows `[--note] [--language]` without value placeholders; assumed they take a note text and a language word respectively.
