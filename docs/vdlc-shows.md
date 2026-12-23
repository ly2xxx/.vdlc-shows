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
- Checks use `ruff==0.17.8` and actionlint 1.7.7: `actionlint_1.7.7_linux_amd64.tar.gz` from its GitHub release `v1.7.7`, SHA-256 `023070a287cd8cccd71515fedc843f1985bf96c436b7effaecce67290e7e0757`, run as `./actionlint -shellcheck= -pyflakes=`.
- Pinned actions: `actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0`, `actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0`, `actions/cache@0057852bfaa89a56745cba8c7296529d2fc39830 # v4.3.0`, `actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02 # v4.6.2`, `actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093 # v4.3.0`.
- In a reusable workflow `job.workflow_repository` and `job.workflow_sha` are the repository and the commit of its own file ([GitHub's contexts](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts#job-context)); `github` and `vars` are the caller's. actionlint 1.7.7 doesn't know the two: `.github/actionlint.yaml` lets exactly them through.
- A job whose `if` has no status function is skipped when any job before it was. The jobs of a matrix write over each other's `outputs`. A job that runs out of time counts as `cancelled`. `download-artifact` with `pattern` finds nothing without failing; with `name` it fails.
- `git add` with two `:(exclude)` patterns can add nothing of a new folder: name the files.
- The pipeline installs `requirements.txt` and pytest, and runs `python -m pytest -q` from the root.

## Done

**Piece 1** (`001-vdlc-shows-piece-1-the-base`):

- `settings.py`: `load(folder) -> Show`, `SettingsError.problems`, `DEFAULT_MODEL`, `LANGUAGES`. `Show` has `folder`, `name`, `host`, `prefix`, `languages`, `seconds`, `voices`, `model`, `text_model`, `env(setting, default="")`, `voice(language)` and `module(name)`, which gives the same module each time it is asked.
- `report.py`: `Report(title)` with `add`, `failed`, `markdown()`, `emit()`; `warning(title, text)` prints a one-line GitHub warning. Use it for every warning.
- `check.py`: `run(folder) -> Report`; `MODULES` lists the names each file of a show must have. A later piece that calls a new name adds it there and to `tests/fixtures/show`.
- `llm.py`: `chat_json(prompt, model, timeout=300)`, `available()`, `LlmError`. `mail.py`: `send(show, subject, body_file, files)`.
- `__main__.py`: `command(name, run, text)` inside `main` adds a command with `--show`; each command has its own `_name(args) -> int`, which imports what it needs.
- `tests/conftest.py`: `folder`, a copy of the invented show to change. `tests/test_project.py` checks that no show is named in the engine and that the README names each command and setting.

**Piece 2** (`002-vdlc-shows-piece-2-topics-and`):

- An item is `{"key", "source", "title", "url", "date", "text": [paragraphs]}` and any other JSON of the show's. A story is `{"items": [numbers from 1], "title", "why", "angle", "hook", "joke", "sources": [its items without "text"]}`. A script is `{"lang", "title", "logline", "end_card": [1 to 3 texts], "segments": [6 to 9]}`; a segment is `{"name", "hook", "card", "lines": [1 to 4]}`; a line is `{"text", "mood"}` (happy, excited, shock, deadpan), with optional `"direction"` and `"beat"`. `show.toml` may have `min_words` (whole number, 0 without it): the fewest words of news a story needs.
- `numbers.py`: `numbers(text) -> set`, `invented(text, known) -> list`, `FREE`. `timing.py`: `timeline(script)` (each line with its segment's `index`, `segment`, `line`, `start`, `seconds`; a line's `"speech"`, its voiced length, is used when it is there), `length`, `line_seconds`, `beat_seconds`, `clock`, `BEATS`, `CJK`.
- `topics.py`: `made`, `suggest`, `story`, `markdown`, `read_topics`, `parse_pick`, `language(show, word, default)`, `pick`, `slug`. A pick is `{"episode", "day", "number", "languages", "topic", "note"?}`.
- `scripts.py`: `check(show, script, facts, language) -> (problems, names)`, `tidy(answer, cards)`, `texts(script)`, `width(text)`, `MOODS`. `check.run(folder, episode=None)` checks one episode's script too.
- `write.py`: `run(show, pick, root, made)`. An episode's folder is `<episode>` in the show's main language and `<episode>-zh` for the Chinese set beside it, with `facts.json`, `script.json` (`"lang"`, and `"adapted_from"` for an adapted set) and `check.json`. `made.json`: `{"episode", "day", "number", "marker", "books": [{"language", "folder"}], "failed": [{"language", "problems"}]}`; `folder` starts with what `--root` says.
- Tests: `test_scripts.py` has `valid(language)`, a script that passes, and its `FACTS`.

**Piece 3** (`003-vdlc-shows-piece-3-voice-sound`):

- `settings.Show.aloud`: the `[aloud]` table of `show.toml`, `{}` without it. `aloud.py`: `speakable(text, words)`, `mandarin(tokenizer, words)`, `sentences`, `pause`, `speed`, `figures`, `pinyin`.
- `timing.py` also has `LEAD`, `WALK_OFF`, `END_CARD`, `FPS`, `tokens(text)` and `apply_timing(folder, script) -> bool`, which gives each line its recorded `speech`, `voice_file` and `parts`. Use it for a book's times.
- `sfx.py`: `RATE`, `cue(beat, seconds)`. `voice.py`: `record(show, folder, speak=None) -> path of timing.json`, `models()`. `film.py`: `make(show, folder) -> path` of `<prefix>-<episode>.mp4`.
- `timing.json`: `{"voice", "lines": [{"speech", "voice_file", "parts": [{"words", "start", "end"}]}]}`, one entry for each line of the script, in order.
- A stage's `Show(script)` gets the timed script, takes its times from `vdlc_shows.timing`, has `duration`, and gives RGB Pillow frames of one even size; the engine sets its `mouth`.
- The model's files are in `VDLC_SHOWS_MODELS` or `~/.cache/vdlc-shows/kokoro`. Filming needs `ffmpeg`.
- Tests: `test_voice.py` has `SET`, a short script, and `Speaker`, a stand-in for the model. `Test Night`'s stage draws real small frames.

**Piece 4** (`004-vdlc-shows-piece-4-script-book`):

- `words.py`: `WORDS`, `PLACES`, `fill`, `places`, `reaction`. `settings.Show.book`: the `[book.en]` and `[book.zh]` tables of `show.toml` with `intro`, `notes` and `words`, `{}` without them. `checks.py` may have `describe(card, language)`.
- `book.py`: `make(show, folder) -> (pdf, pages)` writes `script.md`, `<prefix>-<episode>.pdf` and `cover.jpg`. The PDF needs `fonts-dejavu-core` for English and `fonts-wqy-zenhei` for Chinese; the stage may need them too.
- `episode.py`: `report(show, made, out_dir, links=None, skipped=()) -> title` writes `title.txt`, `pr.md`, `report.md` (issue and email) and `summary.md` (`$GITHUB_STEP_SUMMARY`). It reads the episodes' folders, with the videos where they are there, and `REPO` (`owner/name`), `REF` (the episode's branch or commit), `ISSUE` (number), `RUN_URL` and `PR` (address). A missing one leaves its links out. `pr.md` is needed before `PR` exists: run it again after the pull request is open.
- Commands: `book --show --episode`, `report --show --made --out-dir [--links JSON] [--skipped TEXT]...`; the JSON is `{"<video's file name>": "<address>"}`.
- Tests: `conftest.py` has `fonts`, which puts ReportLab's own fonts in the books. A stage's `stills()` gives one picture for each segment.

## Piece 1: The base

Built: see Done, the [spec](../sdlc/features/001-vdlc-shows-piece-1-the-base/spec.md) and the [build log](../sdlc/features/001-vdlc-shows-piece-1-the-base/build-log.md).

## Piece 2: Topics and scripts

Built: see Done, the [spec](../sdlc/features/002-vdlc-shows-piece-2-topics-and/spec.md) and the [build log](../sdlc/features/002-vdlc-shows-piece-2-topics-and/build-log.md).

## Piece 3: Voice, sound and video

Built: see Done, the [spec](../sdlc/features/003-vdlc-shows-piece-3-voice-sound/spec.md) and the [build log](../sdlc/features/003-vdlc-shows-piece-3-voice-sound/build-log.md).

## Piece 4: Script book and report

Built: see Done, the [spec](../sdlc/features/004-vdlc-shows-piece-4-script-book/spec.md) and the [build log](../sdlc/features/004-vdlc-shows-piece-4-script-book/build-log.md).

## Piece 5: The staged workflow

**`.github/workflows/vdlc-github-show.yml`** (`workflow_call`). Inputs, all strings: `show` (the folder, required), `language`, `issue`, `pick` ("1"), `note`. Secrets: `OLLAMA_API_KEY`, optional `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`, `MAIL_SERVER`. Jobs:

- `find`, `1 · Find the stories`: not for a comment or a given issue. Lists what was made (own pull requests, and the bot's comments with the marker), finds, opens the issue `<name> topics <day>` labelled `<prefix>-topics` for the owner, closes older ones, emails. Outputs `issue`, `stories`.
- `write`, `2 · Write the script`: after `find` with stories, or alone for a pick (comment, or `issue` and `pick`). Says on the issue what is being made. The day's episode uses `--issue`; a pick stays with its story. Outputs `name`, `books`.
- `voice`, `film`, `book`: `3 · Record the voice`, `4 · Film the video`, `5 · Make the script book`, each with ` (<language>)`: a matrix over `books`, `fail-fast: false`. `film` and `book` need `voice`, side by side; the book is made without it too.
- `publish`, `6 · Open the pull request`: whenever there is a script. Branch `<prefix>/<episode>-<run>.<attempt>`, all but WAV and MP4 files, report on the page and the issue, email with the books first. A refused pull request gives the compare link.
- `report`, `Report what went wrong`: when a job failed or ran out of time. Each failed stage and its reason, on the page and the issue.

Work passes as artifacts `work-…` (1 day, `overwrite`); `<prefix>-<episode>-video-<en or zh>` and `-book-…` stay 30 days. Every job checks out the engine at `job.workflow_sha` into `.vdlc-engine` and uses two composite actions: `prepare` (Python, packages, on request `ffmpeg` and fonts with a time limit and three tries, the show's settings into `GITHUB_ENV`) and `say-why` (the reason, for the page and `report`). Only `publish` may write contents.

**Engine**: `report.say(text)` prints and adds to `GITHUB_STEP_SUMMARY`; `report.output(name, value)` writes `GITHUB_OUTPUT`, several lines too. `write`, `voice`, `film` and `book` say what they made; `find` gives `stories`; `write` gives `name`, `books`, `folders`; an error gives `problem`. `write --issue FILE` goes on to stories 2 and 3 when no script passes or a story's news can't be read. The model's words are shown through `episode.said`. `film.loudness(video)`. `settings --show` prints `SHOW_NAME`, `SHOW_PREFIX` and the show's own variables out of the JSON in `VARIABLES`; `<PREFIX>_LANGUAGE` is the day's language.

**`templates/show.yml`**: what a show copies. Hour, form, comment trigger, who may pick (owner, member, collaborator, `/pick` on a labelled issue), concurrency, permissions, secrets by name, the engine's full commit.

Phases: 1 what a command tells the run (`report.py`, `settings.py`, `topics.py`, `write.py`, `film.py`, `__main__.py`, `conftest.py`, `test_report.py`, `test_settings.py`, `test_topics.py`, `test_write.py`, `test_film.py`, `test_voice.py`, `test_book.py`); 2 the workflow (`.github/workflows/vdlc-github-show.yml`, `.github/actions/prepare/action.yml`, `.github/actions/say-why/action.yml`, `.github/actionlint.yaml`, `requirements.in`, `requirements.txt` with `pyyaml==6.0.5` for tests, `tests/actions.py`: a small stand-in for Actions, `tests/test_workflow.py`); 3 the rehearsal (`tests/stand_in.py`, `tests/stand_in_gh.py`, `tests/test_rehearsal.py`: whole runs with real scripts, git and jq); 4 template and README (`templates/show.yml`, `tests/test_template.py`, `tests/test_project.py`, `README.md`). The commands' printed lines change, so their tests must: never freeze a test named here.
