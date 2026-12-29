# Light publishing

A person who replies `/publish public` waits while ffmpeg and four fonts are installed, though nothing
is drawn or filmed. On 2026-12-29 the download server hung and two such replies failed, for videos that
were on YouTube already. From now on they are installed only when something has to be drawn.
It is built in 2 pieces, in order: the engine here, then the two shows of `ly2xxx/yang_film_studio`.

## Rules for every piece

- **One workflow changes**: `.github/workflows/vdlc-github-youtube.yml`. The daily run, `vdlc-github-show.yml`, stays as it is: it films every time.
- **The shared action stays as it is**: `.github/actions/prepare/action.yml` installs ffmpeg and the fonts when its input `tools` is `"true"`. It is called a second time for that. No new action, and no copy of its script.
- **Nothing else that a reply does changes**: the same videos, titles, comments, answers, rights and secrets.
- **Text from outside stays in `env`**: no `${{` inside a `run`.
- **Tests**: pytest, in `tests/test_youtube_workflow.py`, in the style of that file. They run the workflow's real scripts with a stand-in `gh`, without a network, ffmpeg or a key. No existing test is changed or removed; new ones are added.
- **Never in scope**: other retries or time limits for the download, another way to get ffmpeg, the text of the failure answer, `vdlc_shows/`, the templates.

## Facts the plan must not guess

Read from the code on 2026-12-29. Use these exactly.

- `.github/workflows/vdlc-github-youtube.yml` has one job, `post`, with the steps, in order: Get the repository, Get the engine, Prepare the show, Get the episode and its video (id `episode`), Get the voice model, Post it (id `post`), Answer on the pull request, Say why it failed.
- Prepare the show is `uses: ./.vdlc-engine/.github/actions/prepare` with `show: ${{ inputs.show }}`, `variables: ${{ toJSON(vars) }}` and `tools: "true"`. The action's default for `tools` is `"false"`. It also sets `SHOW_NAME` and `SHOW_PREFIX`, which the step `episode` needs, so it must run before that step. Running it twice is safe.
- The step `episode` writes `folder`, and `film=true`, `video` and `short` when they apply. Existing tests compare **all** its outputs with exact dictionaries, so it must get no new output.
- It recognises a reply with two bash patterns on `$words`, one for `refilm` and one for `short`. They see only small letters.
- `vdlc_shows/youtube.py`, `asked(comment)`, reads the same words in any case, so `/publish Refilm` films. Today that works only because ffmpeg is always there.
- `vdlc_shows/youtube.py`, `_picture`: a new upload takes `cover.jpg` from the episode's folder. Only when there is none, or when it was filmed again, a cover is drawn, which needs the fonts.
- `tests/test_youtube_workflow.py`: `STEPS` has each step by its name, `JOB` the job, `NAME` the episode's folder name, `find(studio, **env)` runs the step `episode` and gives `(exit code, outputs)`, and `Expression(text, contexts).value()` from `tests/actions.py` evaluates an `if`. It knows no `hashFiles`.
- `test_only_one_step_has_the_keys_and_no_script_holds_outside_text` allows `secrets.` only in the step Post it, and only the two `actions/…` pins that are there now.

## Done

- **Piece 1** (`.github/workflows/vdlc-github-youtube.yml`): Prepare the show installs no tools. The step `draw` (See if something has to be drawn) gives `tools=true` for an episode that is filmed or has no `cover.jpg`, and only then Install ffmpeg and the fonts calls the same action with `tools: "true"`. Both reply patterns read capital letters too. Five new test functions are at the end of `tests/test_youtube_workflow.py`.
- **Piece 2** (`ly2xxx/yang_film_studio`): both shows use engine commit `eca78204b629a377694ce638f3fb77e39ba0eae6`.

## Piece 1: Install only to draw

A reply that only makes a video public, or uploads one that is ready, installs no ffmpeg and no fonts. One phase is enough.

In `.github/workflows/vdlc-github-youtube.yml`:

- **Prepare the show** loses its line `tools: "true"`, with the comment on it.
- In **Get the episode and its video**, both patterns test `"${words,,}"` in place of `"$words"`, so they see the same wishes as `asked`. Nothing else in the script changes.
- Right after it, a step **See if something has to be drawn**, `id: draw`, with `FILM: ${{ steps.episode.outputs.film }}` and `FOLDER: ${{ steps.episode.outputs.folder }}` in `env`. Its script writes `tools=true` to `$GITHUB_OUTPUT` when `$FILM` is `true` or `$FOLDER/cover.jpg` is not a file. Otherwise it writes nothing. It ends well in both cases.
- Then a step **Install ffmpeg and the fonts**, `if: steps.draw.outputs.tools == 'true'`, that uses the same action as Prepare the show, with the same `show` and `variables` and with `tools: "true"`.
- **Get the voice model** and all steps after it stay as they are.

An older episode without a `cover.jpg` still installs both, also for its Short. That is meant: it is rare, and the rule stays simple.

Tests to add in `tests/test_youtube_workflow.py`:

- The order of the job's steps by name, and that only Install ffmpeg and the fonts gives `tools`.
- The script of `draw`, run with bash in a temporary folder: with a `cover.jpg` and an empty `FILM` it writes nothing; with `FILM=true`, or without a `cover.jpg`, it writes `tools=true`. The exit code is 0 each time.
- The `if` of Install ffmpeg and the fonts is true for `tools` `true`, and false when `draw` wrote nothing.
- `/publish Refilm`, `/publish PUBLIC refilm` and `/publish Short Refilm` give `film=true`; `/publish SHORT` gives only the Short's file.

The whole suite passes: `python -m pytest -q`.

## Piece 2: The two shows use it

Built in `ly2xxx/yang_film_studio` without a pipeline run, because only a version changes: `safe-mode.yml`, `safe-mode-youtube.yml`, `bounce-back.yml`, `bounce-back-youtube.yml` and `docs/vdlc-shows.md` name the engine's commit of piece 1. The tests of both shows pass with it.

It is proven by a real reply: its run skips Install ffmpeg and the fonts, and the answer says that the video is public.
