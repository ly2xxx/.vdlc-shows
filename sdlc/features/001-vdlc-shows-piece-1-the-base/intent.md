<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#piece-1@3346651 -->
# Intent: VDLC shows, piece 1: the base

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Show teams need a shared base for VDLC shows, but without one each show would repeat folder loading and validation, model access, mail handling, reporting and CI setup. That duplication makes settings errors harder to catch and lets show-specific behaviour leak into the engine. Piece 1 gives later show work a validated, tested foundation so those concerns stay common and real show content stays in its folder.

## Outcome
The common `vdlc_shows/` Python 3.12 package exists as the base for VDLC shows: a show's folder can be read into validated settings and checked, the Ollama model can be asked for JSON, mail can be sent with text and HTML bodies and attachments, and reports can be shown in the console and GitHub step summary. Settings use the show's prefix, and no real show name, host, sport, feed or joke lives in the engine, workflows or templates. The package includes an invented test show, offline pytest coverage, pinned dependencies and actions, a read-only CI workflow for Ruff, actionlint and the tests, and a README.

## Done when
- A valid show folder loads into a `Show` with an absolute `folder`; `show.toml` accepts only the required keys, non-empty text for name/host/model/voices, a prefix matching `[a-z][a-z0-9]*(-[a-z0-9]+)*`, `en` and/or `zh` without repeats in main-first order, and two rising positive whole seconds. Anything else, including an unknown key or missing/unreadable file, raises `SettingsError` whose `problems` lists every issue.
- `python -m vdlc_shows check --show <folder>` reports one row each for `show.toml`, the four show modules, the key and the mail settings; a bad `show.toml` replaces module rows with its problems, errors inside show files become rows, and the exit code is 1 only with a `fail`. `Report` accepts only `ok`, `warn`, `skip` and `fail`, escapes table content, tracks failures, prints the report and appends it to `GITHUB_STEP_SUMMARY` when set; `main` turns `OSError` and `ValueError` into `error: ...` and exit 2.
- `chat_json` returns a `dict` or `list` after asking once and retrying once only when the answer is not JSON, raises `LlmError` without a key or after a second non-JSON answer, honours `OLLAMA_HOST` instead of the default host, and passes network errors through.
- `mail --show <folder> --subject <text> --body-file <file> [--attach <file>]...` sends the body as text and HTML without HTML comments, attaches files in order while the combined size stays under 17 MiB, names omitted larger or missing files in the body, skips with the exact message when `MAIL_USERNAME`, `MAIL_PASSWORD` and `MAIL_TO` are not all set, and exits 0 with one `<name> mail` warning for a failing setting or server; only a missing body file is an error.
- The invented fixture show (`Test Night`, host `Pip`, prefix `test-night`, `en` and `zh`, 120–185 seconds, the four modules and `look.py` imported by `stage.py`) supports offline pytest tests that use no network, key, mail server or model download and never a real show; Ruff, actionlint 1.7.7 and pytest run read-only on pull requests and pushes to `main`, with `requirements.in`/`requirements.txt`, pinned actions, `ruff.toml`, `.gitignore` and a README.
- The existing tests still pass.

## Not in scope
- Real show content, including any name, host, sport, feed or joke; anything only one show needs belongs in its folder.
- Later VDLC pieces, including the prompt and check names settled in piece 2.
- 3D hosts and new voices.
- Posting to video sites.
- The films engine `ly2xxx/.vdlc-films`.
- Changes to the shows themselves.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-shows.md#rules-for-every-piece`
- `docs/vdlc-shows.md#facts-the-plan-must-not-guess`
- `docs/vdlc-shows.md#piece-1`

