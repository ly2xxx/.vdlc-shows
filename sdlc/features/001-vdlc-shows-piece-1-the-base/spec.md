<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#piece-1@b55d1e5 -->
## Summary
The change adds the Python 3.12 `vdlc_shows/` package as the common base for VDLC shows: validated show settings, reports, Ollama JSON access, Markdown email, and the `check`/`mail` commands. Show teams and maintainers get an invented fixture show, offline pytest coverage, pinned dependencies/actions, a read-only CI workflow, and a README, with no real show content in the engine.

## Behaviour
1. Given a valid show folder, when `load(folder)` is called, then it returns a `Show` whose `folder` is absolute and whose `name`, `host`, `prefix`, `languages`, `seconds`, `voices`, and `model` equal the validated `show.toml` values.
2. Given `show.toml` omits a required key other than `model`, when `load` is called, then it raises `SettingsError` and `SettingsError.problems` identifies the missing key.
3. Given `show.toml` has an unknown top-level key, when `load` is called, then it raises `SettingsError` and `SettingsError.problems` identifies that key.
4. Given `show.toml` has multiple invalid settings, when `load` is called, then `SettingsError.problems` lists every issue, not only the first.
5. Given `show.toml` is missing, when `load` is called, then it raises `SettingsError` with a problem about the missing file.
6. Given `show.toml` exists but cannot be read, when `load` is called, then it raises `SettingsError` with a problem about the unreadable file.
7. Given `name`, `host`, `model`, or any voice value is empty or whitespace-only, when `load` is called, then `SettingsError.problems` identifies that field.
8. Given `prefix` does not match `[a-z][a-z0-9]*(-[a-z0-9]+)*`, when `load` is called, then `SettingsError.problems` identifies `prefix`.
9. Given `languages` contains a value other than `en` or `zh`, repeats a language, or is empty, when `load` is called, then `SettingsError.problems` identifies `languages`.
10. Given `languages` is `("en",)`, `("zh",)`, `("en","zh")`, or `("zh","en")`, when `load` is called, then it accepts the languages and treats the first as the main language.
11. Given `seconds` is not exactly two positive whole numbers that rise, when `load` is called, then `SettingsError.problems` identifies `seconds`.
12. Given `show.toml` omits `model`, when `load` is called, then `Show.model` is `deepseek-v4.1-flash:cloud`.
13. Given a language has no corresponding entry in `voices`, when `load` is called, then `SettingsError.problems` identifies the missing voice.
14. Given `<PREFIX>_<SETTING>` is set with surrounding whitespace, when `Show.env(setting)` is called, then it returns the stripped value.
15. Given `<PREFIX>_<SETTING>` is unset, empty, or whitespace-only, when `Show.env(setting, default)` is called, then it returns `default`.
16. Given `<PREFIX>_MODEL` is set to a non-empty value, when `Show.text_model` is read, then it returns the stripped environment value.
17. Given `<PREFIX>_MODEL` is unset, empty, or whitespace-only, when `Show.text_model` is read, then it returns `Show.model`.
18. Given the requested language is the show's first language, when `Show.voice(language)` is called, then it reads `VOICE` and falls back to `voices[language]`.
19. Given the requested language is not the show's first language, when `Show.voice(language)` is called, then it reads `VOICE_<LANGUAGE>` and falls back to `voices[language]`.
20. Given a module file exists and imports `from . import look`, when `Show.module(name)` is called, then the module imports successfully without changing `sys.path`.
21. Given two show folders each contain a module with the same name, when their modules are loaded with `Show.module`, then the two module objects are not shared.
22. Given a requested module file is missing, when `Show.module(name)` is called, then it raises `SettingsError`.
23. Given a requested module file raises an error during import, when `Show.module(name)` is called, then that error is propagated.
24. Given `Report.add` receives a status other than `ok`, `warn`, `skip`, or `fail`, when it is called, then it raises `ValueError`.
25. Given a `Report` has at least one `fail` row, when `Report.failed` is read, then it is true.
26. Given a `Report` has no `fail` row, when `Report.failed` is read, then it is false.
27. Given a `Report` item or note contains `|` or a line break, when `Report.markdown()` is called, then the generated table cell contains no raw `|` or line break that breaks the table.
28. Given `GITHUB_STEP_SUMMARY` is set, when `Report.emit()` is called, then the report is printed and the same Markdown is appended to that file.
29. Given `GITHUB_STEP_SUMMARY` is not set, when `Report.emit()` is called, then the report is printed and no summary file is written.
30. Given a valid show folder, when `python -m vdlc_shows check --show <folder>` runs, then the report has one row each for `show.toml`, `sources.py`, `prompts.py`, `checks.py`, `stage.py`, the Ollama key, and the mail settings.
31. Given `show.toml` is invalid, when `check` runs, then the report contains the `show.toml` problems as rows and does not try the module rows.
32. Given any of `sources.py`, `prompts.py`, `checks.py`, or `stage.py` is missing, when `check` runs, then that module's row fails.
33. Given `sources.py` lacks `items` or `facts`, when `check` runs, then the `sources.py` row fails.
34. Given `stage.py` lacks `Show`, `host_sheet`, or `Show` lacks `duration`, `frame`, or `stills`, when `check` runs, then the `stage.py` row fails.
35. Given a show module raises an error during import, when `check` runs, then the report contains a fail row for that module and no traceback.
36. Given `OLLAMA_API_KEY` is missing, when `check` runs, then the Ollama key row is `warn`.
37. Given `MAIL_USERNAME`, `MAIL_PASSWORD`, and `MAIL_TO` are not all set, when `check` runs, then the mail settings row is `skip`.
38. Given `check` produces any `fail` row, when it finishes, then the exit code is 1.
39. Given `check` produces no `fail` row, when it finishes, then the exit code is 0.
40. Given a valid key and Ollama returns a JSON object as `message.content`, when `chat_json(prompt, model)` is called, then it returns a `dict` after exactly one request.
41. Given a valid key and Ollama returns a JSON array as `message.content`, when `chat_json(prompt, model)` is called, then it returns a `list` after exactly one request.
42. Given the first Ollama answer is not JSON and the second answer is valid JSON, when `chat_json` is called, then it retries exactly once and returns the parsed value.
43. Given both Ollama answers are not JSON, when `chat_json` is called, then it raises `LlmError` after two requests.
44. Given `OLLAMA_API_KEY` is missing, when `chat_json` is called, then it raises `LlmError` without making a request.
45. Given `OLLAMA_HOST` is set, when `chat_json` is called, then it sends `POST {OLLAMA_HOST}/api/chat` instead of `https://ollama.com/api/chat`.
46. Given a valid key, when `chat_json` is called, then the request body is `{"model": model, "messages": [{"role": "user", "content": prompt}], "stream": false, "format": "json"}` and the `Authorization` header is `Bearer <key>`.
47. Given a network error occurs during `chat_json`, when it is called, then the network error is passed through and no retry is attempted.
48. Given `MAIL_USERNAME`, `MAIL_PASSWORD`, and `MAIL_TO` are not all set, when `mail --show <folder> --subject <text> --body-file <file>` runs, then it prints `mail: skipped (MAIL_USERNAME, MAIL_PASSWORD and MAIL_TO are not all set)` and exits 0.
49. Given all three required mail settings are set and SMTP succeeds, when `mail` runs with a Markdown body file, then the sent message has both text and HTML bodies, the HTML body contains no HTML comments, and the inside of any `<details>` block is formatted.
50. Given the subject contains line breaks, when `mail` builds the message, then the sent subject contains no line breaks.
51. Given all three required mail settings are set and neither `MAIL_SERVER` nor `MAIL_PORT` is set, when `mail` sends, then it connects with SMTP over SSL to `smtp.gmail.com` port `465` with a 60-second timeout.
52. Given `MAIL_SERVER` is set, when `mail` sends, then it connects to that server.
53. Given `MAIL_PORT` is set, when `mail` sends, then it connects to that port.
54. Given attachment files are supplied, when `mail` sends, then files are attached in the order supplied while the combined attachment size stays under 17 MiB.
55. Given an attachment would make the combined attachment size 17 MiB or more, when `mail` sends, then that file is left out and named in the body.
56. Given an attachment file is missing, when `mail` sends, then it is left out and named in the body without making the command fail.
57. Given a mail setting or SMTP server fails, when `mail` runs, then it prints exactly one warning line `::warning title=<name> mail::<text>` with `%` written as `%25` and exits 0.
58. Given the body file is missing, when `mail` runs, then it prints `error: ...` to stderr and exits 2.
59. Given `OLLAMA_API_KEY`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`, `MAIL_SERVER`, or `MAIL_PORT` is set, when any command runs, then its value is not printed to stdout or stderr.
60. Given a command raises `OSError` or `ValueError` outside `check` handling, when `main(argv)` runs, then it prints `error: ...` to stderr and returns exit code 2.
61. Given `tests/fixtures/show`, when loaded, then it has name `Test Night`, host `Pip`, prefix `test-night`, languages `en` and `zh`, seconds `120` and `185`, one non-empty voice for each language, the four modules, and `look.py` imported by `stage.py` via `from . import look`.
62. Given the pytest suite, when it runs, then it uses only `tests/fixtures/show` and makes no network, key, mail-server, or model-download calls.
63. Given `tests/conftest.py`, when any test runs, then `OLLAMA_API_KEY`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`, `MAIL_SERVER`, `MAIL_PORT`, and `GITHUB_STEP_SUMMARY` are removed from the test environment.
64. Given the existing test suite, when run offline, then it still passes.
65. Given `.github/workflows/tests.yml`, when inspected, then it triggers on pull requests and pushes to `main`, uses read-only permissions, and runs Ruff, actionlint 1.7.7, and `python -m pytest -q`.
66. Given `.github/workflows/tests.yml`, when inspected, then no outside text is placed inside a `run:` block; any such text is passed through `env:`.
67. Given the CI workflow runs actionlint, when it executes, then it uses `actionlint_1.7.7_linux_amd64.tar.gz` from release `v1.7.7`, SHA-256 `023070a287cd8cccd71515fedc843f1985bf96c436b7effaecce67290e7e0757`, and `./actionlint -shellcheck= -pyflakes=`.
68. Given the workflow actions, when inspected, then `actions/checkout` is pinned to `11d5960a326750d5838078e36cf38b85af677262 # v4.4.0` and `actions/setup-python` is pinned to `a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0`.
69. Given `requirements.in` and `requirements.txt`, when inspected, then `requirements.in` names the engine's runtime packages and `requirements.txt` pins them, including `markdown==3.11.4`.
70. Given `ruff.toml`, when Ruff runs, then it selects `E4`, `E7`, `E9`, and `F`.
71. Given `.gitignore`, when inspected, then it covers caches, `.venv/`, `*.wav`, and `*.mp4`.
72. Given `README.md`, when read, then it describes what the engine is, a show's files, the commands, and the settings.
73. Given `vdlc_shows/`, the workflows, and any templates, when searched for the fixture show identifiers `Test Night`, `Pip`, and `test-night`, then none appear outside `tests/fixtures/show`.

