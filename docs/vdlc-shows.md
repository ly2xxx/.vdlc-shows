# VDLC shows: the engine

One engine for daily cartoon stand-up shows. A show is a folder in a studio repository with its settings, sources, prompts, host and stage. The engine finds the stories, writes and checks the script, records the voice, films the video, makes the script book and opens the pull request. The first two shows are in [`yang_film_studio`](https://github.com/ly2xxx/yang_film_studio); the whole move is planned in its [`docs/vdlc-shows.md`](https://github.com/ly2xxx/yang_film_studio/blob/main/docs/vdlc-shows.md), and this document covers the engine.

It is built in 5 pieces, one SDLC feature each, in order. Each piece builds on the code the earlier ones merged: extend those files, never redesign them.

## Rules for every piece

- **Code**: one Python 3.12 package, `vdlc_shows/`, run as `python -m vdlc_shows <command> --show <folder>` from the root of the studio repository. `__main__.py` only reads the arguments and calls the other modules; `main(argv=None)` returns the exit code. A library that not every command needs (Pillow, NumPy, ReportLab, Kokoro) is imported by the module that uses it, and that module by its command.
- **No show in the engine**: no name, host, sport, feed or joke of a real show in `vdlc_shows/`, the workflows or the templates. What only one show needs comes from its folder.
- **Settings**: names are made from the show's `prefix`. The prefix `test-night` gives the label `test-night-topics`, the marker `test-night-story`, the branch `test-night/...`, the file `test-night-<episode>.pdf` and the variable `TEST_NIGHT_MODEL`. The two shows depend on these forms.
- **Moved, not rewritten**: most code comes from the two shows, and its behaviour stays as the piece describes it.
- **Secrets**: `OLLAMA_API_KEY`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO` and optional `MAIL_SERVER`, `MAIL_PORT` come from the environment. None is ever printed. Missing or wrong mail settings never stop a run. An error's own words can repeat a secret, so where secrets are used a message gives only the kind of error.
- **Text for GitHub**: a warning is one line, `::warning title=<title>::<text>`, with `%` written as `%25`. No outside text stands inside a workflow's `run:`; it goes through `env:`.
- **Tests**: pytest, in `tests/test_<module>.py`, offline: no network, key, mail server or model download. They use the invented show in `tests/fixtures/show`, never a real one. `tests/conftest.py` removes the variables above, and `GITHUB_STEP_SUMMARY`, from every test.
- **Packages**: `requirements.in` names what the engine uses, `requirements.txt` pins it. A piece adds only what it uses.
- **Actions** are pinned to a full commit, with the version in a comment.
- **Never in scope**: 3D hosts, new voices, posting to video sites, the films engine (`ly2xxx/.vdlc-films`), changes to the shows themselves.

## Facts the plan must not guess

- A show's folder holds `show.toml`, `sources.py`, `prompts.py`, `checks.py`, `stage.py`, optional modules of its own that those import with `from . import look`, and `episodes/`. It has no `__init__.py`.
- `sources.py` has `items(made)`, `facts(topic)`, `arrange(stories, items, made)` and `mark(topic, facts, day)`; `prompts.py` has `INTRO`, `topics(items)` and `script(facts, language, source)`; `checks.py` has `CARDS`, `HOOK` and `problems(script, facts, language)`. Piece 2 says what each does. `stage.py` has `Show(script)` with `duration`, `frame(t)` and `stills()`, and `host_sheet()`.
- Python 3.12 reads TOML with `tomllib` (standard library, binary file); a syntax error is `tomllib.TOMLDecodeError`, a `ValueError`.
- Ollama: `POST {host}/api/chat` with `{"model", "messages": [{"role": "user", "content"}], "stream": false, "format": "json"}` and `Authorization: Bearer <key>` answers `{"message": {"content": "<JSON as text>"}}`. The default host is `https://ollama.com`.
- Pinned versions the shows use: `markdown==3.11.4`. Checks use `ruff==0.17.8` and actionlint 1.7.7: `actionlint_1.7.7_linux_amd64.tar.gz` from its GitHub release `v1.7.7`, SHA-256 `023070a287cd8cccd71515fedc843f1985bf96c436b7effaecce67290e7e0757`, run as `./actionlint -shellcheck= -pyflakes=`.
- Pinned actions: `actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0`, `actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0`.
- The pipeline installs `requirements.txt` and pytest, and runs `python -m pytest -q` from the root.

## Done

**Piece 1** (`001-vdlc-shows-piece-1-the-base`):

- `settings.py`: `load(folder) -> Show`, `SettingsError.problems`, `DEFAULT_MODEL`, `LANGUAGES`. `Show` has `folder`, `name`, `host`, `prefix`, `languages`, `seconds`, `voices`, `model`, `text_model`, `env(setting, default="")`, `voice(language)` and `module(name)`, which gives the same module each time it is asked.
- `report.py`: `Report(title)` with `add`, `failed`, `markdown()`, `emit()`; `warning(title, text)` prints a one-line GitHub warning. Use it for every warning.
- `check.py`: `run(folder) -> Report`; `MODULES` lists the names each file of a show must have. A later piece that calls a new name adds it there and to `tests/fixtures/show`.
- `llm.py`: `chat_json(prompt, model, timeout=300)`, `available()`, `LlmError`. `mail.py`: `send(show, subject, body_file, files)`.
- `__main__.py`: `command(name, run, text)` inside `main` adds a command with `--show`; each command has its own `_name(args) -> int`, which imports what it needs.
- `tests/conftest.py`: `folder`, a copy of the invented show to change. `tests/test_project.py` checks that no show is named in the engine and that the README names each command and setting.

## Piece 1: The base

A show's folder can be read and checked, the model can be asked, and an email can be sent.

- **`vdlc_shows/settings.py`**: `load(folder) -> Show`. `Show` is a frozen dataclass: `folder: Path` (absolute), `name`, `host`, `prefix`, `languages: tuple[str, ...]`, `seconds: tuple[int, int]`, `voices: dict[str, str]`, `model`.
  - `show.toml` has those keys except `folder`; `voices` is a table with one voice for each language, and `model` may be left out (`deepseek-v4.1-flash:cloud`). `name`, `host`, `model` and each voice are text that isn't empty. `prefix` matches `[a-z][a-z0-9]*(-[a-z0-9]+)*`. `languages` is `en`, `zh` or both, without repeats, the show's main one first. `seconds` is the shortest and longest set, two whole numbers above 0, rising.
  - Anything else, an unknown key included, raises `SettingsError(ValueError)` whose `problems: list[str]` has every problem, not only the first. A missing or unreadable `show.toml` is one too.
  - `Show.env(setting, default="")` reads `<PREFIX>_<SETTING>`, stripped; empty counts as not set. `Show.text_model` is `env("MODEL", model)`. `Show.voice(language)` reads `VOICE` for the first language and `VOICE_<LANGUAGE>` for another, with `voices` as the default.
  - `Show.module(name)` imports `<folder>/<name>.py` so that its own `from . import look` works, without changing `sys.path`; two folders never share a module. A missing file is a `SettingsError`; an error inside the file is passed on.
- **`vdlc_shows/report.py`**: `Report(title)` with `add(status, item, note="")`, status `ok`, `warn`, `skip` or `fail` (another is a `ValueError`), `failed`, `markdown()` (a heading and the table `| Status | Item | Note |`, with `|` and line breaks made safe) and `emit()`, which prints it and appends it to `GITHUB_STEP_SUMMARY` when that is set.
- **`check`**: one row each for `show.toml`; for `sources.py`, `prompts.py`, `checks.py` and `stage.py` (there, imports, and has the names under Facts); for the key (`warn` without it); and for the mail settings (`skip` without all three). With a bad `show.toml` its problems are the rows, and the modules aren't tried. An error inside a show's file becomes a row, not a traceback. Exit code 1 with a `fail`, else 0.
- **`vdlc_shows/llm.py`**: `LlmError(RuntimeError)`, `available()`, and `chat_json(prompt, model, timeout=300) -> dict | list`: asks once, and once more if the answer isn't JSON; then, or without a key, `LlmError`. `OLLAMA_HOST` replaces the default host. A network error is passed on.
- **`vdlc_shows/mail.py`** and `mail --show <folder> --subject <text> --body-file <file> [--attach <file>]...`: `send(show, subject, body_file, files) -> bool`.
  - Without the user, password and address it prints `mail: skipped (MAIL_USERNAME, MAIL_PASSWORD and MAIL_TO are not all set)`. A setting or server that fails prints one warning titled `<name> mail`. Both exit 0; only a missing body file is an error.
  - The email has the body as text and as HTML (`markdown`, extension `extra`, the inside of `<details>` formatted too), without HTML comments. The subject is one line. Files are attached in order while they stay under 17 MiB together; a larger one is left out and named in the body; a missing one is left out. SSL, `smtp.gmail.com`, port 465, 60 seconds.
- **`main`**: an `OSError` or `ValueError` prints `error: ...` to stderr and exits 2.
- **`tests/fixtures/show`**: "Test Night", host "Pip", prefix `test-night`, `en` and `zh`, 120 to 185 seconds, with the four modules and a `look.py` that `stage.py` imports.
- **`.github/workflows/tests.yml`**: on pull requests and on pushes to `main`, read-only: Ruff, actionlint and the tests. `ruff.toml` selects `E4`, `E7`, `E9` and `F`. `.gitignore` covers caches, `.venv/`, `*.wav` and `*.mp4`. `README.md`: what the engine is, a show's files, the commands, the settings.

## Piece 2: Topics and scripts

`find` lists the day's stories, `pick` takes one, `write` makes its script in each chosen language. Tests replace `llm.chat_json`.

**Data.** An item is `{"key", "source", "title", "url", "date", "text": [paragraphs]}` and any other JSON of the show's. A story is `{"items": [numbers from 1], "title", "why", "angle", "hook", "joke", "sources": [its items without "text"]}`. A script is `{"lang", "title", "logline", "end_card": [1 to 3 texts], "segments": [6 to 9]}`; a segment is `{"name", "hook", "card", "lines": [1 to 4]}`; a line is `{"text", "mood"}` (happy, excited, shock, deadpan), with optional `"direction"` and `"beat"`. `show.toml` may have `min_words` (whole number, 0 without it): the fewest words of news a story needs.

**`numbers.py`**: `numbers(text) -> set` of every amount in figures, English words or Chinese numerals: `4K` is 4 and 4000, `twenty-one` 21, `nineteen eighty-four` 1984, `half a million` 500000, `三万五` 35000, `1亿5000万` 150000000, `两点五` 2.5, `百分之五十` 50. `invented(text, known) -> list`: those not known, except 0 to 3; for `4K` it is enough that 4000 is known. `三点一个` may be a time or 3.1: known either way is enough.

**`timing.py`**: `length(script)` in seconds: 2.6 English words or 4.2 Chinese characters a second, 0.35 after each line, 0.4 between segments, and `beat_seconds(beat)`: 2.2 for big, applause, cheer, roar; 1.9 trombone, dial-up; 1.6 laugh, groan, shout; else 1.2. `BEATS`: laugh, applause, cheer, groan, gasp, shout, roar, rimshot, trombone, air horn, error chime, dial-up. `clock(seconds)`: `2:05`.

**`topics.py`**
- `made(show, text)`: what stands in each `<!-- <prefix>-story ... -->` of earlier pull requests, as a list of texts. `sources.items(made)` leaves those stories out.
- `suggest(show, items, made)`: asks `prompts.topics(items)`, whose answer is `{"stories": [story without "sources"]}`. Kept: known item numbers, each item in one story, at most 6 a story, at least `min_words` in title and text, at most 8 stories. An empty title becomes the first item's. Then `sources.arrange(stories, items, made)` gives the final list (also with no key or a failed or empty answer, when `stories` is `[]`), of which 8 stay. `story(numbers, items, title="", pitch={})` builds one.
- `markdown(show, day, stories, languages)`: `prompts.INTRO` with `{language}` filled in (All, English, Chinese), each story, and last a comment `<!-- <prefix>-topics <day> {"date", "languages", "topics": [stories]} -->`, with no `text`, and no `--` inside. A list made without the model says so, and no story at all says so too. If a show's `sources.py` has `above(story)` or `below(story)`, their text stands above the pitch, and in place of the line of sources.
- `read_topics(show, body) -> (day, languages, stories)` and `parse_pick(show, comment) -> (number, languages, note)`: `/pick 2 chinese focus on the price`. Only a show with two languages reads a language word, and only as the first word after the number: all, both, english, en, chinese, zh, 英文, 中文, 双语. Without one, `languages` is empty and the issue's own languages count. Damaged data is a `ValueError`.
- `pick(show, body, number, languages, note)`: what the command writes and `write` reads: `{"episode": "<day>-<slug of the title>", "day", "number", "languages", "topic": story}` and `"note"` if there is one. The slug has at most 60 letters and ends at a whole word.

**`scripts.py`**: `tidy(answer, cards)` keeps only a script's fields and drops empty optional ones. `check(show, script, facts, language) -> (problems, names)`. It never raises: an empty, missing or wrongly typed script or facts gives problems.
- Proof is each section's `title` and `lines` in the facts, and `checks.proof(facts)` if there is one; never the pitch. Every number seen or heard must be in it.
- `checks.CARDS` gives each card type's fields: a number is the most letters of a text, `int` a whole number, `(least, most, letters)` a list, an object nested fields; `?` after a name means optional. `checks.HOOK` is the hook's most letters. A Chinese character counts as two.
- Also: the shape, `show.seconds`, a beat from `BEATS`, the language (Chinese lines in Chinese, no Chinese in English), then `checks.problems`. A Chinese script has `names` (`[{"en", "zh"}]`, each `en` in the proof); one adapted from another has `adaptation` (5 to 16 of `{"en", "zh", "why"}`).
- `names`: capitalised words not in the proof, for a person to read; in Chinese, the listed names.

**`write.py`**: `run(show, pick, root, made) -> int`. The facts are `sources.facts(topic)` with `fetched`, `rule` and `story` (the pitch and the note) added; fewer than `min_words` stops it. Each language, the main one first, gets up to 3 tries of `prompts.script(facts, language, source)`, `source` being the script already made; a refused try goes back with its problems, a failed service waits 20 seconds a try, and no key stops at once. Folders are `<episode>` and `<episode>-zh`, with `-2` when taken, holding `facts.json`, `script.json` and `check.json` (`problems`, `names`, `seconds`, `tries`). `made.json` has `episode`, `day`, `number`, `marker` (from `sources.mark`, which may be empty: a warning), `books` (`language`, `folder`) and `failed` (`language`, `problems`). A failed language leaves no folder; with no book the exit code is 1.

**Commands**: `find --out-dir <dir> [--done <file>] [--language <word>] [--date <day>]` writes `topics.md`, with no story too; `pick --body-file <file> (--pick <n> [--note] [--language] | --comment <text>) --out <file>`; `write --pick <file> --root <episodes> --made <file>`; `check --episode <folder>` also checks a script a person changed. Each has `--show`. `find` works for every language of the show and for today in UTC when nothing else is asked.

**Phases and files**: (1) `numbers.py`, `timing.py` and their tests. (2) `settings.py`, `topics.py`, `__main__.py`, the fixture's `sources.py` and `prompts.py`, `tests/test_settings.py`, `tests/test_topics.py`. (3) `scripts.py`, `check.py` (its `MODULES` with all the names in the Facts; those in capitals are values, not functions), `__main__.py`, the fixture's `checks.py`, `tests/test_scripts.py`, and `tests/test_check.py`: its test of a `sources.py` without its names must now list the new ones too, so that file is a target, not frozen. (4) `write.py`, `__main__.py`, `tests/test_write.py`, `README.md` with every command, file and setting, and `tests/test_project.py`, which checks the README.

## Piece 3: Voice, sound and video

`voice` and `film`: Kokoro in both languages with each one's way of reading numbers aloud, the timing, the crowd sounds of both shows, the mix at about -15 LUFS, and the encoding from any `stage.Show`. One shared cache for the voice model. Exact names are added before the piece starts.

## Piece 4: Script book and report

`book` and `report`: the PDF and `script.md` in both languages, `cover.jpg` from the first still, and the **What was made** table for the summary, the pull request, the issue and the email. Exact names are added before the piece starts.

## Piece 5: The staged workflow

`.github/workflows/vdlc-github-show.yml` (`workflow_call`), one job for each stage: `1 · Find the stories`, `2 · Write the script`, `3 · Record the voice`, `4 · Film the video`, `5 · Make the script book` (3 to 5 once for each language, side by side), `6 · Open the pull request`, and `Report what went wrong` after a failure. The hours, the comment trigger, the label and the permission to pick stay in the show's own workflow, from `templates/show.yml`. The jobs hand files on as artifacts kept for 1 day; videos and books are kept for 30. Exact names are added before the piece starts.
