<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-3@354ff17 -->
## Summary
This change adds engine commands that record a show’s script as timed speech and render the timed episode as the show’s video. Producers get publishable audio, captions timing and video without manually syncing them, while show-specific pronunciation and sounds stay in the show folder.

## Behaviour
1. Given a show folder whose `show.toml` has no `[aloud]` table, when `settings.load(folder)` returns, then `show.aloud == {}`.
2. Given a show folder whose `show.toml` has an `[aloud]` table with any of `letters`, `said`, `capitals` and `readings`, when `settings.load(folder)` returns, then `show.aloud` is a dict containing the entries that were present.
3. Given `show.toml` has an `[aloud]` entry other than `letters`, `said`, `capitals` or `readings`, when `settings.load(folder)` is called, then it raises `SettingsError` and `SettingsError.problems` contains a problem whose text names `aloud`.
4. Given `show.toml` has an `[aloud]` value whose shape is not the approved list, table, list or table, when `settings.load(folder)` is called, then it raises `SettingsError` and `SettingsError.problems` contains a problem whose text names `aloud`.
5. Given `vdlc_shows/timing.py` is imported, when its constants are read, then `LEAD == 1.4`, `WALK_OFF == 1.6`, `END_CARD == 3.0` and `FPS == 24`.
6. Given English text, when `timing.tokens(text)` is called, then it returns a list of the text’s word tokens in order.
7. Given Chinese text containing Han characters, punctuation and a run of Latin letters or digits, when `timing.tokens(text)` is called, then it returns each Han character, each punctuation character and each run of Latin letters or digits as separate tokens in order.
8. Given an episode folder with `timing.json` and a script with the same number of lines, when `timing.apply_timing(folder, script)` is called, then it copies each line’s `speech`, `voice_file` and `parts` into the matching script line and returns `True`.
9. Given an episode folder without `timing.json`, when `timing.apply_timing(folder, script)` is called, then it returns `False` and leaves the script lines unchanged.
10. Given `timing.json` has a different number of lines from the script, when `timing.apply_timing(folder, script)` is called, then it raises `ValueError`.
11. Given the written text `$80`, when `aloud.speakable("$80", words)` is called, then it returns `80 dollars`.
12. Given the written score `2–1` or `2-1`, when `aloud.speakable(text, words)` is called, then it returns `2 to 1`.
13. Given the written score `4-4-2`, when `aloud.speakable(text, words)` is called, then the `4-4-2` text stays as written.
14. Given a written line containing a non-score dash, when `aloud.speakable(text, words)` is called, then the dash is replaced by a breath rather than read as `to`.
15. Given `Show.aloud["letters"]` includes `A`, when `aloud.speakable(text, words)` reads `A` or `As`, then the letter is read as `eigh` and a plural `s` is kept.
16. Given `Show.aloud["said"]` maps a written word to another spelling, when `aloud.speakable(text, words)` reads that word, then it returns the mapped spelling.
17. Given `Show.aloud` has `capitals` present, when `aloud.speakable(text, words)` reads an all-capitals word, then it reads that word in small letters.
18. Given Chinese text and a `readings` table, when `aloud.pinyin(text, readings)` is called, then each Chinese character with a reading is returned as its one-syllable pinyin with tone.
19. Given a line whose written text is `$80`, when the voice command records with a fake speaker, then the fake speaker receives `80 dollars`, while the line’s caption timing still uses the original `$80` through `timing.tokens`.
20. Given an episode script with lines and a fake speaker, when `python -m vdlc_shows voice --show S --episode E` ends, then every line has a WAV at `voice/<segment>-<line>.wav` using two-digit one-based segment and line numbers, such as `voice/01-01.wav`.
21. Given the same successful voice run, when the episode folder is read, then `timing.json` exists beside the script.
22. Given the `timing.json` from a successful voice run, when it is read, then it has a `voice` key and a `lines` list with one entry per script line in script order.
23. Given one line entry in that `timing.json`, when it is read, then it has `speech`, a `voice_file` of the form `voice/<segment>-<line>.wav`, and `parts`; each part has `words`, `start` and `end`, with seconds written to three decimal places.
24. Given a line’s caption tokens, when `timing.json` parts are written, then each part’s `words` is a whole number counted with `timing.tokens`.
25. Given an episode folder already has `voice/` and `timing.json`, when the voice command starts, then it removes the earlier recording before writing the new WAV files.
26. Given a line has `say` with the same number of sentences as its `text`, when the voice command runs with a fake speaker, then the fake speaker receives the `say` text for that line.
27. Given a line has `say` with a different number of sentences from its `text`, when the voice command runs, then it exits with code 2 and prints one line.
28. Given a line has no `say`, when the voice command runs with a fake speaker, then the fake speaker receives the line’s `text`.
29. Given the episode script has no lines, when the voice command runs, then it writes `timing.json` with an empty `lines` list and exits 0.
30. Given the episode’s `script.json` is missing, when the voice command runs, then it exits with code 2 and prints one line.
31. Given `voice.record` raises `ValueError` or `OSError`, when the voice command runs, then it exits with code 2 and prints exactly one line.
32. Given `VDLC_SHOWS_MODELS` is set, when `voice.models()` is called, then it returns that folder as a `Path`.
33. Given `VDLC_SHOWS_MODELS` is not set, when `voice.models()` is called, then it returns `Path.home() / ".cache/vdlc-shows/kokoro"`.
34. Given a model file whose SHA-256 does not match the approved hash, when `voice.models()` fetches it again and the fetched file still has the wrong SHA-256, then it deletes the file and raises `OSError`.
35. Given every beat in `timing.BEATS` and a positive number of seconds, when `sfx.cue(beat, seconds)` is called twice, then both calls return equal non-empty arrays.
36. Given an empty beat or a beat not in `timing.BEATS`, when `sfx.cue(beat, seconds)` is called, then it returns `None`.
37. Given `vdlc_shows/sfx.py` is imported, when `RATE` is read, then it is `24000`.
38. Given an episode with a timed script and a stage, when `python -m vdlc_shows film --show S --episode E` ends successfully, then the path returned by `film.make` exists and its file name is `<prefix>-<episode>.mp4`.
39. Given an episode with `timing.json`, when `film.make` builds `stage.Show(script)`, then the script passed to the stage has each line’s `speech`, `voice_file` and `parts` set from `timing.json`.
40. Given `stage.Show(script).duration` is not equal to the sound length, when the film command runs, then it exits with code 2, prints one line, and creates or replaces no MP4.
41. Given an earlier `<prefix>-<episode>.mp4` exists, when rendering fails, then the earlier file is byte-for-byte unchanged and no partial output file remains.
42. Given a fake ffmpeg and a stage whose first frame is `64x36`, when the film command succeeds, then ffmpeg is asked for H.264 video with crf 22, AAC audio and the `64x36` frame size.
43. Given the mixed film sound, when its samples are inspected, then no absolute sample value exceeds `0.7`.
44. Given `film.mix` returns a mouth track, when it is inspected, then it contains one boolean per frame for the film.
45. Given `film.make` raises `ValueError` or `OSError`, when the film command runs, then it exits with code 2 and prints exactly one line.
46. Given the new voice and film tests, when pytest runs without network access, secrets or manual steps and with the fake speaker and small ffmpeg script, then they pass.
47. Given the test machine has no real ffmpeg, when pytest runs, then the one real-ffmpeg film test is skipped rather than failed.
48. Given `.github/workflows/tests.yml`, when it is read, then it installs ffmpeg before running `python -m pytest -q`.
49. Given the existing test suite, when pytest runs after this change, then it still passes.
50. Given `requirements.in` and `requirements.txt`, when they are read, then `requirements.in` names the approved new packages and `requirements.txt` pins them and the approved transitive versions.
51. Given `README.md`, when it is read, then it documents the `voice` and `film` commands and the optional `[aloud]` settings.
52. Given the engine source, when `tests/test_project.py` searches it, then no real show or fixture show name appears.