## Interfaces
**`vdlc_shows/settings.py`**
- `load(folder) -> Show`
- `@dataclass(frozen=True) class Show` with fields:
  - `folder: Path`
  - `name: str`
  - `host: str`
  - `prefix: str`
  - `languages: tuple[str, ...]`
  - `seconds: tuple[int, int]`
  - `voices: dict[str, str]`
  - `model: str`
- `Show.env(setting: str, default: str = "") -> str`
- `Show.text_model: str` (property)
- `Show.voice(language: str) -> str`
- `Show.module(name: str)` — return type not specified by approved design.
- `class SettingsError(ValueError)` with `problems: list[str]`

**`vdlc_shows/report.py`**
- `Report(title: str)`
- `Report.add(status: str, item: str, note: str = "") -> None`; status must be `ok`, `warn`, `skip`, or `fail`, otherwise `ValueError`.
- `Report.failed: bool`
- `Report.markdown() -> str`
- `Report.emit() -> None`

**`vdlc_shows/llm.py`**
- `class LlmError(RuntimeError)`
- `available()` — return type not specified by approved design.
- `chat_json(prompt: str, model: str, timeout: int = 300) -> dict | list`

**`vdlc_shows/mail.py`**
- `send(show: Show, subject: str, body_file: Path, files: list[Path]) -> bool`

