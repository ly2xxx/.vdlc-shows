<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-3@c64ee6f -->
## Approach
Add the approved `[aloud]` settings and read-aloud/timing helpers first, then deterministic room and cue sounds, then the `voice` command with a fake-speaker-tested recorder and `timing.json`, and finally the `film` command with a fake-ffmpeg-tested renderer, a small fixture stage, README/dependency updates, and the existing-suite checks. Each phase is independently verifiable and leaves the tested behaviour working for later phases.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| A show’s `show.toml` accepts an optional `[aloud]` table with `letters`, `said`, `capitals` and `readings`; `Show.aloud` is that table or `{}`, and anything else there is reported as a settings problem naming `aloud`. | 1, 2, 3, 4 | Phase 1 |
| `python -m vdlc_shows voice --show S --episode E` records every line into `voice/<segment>-<line>.wav`, writes `timing.json` with each line’s `speech`, `voice_file` and `parts`, replaces an earlier recording first, reads a line’s `say` when given, and ends with exit code 2 and one line on a `ValueError` or `OSError`. | 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34 | Phase 3 |
| `python -m vdlc_shows film --show S --episode E` writes `<prefix>-<episode>.mp4` from the timed script and the show’s stage, refuses a stage duration that does not match the sound, and leaves an earlier video untouched and no half video after a failure. | 38, 39, 40, 41, 42, 43, 44, 45 | Phase 4 |
| Written lines are read through the approved `aloud` rules for money, score dashes, figures and Chinese readings while captions keep the script’s words, and every word of `timing.BEATS` has a deterministic room or cue sound. | 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 35, 36, 37 | Phase 1, Phase 2, Phase 3 |
| The voice and film tests run offline with a made-up speaker and a small script in place of ffmpeg; one real-ffmpeg film test is skipped without it, and `tests.yml` installs ffmpeg. | 46, 47, 48 | Phase 3, Phase 4; `tests.yml` already installs ffmpeg and is checked in Phase 4 |
| The existing tests still pass. | 49, 50, 51, 52 | Phase 1 for 50, Phase 4 for 51 and 52, every phase for 49 |

## Phase 1: Words read aloud and timing helpers

<!-- phase: 1 -->
<!-- targets: vdlc_shows/aloud.py, vdlc_shows/settings.py, vdlc_shows/timing.py, requirements.in, requirements.txt, tests/fixtures/show/show.toml, tests/test_aloud.py, tests/test_settings.py, tests/test_timing.py -->
<!-- frozen: vdlc_shows/__main__.py, vdlc_shows/check.py, vdlc_shows/llm.py, vdlc_shows/mail.py, vdlc_shows/numbers.py, vdlc_shows/report.py, vdlc_shows/scripts.py, vdlc_shows/topics.py, vdlc_shows/write.py, tests/conftest.py, tests/fixtures/show/stage.py, tests/test_check.py, tests/test_llm.py, tests/test_mail.py, tests/test_numbers.py, tests/test_project.py, tests/test_report.py, tests/test_scripts.py, tests/test_topics.py, tests/test_write.py, .github/workflows/tests.yml, README.md -->

**Goal:** Settings expose `Show.aloud`, timing exposes the approved constants/tokenizer/timing-copy helper, and read-aloud rules pass the money, score, letter, `said`, capitals, and pinyin examples.