## Interfaces
- `vdlc_shows/settings.py`: `Show.aloud: dict` is a new attribute, `{}` when `show.toml` has no `[aloud]`. Extend `load(folder: Path | str) -> Show` and `_problems(data: dict) -> list[str]` so `[aloud]` accepts only `letters`, `said`, `capitals` and `readings`, and any other or malformed entry becomes a `SettingsError.problems` text naming `aloud`.
- `vdlc_shows/timing.py`: add `LEAD = 1.4`, `WALK_OFF = 1.6`, `END_CARD = 3.0`, `FPS = 24`; add `tokens(text: str) -> list` and `apply_timing(folder: Path, script: dict) -> bool`.
- `vdlc_shows/aloud.py` (new): add `sentences(text: str) -> list[str]`, `pause(sentence: str) -> float`, `speed(line: dict) -> float`, `speakable(text: str, words: dict) -> str`, `figures(text: str) -> str`, `pinyin(text: str, readings: dict) -> str`, and `mandarin(tokenizer: object, words: dict) -> Callable[[str], object]`, where the returned callable turns text into sounds.
- `vdlc_shows/sfx.py` (new): add `RATE = 24000`, `cue(beat: str, seconds: float) -> object | None` returning an array or `None`, plus `applause`, `cheer` and `room_tone(samples)`. The approved design does not give full signatures for these helpers; see Open questions.
- `vdlc_shows/voice.py` (new): add `record(show: Show, folder: Path, speak: Callable[[str, float], tuple[object, int]] | None = None) -> Path`, local/default `speak(sentence: str, pace: float) -> tuple[object, int]`, and `models() -> Path`.
- `vdlc_shows/film.py` (new): add `mix(folder: Path, script: dict) -> tuple[object, list[bool]]`, `render(stage: object, sound: object, frames: int, out: Path) -> None`, and `make(show: Show, folder: Path) -> Path`.
- `vdlc_shows/__main__.py`: add `_voice(args: argparse.Namespace) -> int` and `_film(args: argparse.Namespace) -> int`, and register the `voice` and `film` commands in `main(argv: list[str] | None = None) -> int`; each command takes required `--show` and `--episode`.
- `tests/conftest.py`: add `VDLC_SHOWS_MODELS` to `VARIABLES`.
- `tests/fixtures/show/show.toml`: add an `[aloud]` table for the invented show.
- `tests/fixtures/show/stage.py`: make `Show` a real small stage with Pillow `64x36` frames that show the mouth; keep `Show(script)`, `duration`, `frame(t)` and `stills()`, and allow the film stage to use a `mouth` attribute.
- New tests: `tests/test_aloud.py`, `tests/test_sfx.py`, `tests/test_voice.py`, `tests/test_film.py`; update `tests/test_settings.py`, `tests/test_timing.py` and `tests/test_project.py`.
- `.github/workflows/tests.yml`, `README.md`, `requirements.in`, `requirements.txt`: update as described above.

