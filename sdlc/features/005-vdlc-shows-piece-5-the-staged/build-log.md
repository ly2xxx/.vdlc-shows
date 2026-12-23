# Build log

## Phase 1: What a command tells the run

Status: built. Files changed: vdlc_shows/report.py, settings.py, topics.py, write.py, film.py and __main__.py; tests/conftest.py and the tests of report, settings, topics, write, film, voice and book.

Every command says what it made on the run's page, in short lines without folders, and gives the workflow what its later jobs need. `settings` prints the show's name, prefix and variables, and `write --issue` goes on to the day's next stories.

**Checks**

- `python -m pytest tests/test_report.py tests/test_settings.py tests/test_topics.py tests/test_write.py tests/test_film.py tests/test_voice.py tests/test_book.py tests/test_episode.py -v`: 229 passed
- `sdlc_stage.py verify --phase 1`: exit 0

**Deviations**

- `episode.said` is there since piece 4 and shows text as it was written. The plan takes it for a new function that joins a script's lines, so `episode.py` and its tests stay as they are.
- `film.loudness` gives the loudness as videos are judged, such as `-14.0 LUFS`, as text for the page. The plan reads another scale, the mean volume in dB.
- `write --issue` comes with `--pick`, as the workflow has both: the picked story first, then the issue's next ones. The plan writes stories 1 to 3 without a pick.
- `stories` is the number of stories, all that the next job must know. The plan puts the whole issue into it, and an `issue` output, which only the step that opens the issue can give.
- An unknown model error, or a mistake in the engine, still ends the command. The plan's own handler gives exit code 1 for a damaged file; it stays 2.
- The tests have other names than in the plan and prove the same behaviours.
- An output's end marker is random for each value, so no text from the news can end it early.
- `settings` prints only the variables that are set, so a default of the engine stays a default.
- When the last story's news can't be read, or the story was picked by a person, the error is the command's own and its exit code is 2, as before. The day's next stories take over only in between.
- The model's and the news' words are shown as they were written, through `episode.said`: they can't add a heading, a comment or a mention to the page.

## Phase 2: The workflow

Status: built. Files changed: `.github/workflows/vdlc-github-show.yml`, `.github/actions/prepare/action.yml`, `.github/actions/say-why/action.yml`, `.github/actionlint.yaml`, requirements.in, requirements.txt, tests/actions.py, tests/test_workflow.py.

The reusable workflow with one job for each stage, its two actions, and a small stand-in for GitHub Actions that reads the workflow as it is, for this phase's tests and the next one's.

**Checks**

- `python -m pytest tests/test_workflow.py -v`: 18 passed
- `sdlc_stage.py verify --phase 2`: exit 0

**Deviations**

- Fixed after phase 2 was merged: the stand-in for Actions copied the whole repository for each job, with the pipeline's `.venv` in it, so phase 3's check took over three minutes. It now copies `.github` and `vdlc_shows`.
- `prepare` has the inputs `show`, `variables` and `tools`, and `say-why` has `stage`, `key` and `problem`: the plan had to guess them. An apt step has 60 or 120 seconds, not 300, so three tries fit in the job's limit.
- `film` and `book` wait for `voice` in every language, then each looks for its own language's voice. Languages have their full names in the jobs' names.
- A book, the day's scripts and what each stage made are passed on by name, each with an error when a file is missing.
- `report` uses neither the engine nor the two actions: it must work when they are what failed. It needs only the reasons the other jobs left.
- Files are added by name with `find`, all but WAV and MP4, for the reason in the design's facts.
- `MAIL_PORT` isn't a secret of the workflow: the design doesn't name it, neither show sets it, and the engine's default is used.
- Tried on GitHub before the plan was written, with an invented show and stand-ins for the model, the issue and the push: one run where all goes well, and one where the Chinese video and book fail and the rest goes on.

## Phase 3: The rehearsal

Status: built. Files changed: tests/stand_in.py, tests/stand_in_gh.py, tests/test_rehearsal.py.

Ten whole runs of the workflow, side by side, with its real scripts, `git` and `jq`, and stand-ins for GitHub, the model, the voice, `ffmpeg` and the mail server: a day, a pick, and each stage failing.

**Checks**

- `python -m pytest tests/test_rehearsal.py -v`: 17 passed
- `sdlc_stage.py verify --phase 3`: exit 0

**Deviations**

- What runs a job is in `tests/actions.py`, which phase 2's tests need too; `stand_in.py` is the engine with stand-ins for what it calls. The plan puts the first into `stand_in.py`.
- The rehearsal also covers a day without a story, a video that runs out of time, stories that were made already, a script that no try gets right, a wrong request, which secret reaches which step, and text that tries to run a command.

## Phase 4: Template and README

Status: built. Files changed: templates/show.yml, README.md, tests/test_template.py, tests/test_project.py.

The workflow a show copies, tested for who can start it and what it hands over, and the README's part on the daily run and how to start a show.

**Checks**

- `python -m pytest tests/test_template.py tests/test_project.py -v`: 25 passed
- `sdlc_stage.py verify --phase 4`: exit 0

**Deviations**

- The plan names another repository for the engine; the template has the real one, `ly2xxx/.vdlc-shows`.
- The conditions on who may pick stand on the show's one job, which calls the workflow. The plan has a job of its own before it.
- The template has `COMMIT` where the engine's full commit goes, so a copy that wasn't finished fails at once instead of running another version. The plan wants the engine's own commit there, which no file can hold about itself.
- `test_project.py` now also looks for the shows' names in the two actions.
