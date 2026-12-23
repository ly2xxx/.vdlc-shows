<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#piece-1@ea2743b -->
## Approach
Build the package in four review gates: first the validated settings model and invented fixture show, then the report/check command and top-level error handling, then Ollama JSON access plus the pinned project/CI files, and finally mail sending with its CLI wiring. Each gate adds only the tests it needs, uses the existing pytest convention, and leaves the repository runnable.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| A valid show folder loads into a `Show` with an absolute `folder`; `show.toml` accepts only the required keys, non-empty text for name/host/model/voices, a prefix matching `[a-z][a-z0-9]*(-[a-z0-9]+)*`, `en` and/or `zh` without repeats in main-first order, and two rising positive whole seconds. Anything else, including an unknown key or missing/unreadable file, raises `SettingsError` whose `problems` lists every issue. | 1–23 | 1 |
| `python -m vdlc_shows check --show <folder>` reports one row each for `show.toml`, the four show modules, the key and the mail settings; a bad `show.toml` replaces module rows with its problems, errors inside show files become rows, and the exit code is 1 only with a `fail`. `Report` accepts only `ok`, `warn`, `skip` and `fail`, escapes table content, tracks failures, prints the report and appends it to `GITHUB_STEP_SUMMARY` when set; `main` turns `OSError` and `ValueError` into `error: ...` and exit 2. | 24–39, 59–60 | 2 |
| `chat_json` returns a `dict` or `list` after asking once and retrying once only when the answer is not JSON, raises `LlmError` without a key or after a second non-JSON answer, honours `OLLAMA_HOST` instead of the default host, and passes network errors through. | 40–47, 59 | 3 |
| `mail --show <folder> --subject <text> --body-file <file> [--attach <file>]...` sends the body as text and HTML without HTML comments, attaches files in order while the combined size stays under 17 MiB, names omitted larger or missing files in the body, skips with the exact message when `MAIL_USERNAME`, `MAIL_PASSWORD` and `MAIL_TO` are not all set, and exits 0 with one `<name> mail` warning for a failing setting or server; only a missing body file is an error. | 48–59 | 4 |
| The invented fixture show (`Test Night`, host `Pip`, prefix `test-night`, `en` and `zh`, 120–185 seconds, the four modules and `look.py` imported by `stage.py`) supports offline pytest tests that use no network, key, mail server or model download and never a real show; Ruff, actionlint 1.7.7 and pytest run read-only on pull requests and pushes to `main`, with `requirements.in`/`requirements.txt`, pinned actions, `ruff.toml`, `.gitignore` and a README. | 61–63, 65–73 | 1, 3, 4 |
| The existing tests still pass. | 64 | All |

## Phase 1: Settings and fixture show
<!-- phase: 1 -->
<!-- targets: vdlc_shows/__init__.py, vdlc_shows/settings.py, tests/conftest.py, tests/test_settings.py, tests/fixtures/show/show.toml, tests/fixtures/show/sources.py, tests/fixtures/show/prompts.py, tests/fixtures/show/checks.py, tests/fixtures/show/stage.py, tests/fixtures/show/look.py -->
<!-- frozen: .github/workflows/sdlc-phase.yml, .github/workflows/sdlc.yml, docs/vdlc-shows.md, sdlc/epics/001-vdlc-shows.md, sdlc/features/001-vdlc-shows-piece-1-the-base/intent.md, sdlc/features/001-vdlc-shows-piece-1-the-base/spec.md -->

**Goal:** A reviewer can load `tests/fixtures/show`, see every invalid `show.toml` produce complete `SettingsError.problems`, and see show modules import with `from . import look` without changing `sys.path` or sharing modules.