**Changes:**
- `vdlc_shows/settings.py`: add `self.aloud: dict` to `Show`, set from `data.get("aloud", {})`. In `_problems(data: dict) -> list[str]`, when `aloud` is present: it must be a dict with only `letters`, `said`, `capitals`, `readings`; `letters` and `capitals` must be lists of strings; `said` and `readings` must be dicts of string to string. Every invalid or unknown entry appends a problem string containing `aloud`.
- `vdlc_shows/timing.py`: add `LEAD = 1.4`, `WALK_OFF = 1.6`, `END_CARD = 3.0`, `FPS = 24`. Add `tokens(text: str) -> list[str]`: if text has Han characters, return `re.findall(r"[A-Za-z0-9]+|[\u3400-\u9fff]|[^\w\s]", text)`; otherwise return `text.split()`. Add `apply_timing(folder: Path, script: dict) -> bool`: if `folder / "timing.json"` is absent return `False`; flatten `script["segments"][*]["lines"]`, compare length to `data["lines"]`, raise `ValueError` on mismatch, else copy `speech`, `voice_file`, `parts` from each timing line into the matching script line and return `True`.
- `vdlc_shows/aloud.py` new file with `sentences(text: str) -> list[str]`, `pause(sentence: str) -> float`, `speed(line: dict) -> float`, `speakable(text: str, words: dict) -> str`, `figures(text: str) -> str`, `pinyin(text: str, readings: dict) -> str`, `mandarin(tokenizer: object, words: dict) -> Callable[[str], object]`. Implement `speakable` in this order: `$80`-style money to `80 dollars`; exactly two numeric parts joined by `–` or `-` to `N to M`; leave three-or-more numeric dash runs such as `4-4-2` unchanged; replace remaining `–`/`-` with `", "` as the breath; read letters listed in `words["letters"]` with `A` → `eigh` and keep a plural `s` for `As`; apply `words["said"]` word replacements; when `"capitals"` is present, lower-case all-capital words. `pinyin` uses longest keys from `readings` and returns space-separated pinyin syllables. `mandarin` returns a callable that calls `pinyin` then `tokenizer.phonemize(..., "zh")`.
- `requirements.in`: keep `markdown`; add `numpy`, `scipy`, `soundfile`, `pillow`, `kokoro-onnx`, `misaki[zh]`.
- `requirements.txt`: add exactly `addict==2.4.0`, `attrs==26.1.0`, `cffi==2.1.1`, `cloudpickle==3.1.3`, `cn2an==0.5.24`, `dlinfo==2.0.0`, `espeakng-loader==0.2.4`, `flatbuffers==26.12.11`, `jieba==0.42.1`, `joblib==1.6.0`, `kokoro-onnx==0.6.1`, `misaki==0.9.4`, `numpy==2.5.5`, `onnxruntime==1.32.0`, `ordered-set==4.1.0`, `packaging==26.4`, `phonemizer==3.6.0`, `pillow==13.0.0`, `proces==0.1.7`, `protobuf==7.37.1`, `pycparser==3.12`, `pypinyin==0.56.0`, `pypinyin-dict==0.9.0`, `regex==2026.12.19`, `scipy==1.18.1`, `soundfile==0.14.0`, `typing-extensions==4.16.0`; keep `markdown==3.11.4`.
- `tests/fixtures/show/show.toml`: add:
  ```toml
  [aloud]
  letters = ["A"]
  said = { tea = "tee" }
  capitals = []
  readings = { "茶" = "cha2" }
  ```

**Definition of done:**
- [ ] `tests/test_aloud.py`, `test_money_is_read_as_dollars`: proves spec 11; `assert aloud.speakable("$80", {}) == "80 dollars"`.
- [ ] `tests/test_aloud.py`, `test_two_part_score_is_read_as_to`: proves spec 12; assert `aloud.speakable("2–1", {}) == "2 to 1"` and the hyphen form too.
- [ ] `tests/test_aloud.py`, `test_three_part_score_stays`: proves spec 13; assert `aloud.speakable("4-4-2", {}) == "4-4-2"`.
- [ ] `tests/test_aloud.py`, `test_other_dash_is_a_breath`: proves spec 14; assert `aloud.speakable("well–known", {}) == "well, known"` and `" to " not in` the result.
- [ ] `tests/test_aloud.py`, `test_letter_names_keep_a_plural_s`: proves spec 15; assert `A` → `eigh` and `As` → `eighs` with `{"letters": ["A"]}`.
- [ ] `tests/test_aloud.py`, `test_said_table_changes_a_word`: proves spec 16; assert `tea` → `tee` with `{"said": {"tea": "tee"}}`.
- [ ] `tests/test_aloud.py`, `test_capitals_are_read_in_small_letters`: proves spec 17; assert `LOUD` → `loud` with `{"capitals": []}`.
- [ ] `tests/test_aloud.py`, `test_pinyin_uses_the_readings_table`: proves spec 18; assert `aloud.pinyin("你好", {"你": "ni3", "好": "hao3"}) == "ni3 hao3"`.
- [ ] `tests/test_settings.py`, `test_aloud_is_optional_and_empty`: proves spec 1; remove the fixture `[aloud]` text, `settings.load(folder).aloud == {}`.
- [ ] `tests/test_settings.py`, `test_aloud_reads_the_approved_entries`: proves spec 2; load the fixture and assert the four keys and values are present.
- [ ] `tests/test_settings.py`, `test_aloud_unknown_entry_is_a_problem`: proves spec 3; replace `[aloud]` with `other = "x"`, `pytest.raises(settings.SettingsError)` and assert any `aloud` in `error.value.problems`.
- [ ] `tests/test_settings.py`, `test_aloud_bad_shape_is_a_problem`: proves spec 4; replace `[aloud]` with `letters = "A"`, assert `SettingsError` and an `aloud` problem.
- [ ] `tests/test_timing.py`, `test_constants`: proves spec 5; assert `(timing.LEAD, timing.WALK_OFF, timing.END_CARD, timing.FPS) == (1.4, 1.6, 3.0, 24)`.
- [ ] `tests/test_timing.py`, `test_tokens_english`: proves spec 6; assert `timing.tokens("Pip pours tea.") == ["Pip", "pours", "tea."]`.
- [ ] `tests/test_timing.py`, `test_tokens_chinese`: proves spec 7; assert `timing.tokens("你好，A12!") == ["你", "好", "，", "A12", "!"]`.
- [ ] `tests/test_timing.py`, `test_apply_timing_copies_lines`: proves spec 8; write a `timing.json` in `tmp_path`, call `timing.apply_timing`, assert `True` and copied fields. `tmp_path` cleans itself; no threads or servers.
- [ ] `tests/test_timing.py`, `test_apply_timing_without_file_is_false`: proves spec 9; assert `False` and the script line unchanged.
- [ ] `tests/test_timing.py`, `test_apply_timing_line_count_mismatch_raises`: proves spec 10; `pytest.raises(ValueError)`.

