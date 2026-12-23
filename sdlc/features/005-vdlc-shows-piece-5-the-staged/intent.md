<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-5@a26bfc3 -->
# Intent: VDLC shows piece 5: the staged workflow

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Show operators currently have to coordinate the engine’s separate commands by hand to take a show from story discovery through script, voice, film, book and pull request. That makes the daily run slow and easy to get wrong, and a hung system-package download can hold up checks instead of failing cleanly. One reusable staged workflow is needed so every show gets the same ordered handoff and failure reporting.

## Outcome
`.github/workflows/vdlc-github-show.yml` is a reusable `workflow_call` workflow that runs the show pipeline as one job per stage: find the stories, write the script, record the voice, film the video, make the script book for each language side by side, open the pull request, and report what went wrong after a failure. Stage outputs are handed on as artifacts with the approved retention, so each later stage receives what the earlier one produced. The show’s own workflow continues to own the hours, comment trigger, label and permission to pick.

## Done when
- `.github/workflows/vdlc-github-show.yml` is a `workflow_call` workflow with jobs for `1 · Find the stories`, `2 · Write the script`, `3 · Record the voice`, `4 · Film the video`, `5 · Make the script book`, `6 · Open the pull request`, plus `Report what went wrong` after a failure.
- Stage 5 runs once for each language, side by side.
- Files passed between jobs are artifacts kept for 1 day; videos and books are kept for 30 days.
- Installing system packages (`ffmpeg` and the fonts) has a few-minute time limit and a second try.
- The show’s own workflow, from `templates/show.yml`, still owns the hours, comment trigger, label and permission to pick.
- The existing tests still pass.

## Not in scope
- Moving the show’s hours, comment trigger, label or permission to pick into the reusable workflow.
- Changing the engine modules’ behaviour, the shows themselves, or the films engine.
- 3D hosts, new voices, posting to video sites, and other items the design already excludes.

## Open questions
- The approved text says exact names are added before the piece starts, but does not list them here; assumption: the stage titles above are used as the stable reference until those exact names are supplied.
- The text says the show’s own workflow from `templates/show.yml` keeps its triggers and permissions, but does not show the call wiring; assumption: that wrapper wiring is handled by the show template and is not redefined in this intent.
- No existing piece 5 intent is present in the repository files; assumption: this is a new intent rather than a revision of an earlier one.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-shows.md#rules-for-every-piece`
- `docs/vdlc-shows.md#facts-the-plan-must-not-guess`
- `docs/vdlc-shows.md#done`
- `docs/vdlc-shows.md#piece-5`

