<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/light-publishing.md#rules-for-every-piece,docs/light-publishing.md#facts-the-plan-must-not-guess,docs/light-publishing.md#piece-1@fd4b758 -->
## Summary
The YouTube workflow will stop installing ffmpeg and fonts for every publishing reply. It will install them only when the episode must be filmed again or its `cover.jpg` is missing, so replies that only publish or upload an existing video skip that tool setup.

## Behaviour
1. Given `.github/workflows/vdlc-github-youtube.yml`, when the `post` job’s step names are read in order, then the order is exactly: Get the repository; Get the engine; Prepare the show; Get the episode and its video; See if something has to be drawn; Install ffmpeg and the fonts; Get the voice model; Post it; Answer on the pull request; Say why it failed.
2. Given the `post` job, when the `Prepare the show` step is inspected, then it has no `tools` input under `with`.
3. Given the `post` job, when each step’s action inputs are inspected, then `Install ffmpeg and the fonts` is the only step whose action inputs contain `tools` set to the string `"true"`.
4. Given the `Install ffmpeg and the fonts` step, when its action reference and inputs are inspected, then it uses `./.vdlc-engine/.github/actions/prepare` with `show: ${{ inputs.show }}`, `variables: ${{ toJSON(vars) }}`, and `tools: "true"`.
5. Given the `See if something has to be drawn` step is run by bash from a temporary directory with `$GITHUB_OUTPUT` pointing at an empty file, when `FILM` is `true` and `$FOLDER/cover.jpg` is a regular file, then `$GITHUB_OUTPUT` contains `tools=true` and the script exits 0.
6. Given the `See if something has to be drawn` step is run by bash from a temporary directory with `$GITHUB_OUTPUT` pointing at an empty file, when `FILM` is empty and `$FOLDER/cover.jpg` is a regular file, then `$GITHUB_OUTPUT` contains no `tools` entry and the script exits 0.
7. Given the `See if something has to be drawn` step is run by bash from a temporary directory with `$GITHUB_OUTPUT` pointing at an empty file, when `FILM` is empty and `$FOLDER/cover.jpg` is not a regular file, including when it is missing, then `$GITHUB_OUTPUT` contains `tools=true` and the script exits 0.
8. Given the `Install ffmpeg and the fonts` step’s `if` is evaluated by `tests.actions.Expression` with a context where `steps.draw.outputs.tools` is `"true"`, when evaluated, then its value is true.
9. Given the `Install ffmpeg and the fonts` step’s `if` is evaluated by `tests.actions.Expression` with a context where `steps.draw.outputs.tools` is absent because `draw` wrote nothing, when evaluated, then its value is false.
10. Given a valid episode for the pull request and a reply body that is any of `/publish Refilm`, `/publish PUBLIC refilm`, or `/publish Short Refilm`, when `Get the episode and its video` runs with that reply, then its outputs include `film` with value `"true"`.
11. Given a valid Short artifact and no English video artifact, when `Get the episode and its video` runs with the reply `/publish SHORT`, then its outputs contain `folder` and `short`, and do not contain `film` or `video`.
12. Given the workflow, when every `run` script is inspected, then no `run` script contains `${{`.
13. Given the repository, when `python -m pytest -q` runs, then it exits 0, including the new tests in `tests/test_youtube_workflow.py` and the unchanged existing tests.

## Interfaces
No Python function, class, route, or JSON response signature is added or changed. `.github/actions/prepare/action.yml` keeps its existing `tools` input, default `"false"`, and script.

In `.github/workflows/vdlc-github-youtube.yml`:

- `jobs.post.steps`: contains the step names in the exact order listed in Behaviour criterion 1.
- `Prepare the show`: keeps `uses: ./.vdlc-engine/.github/actions/prepare` and `with.show: ${{ inputs.show }}` and `with.variables: ${{ toJSON(vars) }}`; it has no `with.tools`.
- `Get the episode and its video`: keeps `id: episode`; in its `run`, both reply-pattern tests use `"${words,,}"` in place of `"$words"`; it keeps its existing output keys `folder`, `film`, `video`, and `short`, with no new output.
- `See if something has to be drawn`: new step with `name: See if something has to be drawn`, `id: draw`, `env.FILM: ${{ steps.episode.outputs.film }}`, and `env.FOLDER: ${{ steps.episode.outputs.folder }}`; it writes the step output key `tools` with string value `"true"` to `$GITHUB_OUTPUT` only when required, otherwise the key is absent.
- `Install ffmpeg and the fonts`: new step with `name: Install ffmpeg and the fonts`, `if: steps.draw.outputs.tools == 'true'`, `uses: ./.vdlc-engine/.github/actions/prepare`, `with.show: ${{ inputs.show }}`, `with.variables: ${{ toJSON(vars) }}`, and `with.tools: "true"`.
- `Get the voice model`, `Post it` with `id: post`, `Answer on the pull request`, and `Say why it failed`: unchanged apart from their positions after the new gate and install steps.

In `tests/test_youtube_workflow.py`:

- New pytest test functions are added. No existing test function is changed or removed.
- The new tests use the existing `STEPS`, `JOB`, `find(studio, **env)`, and `Expression(source: str, contexts: dict).value()` interfaces. No change is made to `tests/actions.py`.

## Out of scope
- Changing `.github/workflows/vdlc-github-show.yml`; the daily run continues to film and install tools every time.
- Changing `.github/actions/prepare/action.yml`, including its `tools` input, its default `"false"`, or its script; no new action and no copied action script.
- Changing how ffmpeg is obtained, adding retries or time limits for the download, or changing the text of the failure answer.
- Changing `vdlc_shows/`, `vdlc_shows/youtube.py`, `asked(comment)`, the templates, or the videos, titles, comments, answers, rights, and secrets a reply produces.
- Changing or removing any existing test.
- Adding new outputs to `Get the episode and its video`, changing its `episode` id, or changing the scripts or inputs/outputs of `Get the voice model`, `Post it`, `Answer on the pull request`, or `Say why it failed`.

## Open questions
None.
