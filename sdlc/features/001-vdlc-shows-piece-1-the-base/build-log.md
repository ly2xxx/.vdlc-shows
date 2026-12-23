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