**Verify:**
```bash
python -m pytest tests/test_aloud.py tests/test_settings.py tests/test_timing.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Deterministic room and cue sounds

<!-- phase: 2 -->
<!-- targets: vdlc_shows/sfx.py, tests/test_sfx.py -->
<!-- frozen: vdlc_shows/aloud.py, vdlc_shows/settings.py, vdlc_shows/timing.py, requirements.in, requirements.txt, tests/fixtures/show/show.toml, tests/test_aloud.py, tests/test_settings.py, tests/test_timing.py, tests/test_check.py, tests/test_llm.py, tests/test_mail.py, tests/test_numbers.py, tests/test_project.py, tests/test_report.py, tests/test_scripts.py, tests/test_topics.py, tests/test_write.py -->

**Goal:** Every word in `timing.BEATS` produces the same non-empty cue array on repeated calls, while empty or unknown beats produce `None`.

**Changes:**
- `vdlc_shows/sfx.py` new file: `RATE = 24000`; `room_tone(samples: int) -> np.ndarray` returns deterministic low-level noise of exactly `samples` float32 samples; `applause(seconds: float) -> np.ndarray` and `cheer(seconds: float) -> np.ndarray` return deterministic float32 arrays of `round(seconds * RATE)` samples; `cue(beat: str, seconds: float) -> np.ndarray | None` returns `None` for empty beat, beat not in `timing.BEATS`, or `seconds <= 0`; otherwise returns a non-empty deterministic float32 array of `max(1, round(seconds * RATE))` samples, seeded only from `beat`. Use `hashlib.sha256(beat.encode()).digest()` for the seed so equal calls are exactly equal. Keep all absolute values within `[-0.7, 0.7]`.
- `tests/test_sfx.py` imports `numpy`, `vdlc_shows.sfx`, and `vdlc_shows.timing`.

**Definition of done:**
- [ ] `tests/test_sfx.py`, `test_rate`: proves spec 37; assert `sfx.RATE == 24000`.
- [ ] `tests/test_sfx.py`, `test_every_beat_has_a_deterministic_cue`: proves spec 35; for every `beat in timing.BEATS`, call `sfx.cue(beat, 0.25)` twice, assert both non-empty and equal with `np.testing.assert_array_equal`.
- [ ] `tests/test_sfx.py`, `test_empty_and_unknown_beats_are_none`: proves spec 36; assert `sfx.cue("", 0.25) is None` and `sfx.cue("not-a-beat", 0.25) is None`.
- [ ] `tests/test_sfx.py`, `test_cue_length_and_peak`: asserts `len(sfx.cue(beat, 0.25)) == round(0.25 * sfx.RATE)` and `np.max(np.abs(cue)) <= 0.7`. No background threads, servers, or files are created.

**Verify:**
```bash
python -m pytest tests/test_sfx.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: The recording command