**`vdlc_shows/__main__.py`**
- `main(argv=None) -> int`
- CLI forms:
  - `python -m vdlc_shows check --show <folder>`
  - `python -m vdlc_shows mail --show <folder> --subject <text> --body-file <file> [--attach <file>]...`

**Project files**
- `tests/fixtures/show/show.toml`
- `tests/fixtures/show/sources.py`
- `tests/fixtures/show/prompts.py`
- `tests/fixtures/show/checks.py`
- `tests/fixtures/show/stage.py`
- `tests/fixtures/show/look.py`
- `tests/conftest.py`
- `.github/workflows/tests.yml`
- `requirements.in`
- `requirements.txt`
- `ruff.toml`
- `.gitignore`
- `README.md`

## Out of scope
- Real show content, including any name, host, sport, feed, or joke; anything only one show needs belongs in its folder.
- Later VDLC pieces, including the prompt and check names settled in piece 2.
- 3D hosts and new voices.
- Posting to video sites.
- The films engine `ly2xxx/.vdlc-films`.
- Changes to the shows themselves.
- Derived label, marker, branch, and episode PDF filename helpers beyond the prefix validation and environment-variable behavior specified for `Show.env` and `Show.text_model`.

## Open questions
- The approved design does not state the return type of `Show.module(name)` or `llm.available()`; the interfaces leave them unspecified.
- The approved design does not define the meaning of the `bool` returned by `mail.send` for sent, skipped, and failed mail; only CLI output and exit codes are specified.
- The fixture show's voice identifiers are not specified; the fixture must supply one invented, non-empty voice for `en` and one for `zh`.
- The approved design does not say whether extra keys inside the `voices` table are rejected; no acceptance criterion is added for that case.
- The approved design does not specify how a subject containing line breaks is normalized; it only requires that the sent subject is one line.
- The rules mention prefix-derived label, marker, branch, and episode PDF filename forms, but piece 1 gives no function names or interfaces for them; this spec covers only the prefix validation and environment-variable form required by `Show.env` and `Show.text_model`.
