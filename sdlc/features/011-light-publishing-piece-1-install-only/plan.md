<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/light-publishing.md#rules-for-every-piece,docs/light-publishing.md#facts-the-plan-must-not-guess,docs/light-publishing.md#piece-1@90663bf -->
## Approach
Edit only `.github/workflows/vdlc-github-youtube.yml` so the `post` job stops asking the shared action for tools in Prepare the show, adds a small draw gate after the episode step, and calls the same shared action again with `tools: "true"` only when that gate says drawing is needed. Lowercase the reply words only inside the two existing reply-pattern tests in `Get the episode and its video`, then add focused pytest tests for step order, the draw script, the install `if`, mixed-case replies, and `/publish SHORT`. The shared action, daily workflow, existing tests, and all publishing behaviour stay unchanged.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| The `post` job's steps run in this order: Get the repository, Get the engine, Prepare the show, Get the episode and its video, See if something has to be drawn, Install ffmpeg and the fonts, Get the voice model, Post it, Answer on the pull request, Say why it failed; only Install ffmpeg and the fonts passes the shared action `tools: "true"`. | 1, 2, 3, 4, 12 | 1 |
| Run with bash in a temporary folder, the script of See if something has to be drawn writes `tools=true` to `$GITHUB_OUTPUT` when `FILM` is `true` or `$FOLDER/cover.jpg` is not a file, writes nothing otherwise, and exits 0 in each case. | 5, 6, 7 | 1 |
| Install ffmpeg and the fonts runs only when `steps.draw.outputs.tools` is `true`: the `if` is true for `tools` `true` and false when the draw step wrote nothing. | 8, 9 | 1 |
| Both reply patterns in Get the episode and its video read lowercased words, so `/publish Refilm`, `/publish PUBLIC refilm` and `/publish Short Refilm` give `film=true`, and `/publish SHORT` needs only the Short's file. | 10, 11 | 1 |
| The new tests in `tests/test_youtube_workflow.py` pass and `python -m pytest -q` is green. | 13 | 1 |
| The existing tests still pass. | 13 | 1 |

## Phase 1: Install only to draw
<!-- phase: 1 -->
<!-- targets: .github/workflows/vdlc-github-youtube.yml, tests/test_youtube_workflow.py -->
<!-- frozen: .github/actions/prepare/action.yml, .github/actions/say-why/action.yml, .github/workflows/vdlc-github-show.yml, templates/show.yml, templates/youtube.yml, tests/actions.py, tests/conftest.py, tests/stand_in.py, tests/stand_in_gh.py, tests/test_aloud.py, tests/test_book.py, tests/test_check.py, tests/test_episode.py, tests/test_film.py, tests/test_llm.py, tests/test_mail.py, tests/test_numbers.py, tests/test_page.py, tests/test_project.py, tests/test_record.py, tests/test_rehearsal.py, tests/test_report.py, tests/test_scripts.py, tests/test_settings.py, tests/test_sfx.py, tests/test_short.py, tests/test_sourced.py, tests/test_tall.py, tests/test_template.py, tests/test_timing.py, tests/test_topics.py, tests/test_trace.py, tests/test_voice.py, tests/test_words.py, tests/test_workflow.py, tests/test_write.py, tests/test_youtube.py -->

**Goal:** The YouTube `post` job installs ffmpeg and fonts only when the episode must be filmed again or its `cover.jpg` is missing, and the new focused tests prove the gate, the reply casing, and the unchanged existing behaviour.

**Changes:**

- `.github/workflows/vdlc-github-youtube.yml`: in `jobs.post.steps`, make the step names appear in exactly this order:
  1. `Get the repository`
  2. `Get the engine`
  3. `Prepare the show`
  4. `Get the episode and its video`
  5. `See if something has to be drawn`
  6. `Install ffmpeg and the fonts`
  7. `Get the voice model`
  8. `Post it`
  9. `Answer on the pull request`
  10. `Say why it failed`

- `.github/workflows/vdlc-github-youtube.yml`: in `Prepare the show`, remove the line `tools: "true"` and its comment. Keep the step exactly:
  ```yaml
        uses: ./.vdlc-engine/.github/actions/prepare
        with:
          show: ${{ inputs.show }}
          variables: ${{ toJSON(vars) }}
  ```
  Do not add any other `with` key.

- `.github/workflows/vdlc-github-youtube.yml`: in the `run` script of `Get the episode and its video`, both existing reply-pattern tests currently test `"$words"`; change only those two subjects to `"${words,,}"`. Keep `id: episode`, keep the existing output keys `folder`, `film`, `video`, `short`, and add no new output.

