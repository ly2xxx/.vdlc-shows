# Build log

## Phase 1: Install only to draw

**Status:** done. **Files changed:** `.github/workflows/vdlc-github-youtube.yml`, `tests/test_youtube_workflow.py`.

The YouTube job prepares the show without ffmpeg and the fonts, and a new step installs them only when the episode is filmed or has no `cover.jpg`. Both reply patterns now read capital letters too, as the engine does.

- `sdlc_stage.py verify --feature 011-light-publishing-piece-1-install-only --phase 1 --full`: exit 0. The Verify block passed 57 tests, and the whole suite passed.
- `ruff check .` (0.17.8) and `actionlint -shellcheck= -pyflakes=`: no findings.

**Deviations from the plan:** none.