## Out of scope
- 3D hosts, new voices, posting to video sites, the films engine (`ly2xxx/.vdlc-films`), and changes to the shows themselves.
- Changes to `vdlc_shows/check.py`, `vdlc_shows/report.py`, `vdlc_shows/mail.py`, `vdlc_shows/topics.py`, `vdlc_shows/scripts.py` or `vdlc_shows/write.py`.
- Renaming or rewriting the two shows’ existing voice and video behaviour; this piece moves that behaviour into the engine.
- Any show name, host, sport, feed or joke in `vdlc_shows/`, the workflows or the templates.
- Network access, secrets or manual steps in the new tests.
- A workflow that runs the whole daily episode pipeline.

## Open questions
- The approved design gives `aloud.sentences`, `pause`, `speed`, `speakable`, `figures`, `pinyin`, `mandarin`, `sfx.applause`, `sfx.cheer`, `sfx.room_tone`, `film.mix` and `film.render` without full Python return types. This spec assumes the natural types listed under Interfaces; confirm them if the design owner has a stricter list.
- The approved design says film sets the stage’s `mouth`, but the supplied `stage.Show` facts name only `duration`, `frame(t)` and `stills()`. This spec assumes `film.make` sets a writable `mouth` attribute on the stage object, and the fixture `Show` reads it in `frame(t)`.
- The approved design does not say what film does when `timing.json` is absent. This spec assumes film requires a timed script and exits with code 2 and one line if timing is missing.
- The approved design says “another dash is a breath” without defining the breath marker. This spec assumes `aloud.speakable` replaces that dash with a pause the speaker respects, not with `to`.
- The approved design gives `timing.json` as `{"voice", "lines": ...}` without defining the `voice` value. This spec assumes `voice` is the voice name string used for the recording.