<!-- phase: 3 -->
<!-- targets: vdlc_shows/voice.py, vdlc_shows/__main__.py, tests/conftest.py, tests/test_voice.py -->
<!-- frozen: vdlc_shows/aloud.py, vdlc_shows/settings.py, vdlc_shows/timing.py, vdlc_shows/sfx.py, vdlc_shows/check.py, vdlc_shows/llm.py, vdlc_shows/mail.py, vdlc_shows/numbers.py, vdlc_shows/report.py, vdlc_shows/scripts.py, vdlc_shows/topics.py, vdlc_shows/write.py, tests/fixtures/show/show.toml, tests/test_aloud.py, tests/test_sfx.py, tests/test_settings.py, tests/test_timing.py, tests/test_check.py, tests/test_llm.py, tests/test_mail.py, tests/test_numbers.py, tests/test_project.py, tests/test_report.py, tests/test_scripts.py, tests/test_topics.py, tests/test_write.py -->

**Goal:** `voice.record` writes one WAV per script line and a matching `timing.json`, uses `say` when present, removes the earlier recording first, and the `voice` command turns `ValueError`/`OSError` into exit code 2 and one printed line.

**Changes:**
- `vdlc_shows/voice.py` new file:
  - `FILES = {"kokoro-v1.0.onnx": ("https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx", "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5"), "voices-v1.0.bin": ("https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin", "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d")}`.
  - `models() -> Path`: return `Path(os.environ["VDLC_SHOWS_MODELS"])` when set, else `Path.home() / ".cache/vdlc-shows/kokoro"`; for each known file that exists with a bad SHA-256, call `_fetch(url, path)`, check again, and on another bad hash `path.unlink(missing_ok=True)` and raise `OSError`.
  - `_fetch(url: str, path: Path) -> None`: download to `path.with_suffix(path.suffix + ".part")`, then `os.replace`.
  - `_sha256(path: Path) -> str`: hex SHA-256 of the file bytes.
  - `_download_models(folder: Path) -> None`: fetch missing or bad model files; used by the default speaker.
  - `_speaker(show: settings.Show, language: str) -> Callable[[str, float], tuple[object, int]]`: import `kokoro_onnx.Kokoro` inside this function, call `_download_models(models())`, use `show.voice(language)`, `lang = "en-gb"` when the voice name starts with `b` else `"en-us"`; for `zh`, use `aloud.mandarin(kokoro.tokenizer, show.aloud)` and `is_phonemes=True`.
  - `record(show: settings.Show, folder: Path, speak: Callable[[str, float], tuple[object, int]] | None = None) -> Path`: load `folder / "script.json"` as JSON, raising `OSError` if absent; remove `folder / "voice"` and `folder / "timing.json"` before writing; create `folder / "voice"`; iterate segments then lines one-based; for each line use `line["text"]` unless `line.get("say")` is present; `aloud.sentences(say)` must have the same length as `aloud.sentences(text)` or raise `ValueError`; call `speak(sentence, aloud.speed(line))` per sentence, concatenate samples with `aloud.pause(sentence)` silence between sentences, require one positive integer sample rate, write `voice/<segment:02d>-<line:02d>.wav` with `soundfile.write(..., subtype="PCM_16")`, and build one part per written sentence with keys `words` (`len(timing.tokens(written_sentence))`), `start`, `end` rounded to 3 decimals. Each timing line is `{"speech": round(total_seconds, 3), "voice_file": "voice/<ss>-<ll>.wav", "parts": [...]}`. Write `timing.json` as `{"voice": show.voice(script.get("lang", show.languages[0])), "lines": [...]}` and return its `Path`. A script with no lines writes `{"voice": ..., "lines": []}` and returns normally.
- `vdlc_shows/__main__.py`: add `_voice(args: argparse.Namespace) -> int`; load `settings.load(args.show)`, call `voice.record(show, Path(args.episode))`, print exactly `" ".join(str(error).split())` and return `2` on `(ValueError, OSError)`, else return `0`. In `main`, register `command("voice", _voice, "Record the episode's voice and timing.json.")` and add required `--episode` with `type=Path`.
- `tests/conftest.py`: add `"VDLC_SHOWS_MODELS"` to `VARIABLES`.
- `tests/test_voice.py`: helper `script_with(lines: list[dict], lang: str = "en") -> dict` and `fake_speaker(calls: list[tuple[str, float]], seconds: float = 0.5, rate: int = 24000) -> Callable` returning `(np.full(int(seconds * rate), 0.1, dtype=np.float32), rate)`.

