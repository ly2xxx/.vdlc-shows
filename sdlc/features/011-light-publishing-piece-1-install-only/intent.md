<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/light-publishing.md#rules-for-every-piece,docs/light-publishing.md#facts-the-plan-must-not-guess,docs/light-publishing.md#piece-1@7d87edd -->
# Intent: Install only to draw

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem

A reply such as `/publish public` or `/publish` on a pull request whose video is already made still downloads and installs ffmpeg and the fonts, because the Prepare the show step always asks the shared action for its tools. That is several minutes of a run and its bandwidth spent on tools the reply never uses. Whoever answers a publishing request pays that cost on every reply that only publishes or uploads what already exists.

## Outcome

The YouTube workflow installs ffmpeg and the fonts only when something has to be drawn: the episode is filmed again, or the episode's `cover.jpg` is not there yet. A reply that only makes a video public, or uploads one that is ready, installs neither. The change belongs in `.github/workflows/vdlc-github-youtube.yml`, covered by tests in `tests/test_youtube_workflow.py`; the shared action in `.github/actions/prepare/action.yml` stays as it is, and nothing else a reply does changes.

## Done when

- The `post` job's steps run in this order: Get the repository, Get the engine, Prepare the show, Get the episode and its video, See if something has to be drawn, Install ffmpeg and the fonts, Get the voice model, Post it, Answer on the pull request, Say why it failed; only Install ffmpeg and the fonts passes the shared action `tools: "true"`.
- Run with bash in a temporary folder, the script of See if something has to be drawn writes `tools=true` to `$GITHUB_OUTPUT` when `FILM` is `true` or `$FOLDER/cover.jpg` is not a file, writes nothing otherwise, and exits 0 in each case.
- Install ffmpeg and the fonts runs only when `steps.draw.outputs.tools` is `true`: the `if` is true for `tools` `true` and false when the draw step wrote nothing.
- Both reply patterns in Get the episode and its video read lowercased words, so `/publish Refilm`, `/publish PUBLIC refilm` and `/publish Short Refilm` give `film=true`, and `/publish SHORT` needs only the Short's file.
- The new tests in `tests/test_youtube_workflow.py` pass and `python -m pytest -q` is green.
- The existing tests still pass.

## Not in scope

- The daily run `.github/workflows/vdlc-github-show.yml`, which keeps filming every time.
- `.github/actions/prepare/action.yml` itself: its `tools` input, its default `"false"` and its script stay unchanged, and no new action or copy of its script is made.
- Another way to get ffmpeg, other retries or time limits for the download, and the text of the failure answer.
- `vdlc_shows/`, the templates, `vdlc_shows/`'s behaviour, and the videos, titles, comments, answers, rights and secrets a reply produces.
- Changing or removing any existing test.

## Open questions

None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/light-publishing.md#rules-for-every-piece`
- `docs/light-publishing.md#facts-the-plan-must-not-guess`
- `docs/light-publishing.md#piece-1`

