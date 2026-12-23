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
- Piece 4 adds `reportlab` to `requirements.in`, and to `requirements.txt` `reportlab==5.1.3` and `charset-normalizer==3.5.3`. Everything else it uses is pinned there already.
- ReportLab: `canvas.Canvas(file, pagesize=A4)`, y from the bottom; `pdfmetrics.registerFont(TTFont(name, path))`, `pdfmetrics.stringWidth(text, font, size)`; `TTFont(name, path).face.charToGlyph` has the letters a font can draw. Its package has `fonts/Vera.ttf` and `VeraBd.ttf`, no Chinese: tests use these.
- Fonts, all under `/usr/share/fonts/truetype/`: `dejavu/DejaVuSans.ttf` and `dejavu/DejaVuSans-Bold.ttf` (package `fonts-dejavu-core`), `wqy/wqy-zenhei.ttc` (`fonts-wqy-zenhei`, one weight). `tests.yml` installs them; the pipeline's own check may not have them.
- Checks use `ruff==0.17.8` and actionlint 1.7.7: `actionlint_1.7.7_linux_amd64.tar.gz` from its GitHub release `v1.7.7`, SHA-256 `023070a287cd8cccd71515fedc843f1985bf96c436b7effaecce67290e7e0757`, run as `./actionlint -shellcheck= -pyflakes=`.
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

## Piece 1: The base

Built: see Done, the [spec](../sdlc/features/001-vdlc-shows-piece-1-the-base/spec.md) and the [build log](../sdlc/features/001-vdlc-shows-piece-1-the-base/build-log.md).

## Piece 2: Topics and scripts

Built: see Done, the [spec](../sdlc/features/002-vdlc-shows-piece-2-topics-and/spec.md) and the [build log](../sdlc/features/002-vdlc-shows-piece-2-topics-and/build-log.md).

## Piece 3: Voice, sound and video

Built: see Done, the [spec](../sdlc/features/003-vdlc-shows-piece-3-voice-sound/spec.md) and the [build log](../sdlc/features/003-vdlc-shows-piece-3-voice-sound/build-log.md).

## Piece 4: Script book and report

Two commands. Safe Mode's book is the layout to keep; both shows get it.

**`words.py`**: `WORDS`, what a book says around the script in `en` and `zh`; `PLACES`; `fill(text, values)` replaces only known `{place}`s, never `str.format`; `places(text)` lists unknown ones; `reaction(says, language)`: a sound in Chinese. `show.toml` may have `[book.<en or zh>]` with `intro` (texts), `notes` (label = text) and `words` (other words than `WORDS`, may be empty): `Show.book`, `{}` without it. Anything else is a problem naming its key; a language the show leaves out is not.

**`book --show --episode`**, `book.make(show, folder) -> (pdf, pages)`: `script.md`, `<prefix>-<episode>.pdf`, `cover.jpg` (first still, quality 88), all made before one is written. A4: title page, host page (`host_sheet()`, `notes`), adaptation notes when the script has them, a page for each segment with its still, the fact sheet with each section's lines and its source's `url`. Page numbers; "(continued)" headings; a spoken line, a row and a source's name stay together; nothing runs off a page. Times from `apply_timing`, else estimated. `checks.describe(card, language)`, optional, gives a card in words; without it, its texts. The PDF simplifies letters its font lacks; `script.md` keeps them. A bad episode is a `ValueError`, a missing font an `OSError` naming its package.

**`report --show --made --out-dir [--links JSON] [--skipped TEXT]...`**, `episode.report(show, made, out_dir, links=None, skipped=()) -> title`: `title.txt`, `pr.md`, `report.md` (issue and email; the whole set folded, marker last), `summary.md`. The last three have the cover, the loglines and one table, a column a language: **Video** (address from links by file name, else `RUN_URL`; length; size), **Script book** (PDF, text), **Script** (tries, length), **Read before posting** (names). A failed language has a column and its problems; what is not made says "not made, see the run". Links come from `REPO`, `REF`, `ISSUE`, `RUN_URL`, `PR`. Script text is escaped: no comment, tag, link or mention.

Phases: 1 words and settings (`words.py`, `settings.py`, `test_words.py`, `test_settings.py`, the fixture's `show.toml`, `look.py`, `stage.py`); 2 the book (`book.py`, `test_book.py`, `conftest.py`, `requirements.*`); 3 the report (`episode.py`, `test_episode.py`); 4 commands and README (`__main__.py`, `test_book.py`, `test_episode.py`, `test_project.py`). In the fixture `host_sheet()` becomes a picture and `stills()` one a segment, so `test_settings.py` must change: never freeze these.

## Piece 5: The staged workflow

`.github/workflows/vdlc-github-show.yml` (`workflow_call`), one job for each stage: `1 · Find the stories`, `2 · Write the script`, `3 · Record the voice`, `4 · Film the video`, `5 · Make the script book` (3 to 5 once for each language, side by side), `6 · Open the pull request`, and `Report what went wrong` after a failure. The hours, the comment trigger, the label and the permission to pick stay in the show's own workflow, from `templates/show.yml`. The jobs hand files on as artifacts kept for 1 day; videos and books are kept for 30. Installing system packages (`ffmpeg`, the fonts) gets a time limit of a few minutes and a second try: in piece 3 a download server hung and held up a check. Exact names are added before the piece starts.