**Changes:**
- `vdlc_shows/__init__.py`: add a package docstring only; no re-exports.
- `vdlc_shows/settings.py`: add `SettingsError(ValueError)` with `problems: list[str]` and message `"; ".join(problems)`.
- `vdlc_shows/settings.py`: add `@dataclass(frozen=True)` `Show` with `folder: Path`, `name: str`, `host: str`, `prefix: str`, `languages: tuple[str, ...]`, `seconds: tuple[int, int]`, `voices: dict[str, str]`, `model: str`.
- `vdlc_shows/settings.py`: add `load(folder: str | Path) -> Show`. Resolve `Path(folder).expanduser().resolve()`. Read `show.toml` with `Path.read_bytes()`, catch `OSError` and `UnicodeDecodeError`/`tomllib.TOMLDecodeError` into `SettingsError` with one problem mentioning `show.toml`. Use `tomllib.loads(raw.decode("utf-8"))`.
- `vdlc_shows/settings.py`: validate all of: allowed top-level keys exactly `{"name","host","prefix","languages","seconds","voices","model"}`; required keys `{"name","host","prefix","languages","seconds","voices"}`; `name`, `host`, `model` and every voice are non-empty `str` after `.strip()`; `prefix` matches `^[a-z][a-z0-9]*(-[a-z0-9]+)*$`; `languages` is a non-empty list of unique values from `{"en","zh"}` and is stored as a tuple preserving order; `seconds` is a two-item list of positive non-bool ints with first `<` second and stored as `(int, int)`; `voices` is a dict and has one non-empty string voice for every language. Append one problem per issue, sort unknown/missing key names, and raise `SettingsError(problems)` if any problem exists. `model` defaults to `deepseek-v4.1-flash:cloud`.
- `vdlc_shows/settings.py`: add `Show.env(self, setting: str, default: str = "") -> str`. Build the variable name as `self.prefix.upper().replace("-", "_") + "_" + setting.upper()`, read `os.environ`, `.strip()`, and return `default` when unset or empty after stripping.
- `vdlc_shows/settings.py`: add `Show.text_model: str` property returning `self.env("MODEL", self.model)`.
- `vdlc_shows/settings.py`: add `Show.voice(self, language: str) -> str`. For `language == self.languages[0]`, return `self.env("VOICE", self.voices[language])`; otherwise return `self.env(f"VOICE_{language.upper()}", self.voices[language])`.
- `vdlc_shows/settings.py`: add `Show.module(self, name: str) -> types.ModuleType`. Resolve `path = self.folder / f"{name}.py"`; if missing raise `SettingsError([f"{name}.py is missing"])`. Create a fresh synthetic package with `package_name = f"_vdlc_show_{uuid.uuid4().hex}"`, `types.ModuleType(package_name)`, `__path__ = [str(self.folder)]`, `__package__ = package_name`, register it in `sys.modules`, then use `importlib.util.spec_from_file_location(f"{package_name}.{name}", path)` and `module_from_spec`; set `module.__package__ = package_name`, register the module in `sys.modules`, execute it, and return it. Do not mutate `sys.path`. Let exceptions during execution propagate.
- `tests/conftest.py`: add an autouse `monkeypatch` fixture that deletes `OLLAMA_API_KEY`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`, `MAIL_SERVER`, `MAIL_PORT`, and `GITHUB_STEP_SUMMARY` with `raising=False` for every test.
- `tests/fixtures/show/show.toml`: exact values:
  ```toml
  name = "Test Night"
  host = "Pip"
  prefix = "test-night"
  languages = ["en", "zh"]
  seconds = [120, 185]
  model = "deepseek-v4.1-flash:cloud"

  [voices]
  en = "pip-en"
  zh = "pip-zh"
  ```
- `tests/fixtures/show/sources.py`: define `def items(done): return []` and `def facts(topic): return []`.
- `tests/fixtures/show/prompts.py`: add a module docstring only.
- `tests/fixtures/show/checks.py`: add a module docstring only.
- `tests/fixtures/show/look.py`: define `MARKER = "test-night-look"`.
- `tests/fixtures/show/stage.py`: `from . import look`; define `class Show` with `__init__(self, script)`, `@property duration` returning `0`, `def frame(self, t): return None`, `def stills(self): return []`; define `def host_sheet(): return look.MARKER`.

**Definition of done:**
- [ ] `tests/test_settings.py`, `test_load_valid_fixture_show`: load `tests/fixtures/show`; assert `show.folder.is_absolute()`, and assert exact `name`, `host`, `prefix`, `languages == ("en","zh")`, `seconds == (120,185)`, `voices`, and `model`.
- [ ] `tests/test_settings.py`, `test_missing_required_key`, `test_unknown_key`, `test_multiple_problems`: write temporary `show.toml` files; omit a required key, add `extra = 1`, and combine empty `name`, bad `prefix`, bad `languages`, bad `seconds`, and missing `zh` voice; assert `SettingsError.problems` contains every expected identifying substring.
- [ ] `tests/test_settings.py`, `test_missing_show_toml` and `test_unreadable_show_toml`: missing folder file raises `SettingsError`; monkeypatch `Path.read_bytes` on `show.toml` to raise `PermissionError` and assert one problem mentions `show.toml`.
- [ ] `tests/test_settings.py`, `test_empty_text_fields`, `test_prefix_validation`, `test_languages_validation_and_acceptance`, `test_seconds_validation`, `test_default_model`, `test_missing_voice`: cover empty/whitespace `name`, `host`, `model`, voices; valid and invalid prefixes; accepted `("en",)`, `("zh",)`, `("en","zh")`, `("zh","en")`; rejected empty/repeated/unknown languages; rejected zero, negative, non-whole, non-rising and wrong-length seconds; omitted model default; missing voice problem.
- [ ] `tests/test_settings.py`, `test_env_and_text_model`: use `monkeypatch.setenv("TEST_NIGHT_MODEL", " cloud-model ")`, assert `show.text_model == "cloud-model"`; set empty/whitespace and assert fallback to `show.model`; assert `show.env("OTHER", "fallback") == "fallback"`.
- [ ] `tests/test_settings.py`, `test_voice`: set `TEST_NIGHT_VOICE` and assert it overrides the first language; set `TEST_NIGHT_VOICE_ZH` and assert it overrides `zh`; delete both and assert `voices` fallback.
- [ ] `tests/test_settings.py`, `test_module_imports_with_relative_import`: record `sys.path.copy()`, call `show.module("stage")`, assert returned module has `Show` and `host_sheet`, assert `sys.path` is unchanged, and assert `look.MARKER` is reachable through the imported relative module.
- [ ] `tests/test_settings.py`, `test_module_not_shared_between_folders`: `shutil.copytree(tests/fixtures/show, tmp_path/"a")` and `tmp_path/"b"`, load both, call `module("sources")` on both, assert the two module objects are not identical.
- [ ] `tests/test_settings.py`, `test_missing_module` and `test_module_import_error_propagates`: `show.module("missing")` raises `SettingsError`; write `sources.py` containing `raise RuntimeError("boom")` and assert `show.module("sources")` raises `RuntimeError` with `"boom"`.
- [ ] No test starts a server, uses the network, reads a real key, or downloads a model.

**Verify:**
```bash
python -m pytest tests/test_settings.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Report, check command, and main error handling
<!-- phase: 2 -->
<!-- targets: vdlc_shows/report.py, vdlc_shows/check.py, vdlc_shows/__main__.py, tests/test_report.py, tests/test_check.py -->
<!-- frozen: vdlc_shows/settings.py, tests/conftest.py, tests/test_settings.py, tests/fixtures/show/**, .github/workflows/sdlc-phase.yml, .github/workflows/sdlc.yml, docs/vdlc-shows.md, sdlc/features/001-vdlc-shows-piece-1-the-base/intent.md, sdlc/features/001-vdlc-shows-piece-1-the-base/spec.md -->

**Goal:** A reviewer can run `python -m vdlc_shows check --show tests/fixtures/show`, see the seven required rows, and see bad settings and bad modules become report rows instead of tracebacks with the required exit codes.

**Changes:**
- `vdlc_shows/report.py`: add `class Report` with `__init__(self, title: str)`, `self.title`, and `self.rows: list[tuple[str,str,str]]`.
- `vdlc_shows/report.py`: `add(self, status: str, item: str, note: str = "") -> None`; raise `ValueError(f"invalid status: {status}")` unless `status in {"ok","warn","skip","fail"}`; append the tuple.
- `vdlc_shows/report.py`: `failed` property returns `any(status == "fail" for status, _, _ in self.rows)`.
- `vdlc_shows/report.py`: `markdown(self) -> str` returns `## {title}\n\n| Status | Item | Note |\n| :-- | :-- | :-- |\n` plus one row per entry. Escape cell content with `str(...).replace("|", "\\|").replace("\r\n", " ").replace("\n", " ").replace("\r", " ")`, and end with one trailing newline.
- `vdlc_shows/report.py`: `emit(self) -> None` prints `markdown()` with `print(text, end="")`; if `os.environ.get("GITHUB_STEP_SUMMARY", "").strip()` is non-empty, append the same text to that path using `open(path, "a", encoding="utf-8")`.
- `vdlc_shows/check.py`: add `def run(folder: str | Path) -> Report`. Use `Report("check")`.
- `vdlc_shows/check.py`: call `load(folder)`. On `SettingsError`, add one `"fail"` row per problem with item `"show.toml"` and return without module rows. On success add `"ok"`, `"show.toml"`, `""`.
- `vdlc_shows/check.py`: for `("sources.py","sources")`, `("prompts.py","prompts")`, `("checks.py","checks")`, `("stage.py","stage")`, call `show.module(name)`. Catch `Exception` and add `"fail"`, `item`, `f"{type(exc).__name__}: {exc}"`; continue. For `sources.py`, fail with note `"missing items, facts"` if either `items` or `facts` is absent, else `"ok"`. For `stage.py`, fail if `Show` is absent, if `host_sheet` is absent, or if `Show` lacks any of `duration`, `frame`, `stills`; note missing names, else `"ok"`. For `prompts.py` and `checks.py`, add `"ok"` when import succeeds.
- `vdlc_shows/check.py`: add key row item `"Ollama key"`: `"warn"` with note `"OLLAMA_API_KEY is not set"` when `os.environ.get("OLLAMA_API_KEY","").strip()` is empty, else `"ok"`. Add mail row item `"mail settings"`: `"skip"` with note `"not all set"` unless all of `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO` are non-empty after `.strip()`, else `"ok"`.
- `vdlc_shows/__main__.py`: add `main(argv=None) -> int` using `argparse.ArgumentParser(prog="vdlc_shows")` and required subcommand `check` with required `--show`. Dispatch inside `try`: import `run` from `.check`, call `run(args.show)`, call `report.emit()`, return `1 if report.failed else 0`. Catch `(OSError, ValueError)`, print `f"error: {exc}"` to `sys.stderr`, and return `2`.

**Definition of done:**
- [ ] `tests/test_report.py`, `test_add_rejects_unknown_status` and `test_failed`: `pytest.raises(ValueError)` for `"bad"`; `failed` is true with a `fail` row and false with only `ok/warn/skip`.
- [ ] `tests/test_report.py`, `test_markdown_escapes_cells`: add `("ok", "a|b", "x\ny")`; assert `markdown()` contains `"a\\|b"` and `"x y"` and does not contain a raw newline inside the item cell.
- [ ] `tests/test_report.py`, `test_emit_prints_and_appends_summary` and `test_emit_without_summary`: monkeypatch `GITHUB_STEP_SUMMARY` to `tmp_path/"summary.md"`, assert `capsys.readouterr().out == report.markdown()` and the summary file contains the same text; with the env missing assert no summary file is written.
- [ ] `tests/test_check.py`, `test_check_valid_fixture_rows`: `run("tests/fixtures/show")` has no `fail`; markdown contains rows for `show.toml`, `sources.py`, `prompts.py`, `checks.py`, `stage.py`, `Ollama key`, `mail settings`, with key `warn` and mail `skip`.
- [ ] `tests/test_check.py`, `test_check_bad_show_toml_replaces_module_rows`: copy the fixture to `tmp_path`, write invalid `show.toml`, call `run`; assert fail rows mention `show.toml` and markdown does not contain `sources.py`.
- [ ] `tests/test_check.py`, `test_check_missing_module_fails`, `test_check_sources_missing_names`, `test_check_stage_missing_names`, `test_check_import_error_row_no_traceback`: remove `sources.py`, remove `items`/`facts`, remove `Show.frame`, write `raise RuntimeError("boom")`; each produces the matching fail row, and the import-error markdown contains `RuntimeError: boom` but not `Traceback`.
- [ ] `tests/test_check.py`, `test_check_exit_codes`: `main(["check", "--show", "tests/fixtures/show"])` returns `0`; a temporary bad `show.toml` returns `1`; stdout contains the emitted report.
- [ ] `tests/test_check.py`, `test_main_catches_oserror_and_valueerror`: monkeypatch `vdlc_shows.check.run` to raise `OSError("disk")` and then `ValueError("bad")`; assert return `2` and stderr contains `error: disk` or `error: bad`.
- [ ] `tests/test_check.py`, `test_check_does_not_print_secrets`: set sentinel values for all secret env vars, run `main(["check", "--show", "tests/fixtures/show"])`, and assert no sentinel appears in stdout or stderr.

**Verify:**
```bash
python -m pytest tests/test_report.py tests/test_check.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Ollama JSON access and project/CI files
<!-- phase: 3 -->
<!-- targets: vdlc_shows/llm.py, tests/test_llm.py, requirements.in, requirements.txt, ruff.toml, .gitignore, README.md, .github/workflows/tests.yml, tests/test_project.py -->
<!-- frozen: vdlc_shows/settings.py, vdlc_shows/report.py, vdlc_shows/check.py, vdlc_shows/__main__.py, tests/conftest.py, tests/test_settings.py, tests/test_report.py, tests/test_check.py, tests/fixtures/show/**, .github/workflows/sdlc-phase.yml, .github/workflows/sdlc.yml, docs/vdlc-shows.md, sdlc/features/001-vdlc-shows-piece-1-the-base/intent.md, sdlc/features/001-vdlc-shows-piece-1-the-base/spec.md -->

**Goal:** A reviewer can see `chat_json` make exactly the required Ollama request, retry only on non-JSON content, and see the pinned read-only CI workflow, dependency files, Ruff config, `.gitignore`, and README present and internally consistent.

**Changes:**
- `vdlc_shows/llm.py`: add `class LlmError(RuntimeError)`.
- `vdlc_shows/llm.py`: add `available() -> bool` returning `bool(os.environ.get("OLLAMA_API_KEY", "").strip())`.
- `vdlc_shows/llm.py`: add `chat_json(prompt: str, model: str, timeout: int = 300) -> dict | list`. Read `key = os.environ.get("OLLAMA_API_KEY","").strip()`; if empty raise `LlmError("OLLAMA_API_KEY is not set")` without calling `urlopen`. Read `host = os.environ.get("OLLAMA_HOST","").strip() or "https://ollama.com"`, set `url = host.rstrip("/") + "/api/chat"`.
- `vdlc_shows/llm.py`: build body exactly `{"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False, "format": "json"}` and request headers `{"Authorization": f"Bearer {key}", "Content-Type": "application/json"}` using `urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")`.
- `vdlc_shows/llm.py`: attempt at most two calls to `urllib.request.urlopen(request, timeout=timeout)`. For each response, read bytes, decode UTF-8, parse outer JSON, and take `payload["message"]["content"]`. Parse that content with `json.loads`; on `json.JSONDecodeError` or `TypeError`, retry once, then raise `LlmError("Ollama did not return JSON")`. If the parsed value is a `dict` or `list`, return it. If it is valid JSON but not a dict/list, raise `LlmError("Ollama did not return a JSON object or array")` without retrying. Do not catch `urllib.error.URLError` or other network errors.
- `requirements.in`: add `markdown`.
- `requirements.txt`: add `markdown==3.11.4`.
- `ruff.toml`: set `target-version = "py312"` and `[lint] select = ["E4", "E7", "E9", "F"]`.
- `.gitignore`: include `__pycache__/`, `*.py[cod]`, `.pytest_cache/`, `.ruff_cache/`, `.venv/`, `*.wav`, `*.mp4`.
- `README.md`: describe the package as the common Python 3.12 base for VDLC shows; list a show folder’s files (`show.toml`, `sources.py`, `prompts.py`, `checks.py`, `stage.py`, optional local modules, `episodes/`); document `python -m vdlc_shows check --show <folder>` and `python -m vdlc_shows mail --show <folder> --subject <text> --body-file <file> [--attach <file>]...`; document `show.toml` keys and the `OLLAMA_API_KEY`, `OLLAMA_HOST`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`, `MAIL_SERVER`, `MAIL_PORT` environment variables. Do not include `Test Night`, `Pip`, or `test-night`.
- `.github/workflows/tests.yml`: add workflow `name: tests`; `on: pull_request:` and `push: branches: [main]`; `permissions: contents: read`; Ubuntu job with `actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0` and `actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0` with `python-version: "3.12"`. Run `python -m pip install --upgrade pip`, `python -m pip install -r requirements.txt pytest ruff==0.17.8`, `python -m ruff check .`, the exact actionlint download/checksum/extract/run block from the facts, and `python -m pytest -q`. Do not use `${{ ... }}` inside any `run:` block.
- `tests/test_project.py`: static file checks only. Assert workflow text contains `pull_request:`, `main`, `contents: read`, both pinned action strings with comments, `actionlint_1.7.7_linux_amd64.tar.gz`, the SHA-256 `023070a287cd8cccd71515fedc843f1985bf96c436b7effaecce67290e7e0757`, `./actionlint -shellcheck= -pyflakes=`, `python -m pytest -q`, and `python -m ruff check .`; assert `"${{" not in workflow_text`.
- `tests/test_project.py`: assert `requirements.in` contains `markdown`, `requirements.txt` contains `markdown==3.11.4`, `ruff.toml` contains `E4`, `E7`, `E9`, `F`, `.gitignore` contains `__pycache__/`, `.venv/`, `*.wav`, `*.mp4`, and `README.md` contains `python -m vdlc_shows check`, `mail`, `show.toml`, `OLLAMA_API_KEY`, `MAIL_USERNAME`.
- `tests/test_project.py`: scan `Path("vdlc_shows").rglob("*.py")` and `Path(".github/workflows").glob("*.yml")` for the literal strings `Test Night`, `Pip`, and `test-night`; assert none occur. If a `templates/` directory exists, scan it too.

**Definition of done:**
- [ ] `tests/test_llm.py`, `test_chat_json_dict_one_request`: set `OLLAMA_API_KEY=key`; monkeypatch `vdlc_shows.llm.urlopen` with a fake context manager returning `{"message": {"content": "{\"a\": 1}"}}`; assert result `{"a": 1}`, one call, URL `https://ollama.com/api/chat`, parsed request body exactly equal to the required dict, and `Authorization: Bearer key`.
- [ ] `tests/test_llm.py`, `test_chat_json_list_one_request`: same fake returns `{"message": {"content": "[]"}}`; assert result `[]` and one call.
- [ ] `tests/test_llm.py`, `test_chat_json_retries_once_on_non_json` and `test_chat_json_raises_after_two_non_json`: fake returns `"not json"` then `"{\"ok\": true}"`; assert two calls and parsed dict. Fake returns `"bad"` twice; assert two calls and `LlmError`.
- [ ] `tests/test_llm.py`, `test_chat_json_missing_key_no_request`: fake `urlopen` raises `AssertionError` if called; assert `LlmError` before any call.
- [ ] `tests/test_llm.py`, `test_chat_json_honours_ollama_host`: set `OLLAMA_HOST="http://localhost:9999"`; assert the fake sees `http://localhost:9999/api/chat`.
- [ ] `tests/test_llm.py`, `test_chat_json_network_error_passes_through_no_retry`: fake raises `urllib.error.URLError("offline")`; assert the same exception propagates and exactly one call occurred.
- [ ] `tests/test_llm.py`, `test_available`: true with a non-empty `OLLAMA_API_KEY`, false without.
- [ ] `tests/test_project.py`: all static workflow, requirements, Ruff, `.gitignore`, README, and no-fixture-identifier checks pass without network or running actionlint.

**Verify:**
```bash
python -m pytest tests/test_llm.py tests/test_project.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Mail sending and mail command
<!-- phase: 4 -->
<!-- targets: vdlc_shows/mail.py, vdlc_shows/__main__.py, tests/test_mail.py -->
<!-- frozen: vdlc_shows/settings.py, vdlc_shows/report.py, vdlc_shows/check.py, vdlc_shows/llm.py, tests/conftest.py, tests/test_settings.py, tests/test_report.py, tests/test_check.py, tests/test_llm.py, tests/test_project.py, tests/fixtures/show/**, requirements.in, requirements.txt, ruff.toml, .gitignore, README.md, .github/workflows/tests.yml, .github/workflows/sdlc-phase.yml, .github/workflows/sdlc.yml, docs/vdlc-shows.md, sdlc/features/001-vdlc-shows-piece-1-the-base/intent.md, sdlc/features/001-vdlc-shows-piece-1-the-base/spec.md -->

**Goal:** A reviewer can run the mail command with no real server, see the exact skip line, see text and HTML bodies with comments removed and `<details>` contents formatted, see attachments limited in order under 17 MiB, and see single warning lines for failures with exit code 0 while only a missing body file exits 2.

**Changes:**
- `vdlc_shows/mail.py`: add constants `MAX_ATTACHMENT_BYTES = 17 * 1024 * 1024`, `DEFAULT_SERVER = "smtp.gmail.com"`, `DEFAULT_PORT = 465`, `TIMEOUT = 60`.
- `vdlc_shows/mail.py`: add `_warn(name: str, text: object) -> None` that joins `str(text).splitlines()` with spaces, replaces `%` with `%25`, and prints exactly `::warning title={name} mail::{escaped}`.
- `vdlc_shows/mail.py`: add `_one_line(subject: str) -> str` returning `" ".join(str(subject).splitlines()).strip()`.
- `vdlc_shows/mail.py`: add HTML helpers using `re` and `markdown.markdown(..., extensions=["extra"])`: strip HTML comments with `re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)`; format inside `<details>` blocks with a regex `re.compile(r"(<details\\b[^>]*>)(.*?)(</details>)", re.DOTALL | re.IGNORECASE)` that replaces each inner body with `markdown.markdown(inner, extensions=["extra"])`; then convert the whole cleaned text to HTML with `markdown.markdown(..., extensions=["extra"])`.
- `vdlc_shows/mail.py`: add `_append_omitted(body: str, omitted: list[tuple[str,str]]) -> str`; when non-empty, append `\n\n## Attachments not included\n\n` and one line `- \`{name}\`: {reason}` per omitted attachment.
- `vdlc_shows/mail.py`: add `send(show: Show, subject: str, body_file: Path, files: list[Path]) -> bool`. First read stripped `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`; if any is empty print exactly `mail: skipped (MAIL_USERNAME, MAIL_PASSWORD and MAIL_TO are not all set)` and return `False`. Then require `Path(body_file).is_file()`; if not, raise `FileNotFoundError(f"body file not found: {body_file}")`. Read body as UTF-8.
- `vdlc_shows/mail.py`: iterate `files` in order. For each, try `Path(file).read_bytes()`; on `OSError` append `(path.name, "missing")` to `omitted` and continue. If `total + len(data) >= MAX_ATTACHMENT_BYTES`, append `(path.name, "too large")` and continue. Otherwise add `(path.name, data)` to `included`, update `total`, and keep order. Append omitted names to the Markdown body before rendering.
- `vdlc_shows/mail.py`: build `EmailMessage`; set `From` to `MAIL_USERNAME`, `To` to `MAIL_TO`, `Subject` to `_one_line(subject)`; `set_content(text_body)` and `add_alternative(html_body, subtype="html")`; for each included attachment call `add_attachment(data, maintype="application", subtype="octet-stream", filename=name)`.
- `vdlc_shows/mail.py`: read `MAIL_SERVER` stripped or default; read `MAIL_PORT` stripped; if set parse `int`, catching `ValueError`, call `_warn("MAIL_PORT", exc)`, and return `False`; otherwise use `465`. Use `with smtplib.SMTP_SSL(server, port, timeout=60) as smtp:` then `smtp.login(username, password)` and `smtp.send_message(message)`. Catch `Exception` around the SMTP block, call `_warn("SMTP", exc)`, and return `False`. Return `True` after a successful send.
- `vdlc_shows/__main__.py`: keep the existing `check` parser and dispatch; add subparser `mail` with required `--show`, required `--subject`, required `--body-file` type `Path`, and `--attach` with `action="append"`, `default=[]`, and type `Path`. Dispatch `mail` inside the existing `try`: import `load` from `.settings` and `send` from `.mail`; load the show, call `send(show, args.subject, args.body_file, args.attach)`, and return `0`. The existing `(OSError, ValueError)` catch remains the only top-level error handling, so missing body files print `error: ...` to stderr and return `2`.

**Definition of done:**
- [ ] `tests/test_mail.py`, `test_mail_skips_without_settings`: with all three required mail env vars absent, create a body file, monkeypatch `smtplib.SMTP_SSL` to fail if called, call `main(["mail", "--show", "tests/fixtures/show", "--subject", "Hi", "--body-file", body])`; assert return `0`, stdout exactly `mail: skipped (MAIL_USERNAME, MAIL_PASSWORD and MAIL_TO are not all set)`, stderr empty, and no SMTP call.
- [ ] `tests/test_mail.py`, `test_mail_sends_text_and_html`: set `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`; monkeypatch `smtplib.SMTP_SSL` with a fake context manager capturing constructor args, login args, and the sent `EmailMessage`; body contains `<!-- secret -->` and `<details>\n\n**bold**\n\n</details>`. Assert server `smtp.gmail.com`, port `465`, timeout `60`, login args correct, subject is one line when input contains line breaks, both `text/plain` and `text/html` parts exist, HTML has no `<!--`, and HTML contains `<strong>bold</strong>` inside the `<details>` block.
- [ ] `tests/test_mail.py`, `test_mail_server_and_port_overrides`: set `MAIL_SERVER="mail.example.test"` and `MAIL_PORT="2525"`; assert the fake `SMTP_SSL` receives those values.
- [ ] `tests/test_mail.py`, `test_attachments_in_order_and_limit`: create `a.txt`, `b.txt`, `large.bin` with exactly `17 * 1024 * 1024` bytes, and a missing path; call `send(show, "S", body, [a, large, b, missing])`; assert attached filenames in order `["a.txt","b.txt"]`, and both text and HTML bodies name `large.bin` and `missing`/missing filename, while `large.bin` is not attached.
- [ ] `tests/test_mail.py`, `test_mail_server_failure_warning`: set required mail env vars; monkeypatch `smtplib.SMTP_SSL` to raise `OSError("55% bad\\nline")`; call `main([...])`; assert return `0`, stdout has exactly one line `::warning title=SMTP mail::55%25 bad line`, and stderr is empty.
- [ ] `tests/test_mail.py`, `test_mail_bad_port_warning`: set required mail env vars plus `MAIL_PORT="nope"`; call `main([...])`; assert return `0` and stdout starts `::warning title=MAIL_PORT mail::`.
- [ ] `tests/test_mail.py`, `test_mail_missing_body_file_error`: set required mail env vars; call `main([... "--body-file", missing])`; assert return `2`, stderr starts `error: `, and stdout has no warning.
- [ ] `tests/test_mail.py`, `test_mail_secrets_not_printed`: set sentinel secret values and force an SMTP failure; assert no sentinel appears in stdout or stderr.
- [ ] No test opens a real SMTP connection, uses the network, or reads a real address.

**Verify:**
```bash
python -m pytest tests/test_mail.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The synthetic show-package import in `Show.module` could fail relative imports or leak modules across folders; Phase 1 checks `sys.path` equality and non-shared modules.
- Settings validation could stop at the first problem; Phase 1 combines several invalid values and asserts every expected problem is present.
- `check` could print a traceback or try modules after bad `show.toml`; Phase 2 tests bad settings, missing modules, missing names, and import errors with markdown assertions.
- `Report.emit` could write the summary differently from stdout; Phase 2 asserts stdout and the appended summary are the same Markdown.
- `chat_json` could retry on network errors or send the wrong body; Phase 3 fakes `urlopen` and asserts one-request success, two-request non-JSON retry, host override, exact body, and propagated `URLError`.
- The workflow could use unpinned actions or unsupported actionlint arguments; Phase 3 static tests assert the exact pins, checksum, command, and no `${{ ... }}` in `run:` blocks, and the final CI runs the workflow itself.
- Mail HTML conversion could leave comments or fail to format `<details>` content; Phase 4 uses a body with both and inspects the parsed HTML part.
- Attachment limit handling could count a file that reaches exactly 17 MiB or attach out of order; Phase 4 creates an exact-limit file and asserts order plus omission text.
- Warning output could include raw `%` or line breaks; Phase 4 asserts a single escaped warning line.
- Environment leakage could make tests flaky or print secrets; the autouse `tests/conftest.py` fixture removes variables, and Phase 2/4 include sentinel-secret assertions.

## Open questions
- The approved design does not state the return type of `Show.module(name)`; this plan returns `types.ModuleType`.
- The approved design does not state the return type of `llm.available()`; this plan returns `bool`, true when `OLLAMA_API_KEY` is set to a non-empty stripped value.
- The approved design does not define the meaning of the `bool` returned by `mail.send`; this plan returns `True` only when an SMTP send succeeds, and `False` for skip or handled failure.
- The approved design does not specify whether extra keys inside `voices` are rejected; this plan validates and stores only the voices for the configured languages and ignores extras, since no acceptance criterion covers them.
- The approved design does not specify how a subject containing line breaks is normalized; this plan joins lines with spaces and strips the result.
- The approved design does not specify omitted-attachment body wording; this plan uses an `## Attachments not included` Markdown section with ``- `name`: missing`` or ``- `name`: too large``.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/001-vdlc-shows-piece-1-the-base/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/001-vdlc-shows-piece-1-the-base`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