**Definition of done:**
- [ ] `tests/test_voice.py`, `test_voice_records_every_line_and_writes_timing`: proves specs 20, 21, 22, 23, 24, 28; create a two-line script in `folder / "episodes" / "01"`, pass a fake speaker to `voice.record`, assert WAVs `voice/01-01.wav` and `voice/01-02.wav` exist, `timing.json` has `voice` and `lines`, each line has `speech`, `voice_file`, `parts`, each part has `words`, `start`, `end`, and `words == len(timing.tokens(original_sentence))`.
- [ ] `tests/test_voice.py`, `test_voice_uses_say_when_present`: proves spec 26; line text `Hello. Goodbye.` with `say` `Hi. Bye.` makes the fake speaker receive `Hi.` and `Bye.`.
- [ ] `tests/test_voice.py`, `test_voice_replaces_earlier_recording`: proves spec 25; pre-create `voice/99-99.wav` and `timing.json`, run `voice.record`, assert old WAV is gone and new files exist.
- [ ] `tests/test_voice.py`, `test_voice_rejects_say_with_different_sentence_count`: proves spec 27; `pytest.raises(ValueError)` when `say` has one sentence and `text` has two.
- [ ] `tests/test_voice.py`, `test_voice_command_exits_two_on_say_mismatch`: proves spec 27 at the command; monkeypatch `voice._speaker` to return the fake, call `main(["voice", "--show", str(folder), "--episode", str(episode)])`, assert code `2` and exactly one stdout line.
- [ ] `tests/test_voice.py`, `test_voice_empty_script_writes_empty_timing`: proves spec 29; `main` exits `0`, `timing.json["lines"] == []`.
- [ ] `tests/test_voice.py`, `test_voice_command_missing_script_exits_two`: proves spec 30; no `script.json`, assert code `2` and one stdout line.
- [ ] `tests/test_voice.py`, `test_voice_command_error_exits_two`: proves spec 31; monkeypatch `voice.record` to raise `OSError("boom")`, assert code `2` and one stdout line.
- [ ] `tests/test_voice.py`, `test_models_env_and_default`: proves specs 32 and 33; set `VDLC_SHOWS_MODELS` and assert `voice.models() == tmp_path`; then monkeypatch `voice.Path.home` to `tmp_path` and assert the default path.
- [ ] `tests/test_voice.py`, `test_models_refetches_wrong_hash_and_deletes`: proves spec 34; create `kokoro-v1.0.onnx` with wrong bytes, monkeypatch `voice._fetch` to write wrong bytes again, assert `OSError` and the file is deleted. `tmp_path` cleans all files; no network, threads, or servers.

