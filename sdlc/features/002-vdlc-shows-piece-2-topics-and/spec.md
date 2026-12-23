<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-2@fef9f49 -->
## Summary
Piece 2 adds the topics-and-scripts stage to `vdlc_shows`: `find` lists the day’s stories even when there are none, `pick` reads a review body or comment, `write` makes per-language episode folders, and `check --episode` also checks a person-changed script. It adds `numbers.py`, `timing.py`, `topics.py`, `scripts.py`, and `write.py`, extends `check.MODULES` and the invented fixture show, and keeps tests offline by replacing `llm.chat_json`.

## Behaviour
1. Given a show and an out-dir with no available stories, when `find` runs, then it writes a valid `topics.md` containing `prompts.INTRO` and the `<prefix>-topics` comment and no story entries.
2. Given earlier review text containing `<!-- <prefix>-story ... -->` comments, when `topics.made(show, text)` is called, then it returns the text inside each comment as a list; given empty text, it returns `[]`.
3. Given `find --done <file>`, when `find` runs, then it calls `topics.made(show, text)` and passes the result to `sources.items(made)`.
4. Given `sources.items(made)` returns items, when `find` runs, then it filters and arranges through `sources.arrange(stories, items, made)` and writes at most 8 stories.
5. Given `prompts.topics(items)` returns `{"stories": [story without "sources"]}`, when `topics.suggest(show, items, made)` runs, then it keeps only stories with known item numbers, each item in at most one story, at most 6 items per story, at least `min_words` in title and text when `min_words` is set, and at most 8 stories; an empty title becomes the first item’s title.
6. Given no `OLLAMA_API_KEY`, a failed model call, or an empty answer, when `topics.suggest` runs, then it calls `sources.arrange([], items, made)` and returns that arranged list without raising.
7. Given item numbers and items, when `topics.story(numbers, items, title="", pitch={})` is called, then it returns a story whose `sources` are the chosen items without `text` and whose empty title becomes the first item’s title.
8. Given `topics.markdown(show, day, stories, languages)`, when it renders, then `{language}` in `prompts.INTRO` becomes `All`, `English`, or `Chinese`, each story appears, and the last comment is `<!-- <prefix>-topics <day> <JSON> -->` containing the languages and stories with no `text` and no `--`.
9. Given a show’s `sources.py` has `above(story)` or `below(story)`, when `topics.markdown` renders that story, then `above` text stands above the pitch and `below` text stands in place of the source line.
10. Given a valid `<prefix>-topics` comment, when `topics.read_topics(show, body)` is called, then it returns `(day, languages, stories)` from that comment.
11. Given a missing or damaged `<prefix>-topics` comment, when `topics.read_topics` is called, then it raises `ValueError`.
12. Given a two-language show and `/pick 2 chinese focus on the price`, when `topics.parse_pick(show, comment)` is called, then it returns number 2, the Chinese language selection, and note `focus on the price`.
13. Given a two-language show, when `parse_pick` sees `all`, `both`, `english`, `en`, `chinese`, `zh`, `英文`, `中文`, or `双语`, then it reads that word as a language word and not as part of the note.
14. Given a one-language show, when `parse_pick` sees a language word, then it does not read that word as a language and returns the show’s only language.
15. Given a comment with a missing or non-integer pick number, when `parse_pick` is called, then it raises `ValueError`.
16. Given a script answer, when `scripts.tidy(answer, cards)` is called, then it keeps only the script fields and drops empty optional fields.
17. Given a missing or empty script, facts, or language, when `scripts.check(show, script, facts, language)` is called, then it raises.
18. Given a segment section whose `title` or `lines` are not in the facts, when `scripts.check` runs, then it returns a problem; `checks.proof(facts)` is also proof when present, and the pitch is never proof.
19. Given any number seen or heard in the script that is not in the proof, when `scripts.check` runs, then it returns a problem.
20. Given `checks.CARDS`, when `scripts.check` validates a card, then a number field enforces the most letters, `int` enforces a whole number, `(least, most, letters)` enforces a list within those bounds, an object enforces its nested fields, `?` names may be absent, and a Chinese character counts as two letters.
21. Given a hook longer than `checks.HOOK` letters, when `scripts.check` runs, then it returns a problem, counting a Chinese character as two letters.
22. Given a script with a beat not in `timing.BEATS`, when `scripts.check` runs, then it returns a problem.
23. Given a script whose `timing.length(script)` is outside `show.seconds`, when `scripts.check` runs, then it returns a problem.
24. Given a Chinese-line script or an English-line script, when `scripts.check` tests language rules, then a Chinese line must be Chinese and an English line must contain no Chinese, otherwise a problem is returned.
25. Given `checks.problems(script, facts, language)` returns problems, when `scripts.check` runs, then those problems are included in its returned problems.
26. Given a Chinese script with `names` as `[{"en", "zh"}]`, when `scripts.check` runs, then each `en` must be in the proof and the returned names are the listed names; a script with `adaptation` must have 5 to 16 entries of `{"en", "zh", "why"}`.
27. Given an English script, when `scripts.check` runs, then its returned names are capitalised words not in the proof, for a person to read.
28. Given text with amounts, when `numbers.numbers(text)` is called, then the set contains `4K` as 4 and 4000, `twenty-one` as 21, `nineteen eighty-four` as 1984, `half a million` as 500000, `三万五` as 35000, `1亿5000万` as 150000000, `两点五` as 2.5, and `百分之五十` as 50.
29. Given `numbers.invented(text, known)`, when a number is 0 to 3 it is not reported; when `4K` and 4000 is known it is not reported; when `三点一个` and either its time reading or 3.1 is known it is not reported; other unknown numbers are listed.
30. Given a script, when `timing.length(script)` is called, then its seconds are the sum of English words/2.6 or Chinese characters/4.2, 0.35 after each line, 0.4 between segments, and `beat_seconds` for each beat.
31. Given a beat, when `timing.beat_seconds(beat)` is called, then it returns 2.2 for big, applause, cheer, or roar; 1.9 for trombone or dial-up; 1.6 for laugh, groan, or shout; otherwise 1.2.
32. Given seconds, when `timing.clock(seconds)` is called, then it returns `m:ss`, such as `2:05`.
33. Given a pick for a topic, when `write.run` prepares facts, then it uses `sources.facts(topic)` and adds `fetched`, `rule`, and `story` with the pitch and note; if there are fewer than `min_words`, it stops and makes no book.
34. Given each chosen language, when `write.run` writes, then it tries up to 3 times with `prompts.script(facts, language, source)`, sends a refused try back with its problems, waits 20 seconds after a failed service, and stops at once when there is no key.
35. Given a language succeeds, when `write.run` writes it, then the folder is `<episode>` for the main language and `<episode>-zh` for Chinese, or `-2` when taken, and it contains `facts.json`, `script.json`, and `check.json` with `problems`, `names`, `seconds`, and `tries`.
36. Given a language fails after its tries, when `write.run` finishes, then no folder exists for that language and `failed` lists that language with its problems.
37. Given books are made, when `write.run` writes `made.json`, then it has `episode`, `day`, `number`, `marker` from `sources.mark`, `books` with language and folder, and `failed` with language and problems; an empty marker emits the one-line GitHub warning.
38. Given no book is made, when `write.run` completes, then it returns exit code 1.
39. Given `pick` with a body file and either `--pick` or `--comment`, when the command runs, then it calls `parse_pick` and writes the result to `--out`; damaged data exits 2 through the existing `ValueError` handling.
40. Given `check --episode <folder>`, when the command runs on a person-changed episode, then it also checks the episode’s script and reports its problems and names.
41. Given `check.MODULES`, when it lists a show’s required names, then `sources` includes `arrange` and `mark`, `prompts` includes `INTRO`, `topics`, and `script`, and `checks` includes `CARDS`, `HOOK`, and `problems`; optional `above`, `below`, and `proof` are not required.
42. Given a show module defines a required non-callable name such as `prompts.INTRO`, `checks.CARDS`, or `checks.HOOK`, when `check` inspects the module, then it treats that name as present.
43. Given `tests/fixtures/show`, when the fixture is loaded, then it exposes the new names `arrange`, `mark`, `INTRO`, `topics`, `script`, `CARDS`, `HOOK`, and `problems`.
44. Given the offline test suite, when Piece 2 tests run, then they replace `llm.chat_json` and need no network, key, mail server, or model download, using `tests/fixtures/show`.
45. Given the existing tests, when the full suite runs, then they still pass.

