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
