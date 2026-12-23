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
- Pinned versions the shows use: `markdown==3.11.4`. Piece 3 adds `pillow`, `numpy`, `scipy`, `soundfile`, `kokoro-onnx` and `misaki[zh]` to `requirements.in`, and to `requirements.txt` these with what they need: `addict==2.4.0`, `attrs==26.1.0`, `cffi==2.1.1`, `cloudpickle==3.1.3`, `cn2an==0.5.24`, `dlinfo==2.0.0`, `espeakng-loader==0.2.4`, `flatbuffers==26.12.11`, `jieba==0.42.1`, `joblib==1.6.0`, `kokoro-onnx==0.6.1`, `misaki==0.9.4`, `numpy==2.5.5`, `onnxruntime==1.32.0`, `ordered-set==4.1.0`, `packaging==26.4`, `phonemizer==3.6.0`, `pillow==13.0.0`, `proces==0.1.7`, `protobuf==7.37.1`, `pycparser==3.12`, `pypinyin==0.56.0`, `pypinyin-dict==0.9.0`, `regex==2026.12.19`, `scipy==1.18.1`, `soundfile==0.14.0`, `typing-extensions==4.16.0`.
- Kokoro (`kokoro-onnx`): `Kokoro(model_path, voices_path)` has `get_voices()`, `tokenizer` (with `vocab` and `phonemize(text, "en-us")`) and `create(text, voice=, speed=, lang=) -> (samples, 24000)`, with `is_phonemes=True` for text that is sounds already. Its files come from `https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/`: `kokoro-v1.0.onnx` (SHA-256 `7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5`) and `voices-v1.0.bin` (`bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d`). A voice whose name starts with `b` is British (`en-gb`), another English one American (`en-us`).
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

## Piece 1: The base

Built. What there is stands under Done; every rule is in its [spec](../sdlc/features/001-vdlc-shows-piece-1-the-base/spec.md) and its tests, and what was built differently in its [build log](../sdlc/features/001-vdlc-shows-piece-1-the-base/build-log.md).

## Piece 2: Topics and scripts

Built. What there is stands under Done; every rule is in its [spec](../sdlc/features/002-vdlc-shows-piece-2-topics-and/spec.md) and its tests, and what was built differently in its [build log](../sdlc/features/002-vdlc-shows-piece-2-topics-and/build-log.md).

## Piece 3: Voice, sound and video

Two commands: `voice --show S --episode E` records the script in the episode folder E, and `film --show S --episode E` makes its video. The code is the two shows' own, put together.