## Interfaces
```text
vdlc_shows/numbers.py
def numbers(text: str) -> set
def invented(text: str, known: set) -> list

vdlc_shows/timing.py
BEATS contains exactly: laugh, applause, cheer, groan, gasp, shout, roar, rimshot, trombone, air horn, error chime, dial-up
def length(script: dict) -> float
def beat_seconds(beat: str) -> float
def clock(seconds: float) -> str

vdlc_shows/topics.py
def made(show: settings.Show, text: str) -> list[str]
def suggest(show: settings.Show, items: list[dict], made: list[str]) -> list[dict]
def story(numbers: list[int], items: list[dict], title: str = "", pitch: dict = {}) -> dict
def markdown(show: settings.Show, day: str, stories: list[dict], languages: list[str]) -> str
def read_topics(show: settings.Show, body: str) -> tuple[str, list[str], list[dict]]
def parse_pick(show: settings.Show, comment: str) -> tuple[int, list[str], str]

vdlc_shows/scripts.py
def tidy(answer: dict, cards: dict) -> dict
def check(show: settings.Show, script: dict, facts: object, language: str) -> tuple[list[str], list]

vdlc_shows/write.py
def run(show: settings.Show, pick, root: Path, made) -> int

vdlc_shows/check.py
MODULES: dict[str, tuple[str, ...]]  # add sources: "arrange", "mark"; prompts: "INTRO", "topics", "script"; checks: "CARDS", "HOOK", "problems"
def _has(module: object, path: str) -> bool  # must accept required non-callable names
def run(folder: Path) -> Report  # unchanged signature

vdlc_shows/__main__.py
def _find(args: argparse.Namespace) -> int
def _pick(args: argparse.Namespace) -> int
def _write(args: argparse.Namespace) -> int
def _check(args: argparse.Namespace) -> int  # extended with --episode

find: --out-dir <dir> required; --done <file> optional; --language <word> optional; --date <day> optional
pick: --body-file <file> required; --pick <n> optional; --note optional; --language optional; --comment <text> optional; --out <file> required
write: --pick <file> required; --root <episodes> required; --made <file> required
check: --episode <folder> optional
Each command has --show required.

tests/fixtures/show/sources.py
def arrange(stories, items, made)
def mark(topic, facts, day)

tests/fixtures/show/prompts.py
INTRO
def topics(items)
def script(facts, language, source)

tests/fixtures/show/checks.py
CARDS
HOOK
def problems(script, facts, language)
```