- `.github/workflows/vdlc-github-youtube.yml`: immediately after `Get the episode and its video`, insert this step exactly:
  ```yaml
        - name: See if something has to be drawn
          id: draw
          env:
            FILM: ${{ steps.episode.outputs.film }}
            FOLDER: ${{ steps.episode.outputs.folder }}
          run: |
            if [ "$FILM" = "true" ] || [ ! -f "$FOLDER/cover.jpg" ]; then
              echo "tools=true" >> "$GITHUB_OUTPUT"
            fi
  ```
  The `run` script must contain no `${{` sequence. It must exit 0 both when it writes `tools=true` and when it writes nothing.

- `.github/workflows/vdlc-github-youtube.yml`: immediately after the draw step, insert this step exactly:
  ```yaml
        - name: Install ffmpeg and the fonts
          if: steps.draw.outputs.tools == 'true'
          uses: ./.vdlc-engine/.github/actions/prepare
          with:
            show: ${{ inputs.show }}
            variables: ${{ toJSON(vars) }}
            tools: "true"
  ```

- `.github/workflows/vdlc-github-youtube.yml`: keep `Get the voice model`, `Post it` (`id: post`), `Answer on the pull request`, and `Say why it failed` unchanged apart from their new positions after the install step. Keep every `run` script free of `${{`. Only `Install ffmpeg and the fonts` may contain the action input `tools: "true"`.

- `tests/test_youtube_workflow.py`: change the existing import line from `from actions import Expression, fill, load` to `from actions import Expression, fill, load, pairs`. Do not change or remove any existing test function. Append this module-level constant and these test functions at the end of the file:
  ```python
  EXPECTED_POST_STEPS = [
      "Get the repository",
      "Get the engine",
      "Prepare the show",
      "Get the episode and its video",
      "See if something has to be drawn",
      "Install ffmpeg and the fonts",
      "Get the voice model",
      "Post it",
      "Answer on the pull request",
      "Say why it failed",
  ]


  def test_the_post_job_installs_only_to_draw():
      assert [step["name"] for step in JOB["steps"]] == EXPECTED_POST_STEPS
      prepare = STEPS["Prepare the show"]
      assert prepare["uses"] == "./.vdlc-engine/.github/actions/prepare"
      assert prepare["with"] == {"show": "${{ inputs.show }}", "variables": "${{ toJSON(vars) }}"}
      draw = STEPS["See if something has to be drawn"]
      assert draw["id"] == "draw"
      assert draw["env"] == {"FILM": "${{ steps.episode.outputs.film }}", "FOLDER": "${{ steps.episode.outputs.folder }}"}
      install = STEPS["Install ffmpeg and the fonts"]
      assert install["if"] == "steps.draw.outputs.tools == 'true'"
      assert install["uses"] == "./.vdlc-engine/.github/actions/prepare"
      assert install["with"] == {"show": "${{ inputs.show }}", "variables": "${{ toJSON(vars) }}", "tools": "true"}
      assert [step["name"] for step in JOB["steps"] if step.get("with", {}).get("tools") == "true"] == ["Install ffmpeg and the fonts"]


  @pytest.mark.parametrize("film, cover, expected", [
      ("true", "file", {"tools": "true"}),
      ("", "file", {}),
      ("", "none", {"tools": "true"}),
      ("", "directory", {"tools": "true"}),
  ])
  def test_the_draw_step_writes_tools_only_when_required(tmp_path, film, cover, expected):
      out = tmp_path / "output"
      out.write_text("")
      folder = tmp_path / "episode"
      folder.mkdir()
      if cover == "file":
          (folder / "cover.jpg").write_text("picture")
      elif cover == "directory":
          (folder / "cover.jpg").mkdir()
      env = {**os.environ, "FILM": film, "FOLDER": str(folder), "GITHUB_OUTPUT": str(out)}
      done = subprocess.run(
          ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", STEPS["See if something has to be drawn"]["run"]],
          cwd=tmp_path, env=env, capture_output=True, text=True,
      )
      assert done.returncode == 0
      assert pairs(out.read_text()) == expected


  @pytest.mark.parametrize("context, expected", [
      ({"steps": {"draw": {"outputs": {"tools": "true"}}}}, True),
      ({"steps": {"draw": {"outputs": {}}}}, False),
  ])
  def test_install_runs_only_when_draw_wrote_tools(context, expected):
      assert Expression(STEPS["Install ffmpeg and the fonts"]["if"], context).value() is expected


  @pytest.mark.parametrize("comment", [
      "/publish Refilm",
      "/publish PUBLIC refilm",
      "/publish Short Refilm",
  ])
  def test_a_reply_in_any_case_films(studio, comment):
      artifacts(studio / "gh")
      assert find(studio, COMMENT=comment) == (0, {"folder": f"shows/my/episodes/{NAME}", "film": "true"})


  def test_an_upper_case_short_needs_only_the_short(studio):
      artifacts(studio / "gh", SHORT)
      code, out = find(studio, COMMENT="/publish SHORT")
      assert code == 0 and set(out) == {"folder", "short"}
  ```

**Definition of done:**

