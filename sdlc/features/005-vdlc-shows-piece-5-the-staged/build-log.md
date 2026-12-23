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
