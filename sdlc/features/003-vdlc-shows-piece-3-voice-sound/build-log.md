# Build log

## Phase 1: Words read aloud and timing helpers

Status: built. Files changed: vdlc_shows/aloud.py, vdlc_shows/settings.py, vdlc_shows/timing.py, requirements.in, requirements.txt, tests/fixtures/show/show.toml, tests/test_aloud.py, tests/test_settings.py, tests/test_timing.py.

`aloud` turns a written line into what the voice says, in English and in Mandarin, with the show's own words from `[aloud]` in `show.toml`. `timing` gets the times of a whole video, the pieces a caption lights up, and the recorded times.

**Checks**

- `python -m pytest tests/test_aloud.py tests/test_settings.py tests/test_timing.py -v`: 79 passed
- `sdlc_stage.py verify --phase 1`: exit 0

**Deviations**

- The code is the two shows' own, put together. All 165 committed lines are read in the same words as in the shows.
- `tokens` keeps punctuation with its character, as the design says and both shows' captions need. The plan makes each sign a piece of its own.
- A dash without spaces between two names (`Patriots–Chiefs`) is a short gap, as in the shows, and a hyphen inside a word stays. Only a dash with spaces, or a long one, is a breath. The plan makes every dash a breath, so `Wi-Fi` too.
- `pinyin` gives a list of syllables for each word, with the tones as they are spoken (老板, 一次, 不错), and takes the words that aren't in `readings` from the dictionary. The plan returns one text made from `readings` alone.
- `mandarin` makes the sounds with misaki. The model's tokenizer reads only the Latin letters between the characters, as English; it has no Chinese.
- A reading needs one syllable with its tone for each character, or it is a settings problem. A wrong one would stop the recording.
- A closing quote after a full stop ends a sentence, so the voice breathes there. One of the shows went straight on; two committed lines change.

## Phase 2: The room's sounds

Status: built. Files changed: vdlc_shows/sfx.py, tests/test_sfx.py.

Every beat of a script has its sound, made from noise and oscillators: the laughs, claps and groans of both shows, and the stings that only one of them had.

**Checks**

- `python -m pytest tests/test_sfx.py -v`: 24 passed
- `sdlc_stage.py verify --phase 2`: exit 0

**Deviations**

- The sounds are the shows' own: all 27 that the engine shares with them come out the same. The plan describes seeded noise of a given length instead.
- A beat is found by its word, such as the `laugh` in `big laugh`, as in the shows and in `scripts.check`. A laugh or a trombone has its own length, not exactly the seconds asked for.

## Phase 3: The recording command

Status: built. Files changed: vdlc_shows/voice.py, vdlc_shows/__main__.py, tests/conftest.py, tests/test_voice.py.

`voice` says every line of an episode's script into a WAV file, sentence by sentence with a breath between them, and writes how long each one takes to `timing.json`.

**Checks**

- `python -m pytest tests/test_voice.py -v`: 14 passed
- `sdlc_stage.py verify --phase 3`: exit 0

**Deviations**

- `speak` gets the written sentence and turns it into words or sounds itself, as the design says. The spec's behaviour 19 and the plan's tests have the made-up speaker hear `80 dollars`; a test with a stand-in for Kokoro shows that the model does.
- `models()` also fetches a file that is missing, as in the shows, so there is one place that makes the folder right. The plan has a second function for it.
- Neither command catches errors itself: `main` ends every command with 2 and one line on standard error, `error: ...`. The plan prints it on standard output.
- A voice that the model doesn't have, and a script in a language that the show doesn't have, are named in the error.
- The silence around each sentence is cut to a moment, as in the shows.

## Phase 4: The film command and the README

Status: built. Files changed: vdlc_shows/film.py, vdlc_shows/__main__.py, tests/fixtures/show/stage.py, tests/test_film.py, README.md, tests/test_project.py.

`film` makes the episode's video from the show's own stage: the voice on each line, the room on each beat, applause at both ends, and a mouth that opens with the voice.

**Checks**

- `python -m pytest tests/test_film.py tests/test_project.py -v`: 19 passed
- `sdlc_stage.py verify --phase 4`: exit 0

**Deviations**

- The sound starts with the walk-on and ends with the end card (`LEAD`, `WALK_OFF`, `END_CARD`), as the design's timing says. The plan films only the lines.
- The mouth follows how loud the voice is, frame by frame, as in the shows. The plan opens it for the whole line.
- The level is raised to about -15 LUFS and rounded off below 0.7, as the design says. The plan only turns down what is too loud. Three real episodes came out at -15.6, -15.4 and -13.8 LUFS.
- A sound may be up to a tenth of a second from the stage's `duration`, because a video has whole frames.
- The stand-in for ffmpeg is a small script on `PATH`, so there is no constant only for the tests.
- Every frame must be RGB and as large as the first, or the error names the frame.
- For a real recorded episode, the sound and the mouth are the same as that show's own code makes.