- [ ] `tests/test_youtube_workflow.py`, `test_the_post_job_installs_only_to_draw`: proves spec behaviours 1, 2, 3, and 4 with exact step-name order, `Prepare the show` having no `tools` key, the `draw` step having `id: draw` and exactly `FILM`/`FOLDER` env values, `Install ffmpeg and the fonts` having the exact `if`, action reference, and `with` dictionary, and only that step having `with.tools == "true"`. No teardown: the test reads the module-level loaded YAML only.
- [ ] `tests/test_youtube_workflow.py`, `test_the_draw_step_writes_tools_only_when_required`: proves spec behaviours 5, 6, and 7 by running the real `run` script with `bash --noprofile --norc -eo pipefail`, from `tmp_path`, with an empty `$GITHUB_OUTPUT` file. Cases: `FILM="true"` plus a regular `cover.jpg` expects exit 0 and `{"tools": "true"}`; `FILM=""` plus a regular `cover.jpg` expects exit 0 and `{}`; `FILM=""` plus no `cover.jpg` expects exit 0 and `{"tools": "true"}`; `FILM=""` plus `cover.jpg` as a directory expects exit 0 and `{"tools": "true"}`. Cleanup: `tmp_path` is owned by pytest; no server or background thread is started.
- [ ] `tests/test_youtube_workflow.py`, `test_install_runs_only_when_draw_wrote_tools`: proves spec behaviours 8 and 9 with `Expression(STEPS["Install ffmpeg and the fonts"]["if"], context).value() is True` for `{"steps": {"draw": {"outputs": {"tools": "true"}}}}` and `is False` for `{"steps": {"draw": {"outputs": {}}}}`. No teardown needed.
- [ ] `tests/test_youtube_workflow.py`, `test_a_reply_in_any_case_films`: proves spec behaviour 10 for `/publish Refilm`, `/publish PUBLIC refilm`, and `/publish Short Refilm` by clearing the fake GitHub artifacts, running the existing `find(studio, COMMENT=comment)` helper, and asserting exactly `(0, {"folder": f"shows/my/episodes/{NAME}", "film": "true"})`. The existing `studio` fixture uses `tmp_path`; no extra teardown.
- [ ] `tests/test_youtube_workflow.py`, `test_an_upper_case_short_needs_only_the_short`: proves spec behaviour 11 by providing only the existing `SHORT` artifact, running `find(studio, COMMENT="/publish SHORT")`, and asserting exit code 0 and output keys exactly `{"folder", "short"}` so neither `film` nor `video` appears. The existing `studio` fixture uses `tmp_path`; no extra teardown.
- [ ] Existing `tests/test_youtube_workflow.py::test_only_one_step_has_the_keys_and_no_script_holds_outside_text` is unchanged and still passes, proving spec behaviour 12 and preserving the existing secrets/pin constraints.
- [ ] Existing tests in `tests/test_youtube_workflow.py` are unchanged and still pass, including `test_it_gets_the_episode_and_the_video_of_its_own_run`, `test_filming_again_needs_no_video`, `test_other_replies_do_not_film`, `test_for_the_short_only_its_own_file_is_needed`, and `test_a_short_that_is_gone_can_be_filmed_again`.
- [ ] The repository-wide `python -m pytest -q` is green at final verification; this phase modifies no existing test outside `tests/test_youtube_workflow.py` and adds no new dependencies.

**Verify:**
```bash
python -m pytest tests/test_youtube_workflow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks

- YAML indentation or step placement can break the exact order or put the draw/install steps in the wrong relative position; `test_the_post_job_installs_only_to_draw` catches this.
- Leaving `tools: "true"` on `Prepare the show`, or adding it to another step, would make every reply install tools again; `test_the_post_job_installs_only_to_draw` catches this.
- The draw script can fail under `bash -e` if it writes no output and exits non-zero; `test_the_draw_step_writes_tools_only_when_required` checks exit code 0 for every branch.
- The draw script can use `${{` inside `run`, or write the wrong output key/newline; the new draw-script test and the unchanged `test_only_one_step_has_the_keys_and_no_script_holds_outside_text` catch this.
- The install `if` can be quoted or compared incorrectly; `test_install_runs_only_when_draw_wrote_tools` and the structural assertions catch this.
- Changing the wrong occurrence of `"$words"`, or not lowercasing both reply patterns, can leave mixed-case replies unfilmed; `test_a_reply_in_any_case_films` and the existing lowercase reply tests catch this.
- Adding a new output to `Get the episode and its video` would break the existing exact-output dictionaries; the existing episode tests catch this.
- Importing `pairs` incorrectly or leaving the test file with a syntax error fails the focused Verify command immediately.
- The focused command runs only `tests/test_youtube_workflow.py`; final verification runs the repository-wide suite and catches cross-test issues outside that file.

## Open questions
None.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/011-light-publishing-piece-1-install-only/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/011-light-publishing-piece-1-install-only`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