- **`show.toml`** may have a table `[aloud]`, words the voice gets wrong, with any of: `letters` (list: read one by one, A as `eigh`, also before a plural s), `said` (table: read as something else), `capitals` (list: when it is there, even empty, every other word in capitals is a shout and read in small letters), `readings` (table: Chinese word to pinyin with tones, one syllable for each character). `settings.Show.aloud` is that table as a dict, `{}` without it. Anything else in it is a settings problem that names `aloud`.
- **`timing.py`** gets `LEAD = 1.4`, `WALK_OFF = 1.6`, `END_CARD = 3.0` (seconds), `FPS = 24`; `tokens(text) -> list` (what a caption lights up: words, or in Chinese each character with its punctuation and each run of Latin letters or digits); `apply_timing(folder, script) -> bool` (puts `speech`, `voice_file` and `parts` of the folder's `timing.json` into the script's lines; `False` without that file, `ValueError` when the number of lines differs).
- **`aloud.py`**, what is read for a written line. The captions keep the script's words. `sentences(text)`, `pause(sentence)`, `speed(line)`; `speakable(text, words)` for English, where `words` is `Show.aloud`: `$80` is `80 dollars`, `2–1` and `2-1` are `2 to 1` but `4-4-2` stays, another dash is a breath; `figures(text)`, `pinyin(text, readings)` and `mandarin(tokenizer, words) -> function from text to sounds` for Chinese.
- **`sfx.py`**: `RATE = 24000`, `cue(beat, seconds) -> array or None`, `applause`, `cheer`, `room_tone(samples)` and the others. Every word of `timing.BEATS` has a sound, the same each time. Only NumPy and SciPy, no samples.
- **`voice.py`**: `record(show, folder, speak=None) -> path of timing.json`. `speak(sentence, pace) -> (samples, rate)` gets the written sentence; without one it is Kokoro with `show.voice(language)`. Writes `voice/<segment>-<line>.wav` (`01-01.wav`) and then `timing.json`: `{"voice", "lines": [{"speech", "voice_file": "voice/01-01.wav", "parts": [{"words", "start", "end"}]}]}`, seconds with 3 decimals, `words` counted with `timing.tokens`. An earlier recording is deleted first. A line may have `"say"`, read instead of `"text"`, with the same number of sentences. `models()` gives the folder of the model's files, `VDLC_SHOWS_MODELS` or `~/.cache/vdlc-shows/kokoro`; a file with a wrong SHA-256 is fetched again, and a wrong download is deleted and is an `OSError`.
- **`film.py`**: `mix(folder, script) -> (sound, mouth)`, `mouth` one bool a frame; `render(stage, sound, frames, out)`; `make(show, folder) -> path` of `<prefix>-<episode>.mp4`. It builds `stage.Show(script)` with the timed script, refuses one whose `duration` is not that of the sound, sets its `mouth`, and writes H.264 (crf 22) and AAC through `ffmpeg`, the size taken from the first frame. A failure leaves an earlier video as it was and no half one. Loudness about -15 LUFS, never over 0.7.
- A `ValueError` or `OSError` ends either command with 2 and one line, as `main` does already.

**Files**, in four phases. A phase changes only these; `vdlc_shows/check.py`, `report.py`, `mail.py`, `topics.py`, `scripts.py` and `write.py` don't change.

1. Words read aloud: `vdlc_shows/aloud.py`, `vdlc_shows/settings.py`, `vdlc_shows/timing.py`, `requirements.in`, `requirements.txt`, `tests/fixtures/show/show.toml` (gets an `[aloud]`), `tests/test_aloud.py`, `tests/test_settings.py`, `tests/test_timing.py`.
2. The room's sounds: `vdlc_shows/sfx.py`, `tests/test_sfx.py`.
3. The recording: `vdlc_shows/voice.py`, `vdlc_shows/__main__.py`, `tests/conftest.py` (removes `VDLC_SHOWS_MODELS`), `tests/test_voice.py`.
4. The film: `vdlc_shows/film.py`, `vdlc_shows/__main__.py`, `tests/fixtures/show/stage.py` (a real small `Show`: Pillow frames of 64x36 that show the mouth), `tests/test_film.py`, `README.md`, `tests/test_project.py`.

**Tests**: a made-up speaker in place of the model, and a small script in place of `ffmpeg`, which the pipeline's machine may not have. One test films with the real one and is skipped without it; `tests.yml` installs it.

## Piece 4: Script book and report

`book` and `report`: the PDF and `script.md` in both languages, `cover.jpg` from the first still, and the **What was made** table for the summary, the pull request, the issue and the email. Exact names are added before the piece starts.

## Piece 5: The staged workflow

`.github/workflows/vdlc-github-show.yml` (`workflow_call`), one job for each stage: `1 · Find the stories`, `2 · Write the script`, `3 · Record the voice`, `4 · Film the video`, `5 · Make the script book` (3 to 5 once for each language, side by side), `6 · Open the pull request`, and `Report what went wrong` after a failure. The hours, the comment trigger, the label and the permission to pick stay in the show's own workflow, from `templates/show.yml`. The jobs hand files on as artifacts kept for 1 day; videos and books are kept for 30. Exact names are added before the piece starts.
