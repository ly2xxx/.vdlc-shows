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
- `sources.py` has `items(done)` and `facts(topic)`. `stage.py` has `Show(script)` with `duration`, `frame(t)` and `stills()`, and `host_sheet()`. The names in `prompts.py` and `checks.py` are settled in piece 2.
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

`find`, `pick` and `write`: the topics issue, the marker of stories already made, the pick with its note and language, the tries, the length, and the number checks in English and Chinese. What is true for only one show stays in its `checks.py` and `sources.py`. Exact names are added before the piece starts.

## Piece 3: Voice, sound and video

`voice` and `film`: Kokoro in both languages with each one's way of reading numbers aloud, the timing, the crowd sounds of both shows, the mix at about -15 LUFS, and the encoding from any `stage.Show`. One shared cache for the voice model. Exact names are added before the piece starts.

## Piece 4: Script book and report

`book` and `report`: the PDF and `script.md` in both languages, `cover.jpg` from the first still, and the **What was made** table for the summary, the pull request, the issue and the email. Exact names are added before the piece starts.

## Piece 5: The staged workflow

`.github/workflows/vdlc-github-show.yml` (`workflow_call`), one job for each stage: `1 · Find the stories`, `2 · Write the script`, `3 · Record the voice`, `4 · Film the video`, `5 · Make the script book` (3 to 5 once for each language, side by side), `6 · Open the pull request`, and `Report what went wrong` after a failure. The hours, the comment trigger, the label and the permission to pick stay in the show's own workflow, from `templates/show.yml`. The jobs hand files on as artifacts kept for 1 day; videos and books are kept for 30. Exact names are added before the piece starts.
