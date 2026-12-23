# Build log

## Phase 1: Settings and fixture show

Status: built. Files changed: vdlc_shows/__init__.py, vdlc_shows/settings.py, tests/conftest.py, tests/test_settings.py, tests/fixtures/show/ (six files).

`load(folder)` reads a show's `show.toml` and names every problem in it at once. `Show` gives the show's variables, model and voices, and imports the show's own files under a package name of their own, so that `from . import look` works and two shows never mix.

**Checks**

- `python -m pytest tests/test_settings.py -v`: 20 passed
- `sdlc_stage.py verify --phase 1`: exit 0

**Deviations**

- `Show.module` uses one package name for each folder (from a hash of its path) and `importlib.import_module`, not a new random package for each call. Asked twice, it gives the same module, so `stage.py` isn't loaded a second time; two folders still never share one, which the plan asks for and a test checks.
- A voice for a language the show doesn't have is a problem, where the plan ignores it. The design says anything else is refused.
- `conftest.py` also removes `OLLAMA_HOST` and the fixture show's own variables. Without that, a tester's own settings could change a result.
- The missing and the unreadable `show.toml` are one test with three cases (missing, not TOML, not UTF-8), in place of a patched `PermissionError`.

## Phase 2: Report, check command, and main error handling

Status: built. Files changed: vdlc_shows/report.py, vdlc_shows/check.py, vdlc_shows/__main__.py, tests/test_report.py, tests/test_check.py.

`Report` collects rows and prints them as a table, on the run's page too. `check --show <folder>` gives one row for each file and setting, and an error inside a show's file is a row, not a traceback.

**Checks**

- `python -m pytest tests/test_report.py tests/test_check.py -v`: 19 passed
- `sdlc_stage.py verify --phase 2`: exit 0

**Deviations**

- `report.py` also has `warning(title, text)`, the one-line GitHub warning. Every later piece needs it, so it isn't kept inside the mail module.
- `check` doesn't look for `duration` on the class `Show`: in the shows it is set when a `Show` is made, so the plan's test would fail both of them. The names `frame` and `stills` are checked.
- The report's heading names the show (`Check of Test Night`), and `show.toml`'s row says what it holds.
- With a bad `show.toml` the rows for the key and the mail settings are still there. The design leaves out only the modules.
- A show's file that calls `sys.exit` is a row too.

## Phase 3: Ollama JSON access and project/CI files

Status: built. Files changed: vdlc_shows/llm.py, tests/test_llm.py, requirements.in, requirements.txt, ruff.toml, .gitignore, README.md, .github/workflows/tests.yml, tests/test_project.py.

`chat_json` asks the model once, and once more when the answer isn't JSON. The repository's own checks run Ruff, actionlint and the tests on every pull request and push to `main`, and the README explains a show's files, the commands and the settings.

**Checks**

- `python -m pytest tests/test_llm.py tests/test_project.py -v`: 18 passed
- `sdlc_stage.py verify --phase 3`: exit 0

**Deviations**

- The workflow installs with one `pip install -q`, without upgrading pip first: everything it installs is pinned but pytest.
- `test_project.py` also checks that the engine names neither of the two real shows, their hosts, nor the invented one.

## Phase 4: Mail sending and mail command

Status: built. Files changed: vdlc_shows/mail.py, vdlc_shows/__main__.py, tests/test_mail.py.

`mail --show <folder>` sends a Markdown file as an email with its files attached. Without the settings it says so, and with wrong ones it prints one warning; the run goes on in both cases.

**Checks**

- `python -m pytest tests/test_mail.py -v`: 13 passed
- `sdlc_stage.py verify --phase 4`: exit 0

**Deviations**

- The code is the shows' own, moved, not the plan's new version. So the inside of `<details>` is formatted by the `markdown` library, a file has its real type (a video opens as a video), and the note about a file that is too large keeps its words, which point to the run's artifacts.
- Every failure has the warning title `<name> mail`, as the design says, where the plan has `SMTP mail` and `MAIL_PORT mail`.
- A missing file is left out without a note, as the design says. The plan names it in the email.

### Fix after the review

The review of the first build found that a mail warning repeated the error's own words, which can hold a setting: the port, the server or a refused address. The design says no secret is ever printed. The warning now gives only the kind of error and the server's code, such as `SMTPAuthenticationError 535`. `test_mail_secrets_not_printed` failed in all five cases before the change and passes now. Files changed: vdlc_shows/mail.py, tests/test_mail.py.