**Verify:**
```bash
python -m pytest tests/test_voice.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: The film command and public documentation

<!-- phase: 4 -->
<!-- targets: vdlc_shows/film.py, vdlc_shows/__main__.py, tests/fixtures/show/stage.py, tests/test_film.py, README.md, tests/test_project.py -->
<!-- frozen: vdlc_shows/aloud.py, vdlc_shows/settings.py, vdlc_shows/timing.py, vdlc_shows/sfx.py, vdlc_shows/voice.py, vdlc_shows/check.py, vdlc_shows/llm.py, vdlc_shows/mail.py, vdlc_shows/numbers.py, vdlc_shows/report.py, vdlc_shows/scripts.py, vdlc_shows/topics.py, vdlc_shows/write.py, tests/conftest.py, tests/fixtures/show/show.toml, tests/test_aloud.py, tests/test_sfx.py, tests/test_voice.py, tests/test_settings.py, tests/test_timing.py, tests/test_check.py, tests/test_llm.py, tests/test_mail.py, tests/test_numbers.py, tests/test_report.py, tests/test_scripts.py, tests/test_topics.py, tests/test_write.py, requirements.in, requirements.txt, .github/workflows/tests.yml -->

**Goal:** `film.make` renders `<prefix>-<episode>.mp4` from the timed script, refuses a duration mismatch without touching an earlier file, emits H.264 crf 22/AAC at the first frame size, and the README/project checks name the new commands and `[aloud]`.

**Changes:**
- `vdlc_shows/film.py` new file:
  - `FFMPEG = "ffmpeg"` module constant so tests can replace it.
  - `mix(folder: Path, script: dict) -> tuple[np.ndarray, list[bool]]`: call `timing.timeline(script)` and `timing.length(script)`; allocate float32 sound of `max(1, round(timing.length(script) * sfx.RATE))` samples; zip timeline entries with flattened script lines; read each `folder / line["voice_file"]` with `soundfile.read(..., dtype="float32")`, require `rate == sfx.RATE`, add at `round(entry["start"] * sfx.RATE)`; for each line whose `beat` is in `timing.BEATS`, add `sfx.cue(beat, timing.beat_seconds(beat))`; add `sfx.room_tone(count) * 0.01`; scale down if `max(abs(sound)) > 0.7`; build `mouth` with one `bool` per `round(timing.length(script) * timing.FPS)`, true when the frame time is inside any timed line interval; return `(sound, mouth)`.
  - `render(stage: object, sound: object, frames: int, out: Path) -> None`: take `width, height = stage.frame(0).size`; write `sound` to a temporary WAV beside `out`; run `subprocess.Popen([FFMPEG, "-y", "-loglevel", "error", "-i", temp_wav, "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(timing.FPS), "-i", "-", "-map", "1:v:0", "-map", "0:a:0", "-c:v", "libx264", "-crf", "22", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", temp_out], stdin=PIPE)`; write each `stage.frame(i / timing.FPS).convert("RGB").tobytes()` to stdin; on non-zero exit raise `OSError` with ffmpeg stderr; only then `os.replace(temp_out, out)`. In `finally`, remove temp WAV/temp MP4 and kill a still-running process.
  - `make(show: settings.Show, folder: Path) -> Path`: load `script.json` (`OSError` if absent), call `timing.apply_timing(folder, script)` and raise `ValueError` when it returns `False`; call `mix`, build `show.module("stage").Show(script)`, compare `float(stage.duration)` with `len(sound) / sfx.RATE` using `> 0.001` mismatch and raise `ValueError`; set `stage.mouth = mouth`; set `frames = round(float(stage.duration) * timing.FPS)`; set `out = folder / f"{show.prefix}-{folder.name}.mp4"`; call `render`; return `out`.
- `vdlc_shows/__main__.py`: add `_film(args: argparse.Namespace) -> int`; load settings, call `film.make(show, Path(args.episode))`, print one line and return `2` on `(ValueError, OSError)`, else return `0`. In `main`, register `command("film", _film, "Render the episode's film.")` and add required `--episode` with `type=Path`.
- `tests/fixtures/show/stage.py`: use `PIL.Image` and `PIL.ImageDraw`; `Show.__init__` keeps `self.script`, adds `self.mouth = []`; `duration` returns `timing.length(self.script)`; `frame(t)` returns a `64x36` RGB image with a closed or open mouth based on `self.mouth[int(float(t) * timing.FPS)]`; `stills()` stays as before (`return []`); `host_sheet()` unchanged.
- `README.md`: under Commands add `voice --show ... --episode ...` and `film --show ... --episode ...`, and under show settings add an `[aloud]` example with `letters`, `said`, `capitals`, `readings`.
- `tests/test_project.py`: extend `test_the_readme_names_every_command_setting_and_file` expected names with `voice`, `film`, `aloud`, `letters`, `said`, `capitals`, `readings`; add `test_the_tests_workflow_installs_ffmpeg` reading `.github/workflows/tests.yml` and asserting `"ffmpeg"` in it.

**Definition of done:**
- [ ] `tests/test_film.py`, `test_film_command_writes_named_mp4`: proves spec 38; monkeypatch `film.FFMPEG` to a fake Python script that records argv and writes `b"fake mp4"` to the last argument; call `main(["film", "--show", str(folder), "--episode", str(episode)])`; assert code `0`, file exists, and file name is `<prefix>-<episode.name>.mp4`.
- [ ] `tests/test_film.py`, `test_make_uses_timed_script`: proves spec 39; use a fake `show.module("stage")` whose `Show.__init__` stores the received script, monkeypatch `film.render` to create the output, and assert the captured line has `speech`, `voice_file`, `parts` from `timing.json`.
- [ ] `tests/test_film.py`, `test_film_command_duration_mismatch_exits_two`: proves spec 40; monkeypatch `film.make` to raise `ValueError("stage duration does not match the sound")`, call `main`, assert code `2`, exactly one stdout line, and no output file created.
- [ ] `tests/test_film.py`, `test_film_failure_leaves_earlier_video`: proves spec 41; create earlier `<prefix>-<episode.name>.mp4` with `b"old"`, use a fake ffmpeg that writes partial bytes then exits `1`, call `film.make` inside `pytest.raises(OSError)`, assert earlier bytes are byte-for-byte unchanged and no `*.part`/`*.mp4.part`/temporary WAV remains.
- [ ] `tests/test_film.py`, `test_render_asks_for_h264_aac_and_first_frame_size`: proves spec 42; fake stage frame is `64x36`, fake ffmpeg records argv, assert argv contains `libx264`, `-crf`, `22`, `aac`, and `64x36`; fake script drains stdin and writes output.
- [ ] `tests/test_film.py`, `test_mix_keeps_peak_and_mouth_length`: proves specs 43 and 44; create a timed script and a short WAV, call `film.mix`, assert `np.max(np.abs(sound)) <= 0.7`, `len(mouth) == round(timing.length(script) * timing.FPS)`, and every item in `mouth` is a `bool`.
- [ ] `tests/test_film.py`, `test_real_ffmpeg_film_is_skipped_without_ffmpeg`: proves spec 47; `if shutil.which("ffmpeg") is None: pytest.skip(...)`; otherwise call `film.render` with a 64x36 one-frame stage and a short sound, assert the MP4 exists. No server or network.
- [ ] `tests/test_film.py`, `test_film_command_error_exits_two`: proves spec 45; monkeypatch `film.make` to raise `OSError("boom")`, assert `main` returns `2` and prints exactly one line.
- [ ] `tests/test_project.py`, `test_the_tests_workflow_installs_ffmpeg`: proves spec 48 against the already-present workflow; no workflow edit is needed.
- [ ] `tests/test_project.py`, `test_the_readme_names_every_command_setting_and_file`: proves spec 51; README contains the new command and `[aloud]` names.
- [ ] `tests/test_project.py`, `test_the_engine_names_no_show`: proves spec 52; it already searches engine source and must still pass.

**Verify:**
```bash
python -m pytest tests/test_film.py tests/test_project.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Settings validation could reject a show whose `[aloud]` uses a malformed nested value; Phase 1’s `test_aloud_*` tests catch the exact problem text and accepted shapes.
- Tokenisation and `apply_timing` may disagree with existing `timeline`/`length`; Phase 1’s `test_timing.py` and Phase 4’s film tests catch ordering and line-count failures.
- `sfx.cue` could be nondeterministic or empty for a beat; Phase 2’s per-beat equality and non-empty checks catch it.
- The default Kokoro path could accidentally run in offline tests; Phase 3 keeps `Kokoro` import and download inside `_speaker`/`_download_models`, and tests inject a fake speaker.
- Fake ffmpeg tests may miss the real command shape or leave temp files; Phase 4 checks argv, H.264/AAC markers, first-frame size, earlier-file preservation, and temp cleanup, with one real-ffmpeg test skipped when absent.
- The fixture stage changing from duration `0` to `timing.length` could affect existing tests; Phase 4’s `test_project.py` and final full suite catch regressions.