## Out of scope
- Later pieces for recording voice, filming video, making the script book, opening pull requests, and the workflow that runs all of this.
- Real show names, hosts, sports, feeds, or jokes in the engine; show-specific needs stay in show folders.
- Changes to the shows themselves.
- 3D hosts, new voices, posting to video sites, and the films engine.

## Open questions
- The approved text says `at least min_words in title and text`, while the shown story shape has no `text` field. Assumption: this checks the source item’s `title` and `text`.
- The exact shape of the `pick` output file written by `pick --out` is not shown. Assumption: it is the data that `write --pick` reads, containing the pick number, languages, and note.
- The source of the `<episode>` folder name and the exact `write --pick` / `write --made` file shapes are not shown. Assumption: the pick input supplies the episode/day/number/topic/pitch/note, and `--made` is the output path for `made.json`.
- `parse_pick`’s language return type is not shown. Assumption: it returns a list of language codes: `all`/`both`/`双语` gives `show.languages`, English words give `["en"]`, and Chinese words give `["zh"]`.
- `find --language` and `find --date` defaults are not shown. Assumption: no `--language` means all languages, and no `--date` means the current day.
- The exact keys inside the `pitch` dict passed to `topics.story` are not shown. Assumption: the caller supplies the story’s pitch fields, with `why`, `angle`, `hook`, and `joke` as the named story shape.
- Whether `scripts.check`’s `names` and `adaptation` are optional script fields or only check outputs is not fully shown. Assumption: they are optional script fields when present.
- The internal signature for `check --episode` is not shown. Assumption: `check.run(folder: Path) -> Report` remains unchanged and the command reads the episode folder for the added script check.