## Open questions
- The approved design gives natural but not full types for `aloud.sentences`, `pause`, `speed`, `figures`, `mandarin`, `sfx.applause`, `sfx.cheer`, `sfx.room_tone`, `film.mix` and `film.render`; this plan uses the natural signatures stated above and treats `figures` as a `str -> str` normaliser that the explicit rules do not depend on beyond being present.
- Film assumes the stage accepts a writable `mouth` attribute; the fixture stage in Phase 4 reads it in `frame(t)`.
- Film assumes `timing.json` is required; `film.make` raises `ValueError` when `timing.apply_timing` returns `False`, so the command exits `2` with one line.
- The breath marker is assumed to be `", "` for a non-score dash, never `to`; `4-4-2` is protected from dash replacement.
- `timing.json["voice"]` is assumed to be the voice name string used for the recording.
- `sfx.room_tone` is assumed to take an integer sample count; `applause` and `cheer` take seconds.
- `models()` is assumed to re-fetch an existing file whose SHA-256 is wrong, while missing files are fetched by the default speaker through `_download_models`; this keeps the `models()` path tests offline.
- `aloud.mandarin` is assumed to call `tokenizer.phonemize(pinyin(...), "zh")`; the real Kokoro tokenizer language name for Chinese is not given in the approved facts.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/003-vdlc-shows-piece-3-voice-sound/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/003-vdlc-shows-piece-3-voice-sound`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

