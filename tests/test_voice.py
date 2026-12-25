"""The recording, with a made-up speaker in place of the model."""
import hashlib
import io
import json
import sys

import numpy as np
import pytest
import soundfile as sf

from vdlc_shows import aloud, settings, sfx, timing, voice
from vdlc_shows.__main__ import main


class Speaker:
    """A quarter of a second of sound a word or character, between two silences."""

    def __init__(self, rate=sfx.RATE):
        self.rate, self.heard = rate, []

    def __call__(self, text, pace):
        self.heard.append((text, pace))
        silence = np.zeros(self.rate // 2, np.float32)
        return np.concatenate([silence, np.full(self.rate // 4 * len(timing.tokens(text)), 0.3, np.float32), silence]), self.rate


SET = {"lang": "en", "segments": [{"name": "One", "lines": [{"text": "Hello there. It costs $80… a year", "mood": "happy"}, {"text": "Bye!", "mood": "deadpan"}]},
                                  {"name": "Two", "lines": [{"text": "He said “no.” I left.", "mood": "excited", "beat": "big laugh"}]}]}


@pytest.fixture
def show(folder):
    return settings.load(folder)


@pytest.fixture
def episode(tmp_path):
    folder = tmp_path / "2026-12-22-kettle"
    folder.mkdir()

    def write(script=SET):
        (folder / "script.json").write_text(json.dumps(script), encoding="utf-8")
        return folder
    return write


def one(text, **more):
    return {"lang": "en", "segments": [{"name": "One", "lines": [{"text": text, "mood": "happy"} | more]}]}


def saved(folder):
    return json.loads((folder / "timing.json").read_text(encoding="utf-8"))


def test_every_line_is_a_file_with_its_time(show, episode):
    folder, speaker = episode(), Speaker()
    assert voice.record(show, folder, speaker) == folder / "timing.json"
    lines = saved(folder)["lines"]
    assert saved(folder)["voice"] == "pip-en" and [line["voice_file"] for line in lines] == ["voice/01-01.wav", "voice/01-02.wav", "voice/02-01.wav"]
    assert sorted(path.name for path in (folder / "voice").iterdir()) == ["01-01.wav", "01-02.wav", "02-01.wav"]
    for line, row in zip(lines, timing.timeline(SET)):
        samples, rate = sf.read(folder / line["voice_file"])
        assert rate == 24000 and samples.ndim == 1 and line["speech"] == pytest.approx(len(samples) / rate, abs=0.001)
        assert sum(part["words"] for part in line["parts"]) == len(timing.tokens(row["line"]["text"]))
        times = [time for part in line["parts"] for time in (part["start"], part["end"])]
        assert times == sorted(times) and times[0] == 0 and times[-1] == pytest.approx(line["speech"], abs=0.002)
    assert speaker.heard == [("Hello there.", 0.98), ("It costs $80…", 0.98), ("a year", 0.98), ("Bye!", 0.88), ("He said “no.”", 1.04), ("I left.", 1.04)]


def test_the_host_breathes_between_sentences(show, episode):
    folder = episode(one("One two. Three… four"))
    voice.record(show, folder, Speaker())
    first, second, third = saved(folder)["lines"][0]["parts"]
    assert first["end"] == pytest.approx(0.5 + 0.08, abs=0.01)   # the silence round a sentence is cut to a moment
    assert second["start"] - first["end"] == pytest.approx(aloud.PAUSE["."], abs=0.01)
    assert third["start"] - second["end"] == pytest.approx(aloud.PAUSE["…"], abs=0.01)


def test_a_silent_answer_is_kept():
    assert len(voice.trim(np.zeros(100, np.float32))) == 100


def test_say_is_read_and_text_is_counted(show, episode):
    speaker, folder = Speaker(), episode(one("Om Lahorey ran. Fast.", say="Ohm La ho ray ran. Fast."))
    voice.record(show, folder, speaker)
    assert [text for text, _ in speaker.heard] == ["Ohm La ho ray ran.", "Fast."] and saved(folder)["lines"][0]["parts"][0]["words"] == 3
    for text, more, said in (("One. Two.", {"say": "One two."}, "the same sentences"), (" ", {}, "has no text")):
        with pytest.raises(ValueError, match=said):
            voice.record(show, episode(one(text, **more)), Speaker())


def test_a_new_recording_replaces_the_last_one(show, episode):
    voice.record(show, episode(), Speaker())
    folder = episode(one("Short."))
    voice.record(show, folder, Speaker())
    assert [path.name for path in (folder / "voice").iterdir()] == ["01-01.wav"]
    with pytest.raises(ValueError, match="22050"):
        voice.record(show, folder, Speaker(22050))
    assert not (folder / "timing.json").exists()   # never the times of another recording


def test_a_script_in_another_language_is_refused(show, episode):
    with pytest.raises(ValueError, match="fr"):
        voice.record(show, episode(SET | {"lang": "fr"}), Speaker())


@pytest.fixture
def kokoro(monkeypatch, tmp_path):
    """The model's place: what it was asked, by voice."""
    asked = []

    class Kokoro:
        tokenizer = None

        def __init__(self, *files):
            asked.append([file.rsplit("/", 1)[1] for file in files])

        def get_voices(self):
            return ["pip-en", "pip-zh", "bm_daniel"]

        def create(self, text, **how):
            asked.append((text, how))
            return Speaker()(text, 1.0)
    monkeypatch.setitem(sys.modules, "kokoro_onnx", type("Module", (), {"Kokoro": Kokoro}))
    monkeypatch.setattr(voice, "models", lambda: tmp_path)
    return asked


def test_the_shows_voice_reads_the_shows_words(show, episode, kokoro, monkeypatch):
    voice.record(show, episode(one("An EV is $80.")))
    monkeypatch.setenv("TEST_NIGHT_VOICE", "bm_daniel")
    folder = episode(one("Open 24/7."))
    voice.record(show, folder)
    assert kokoro == [["kokoro-v1.0.onnx", "voices-v1.0.bin"], ("An E V is 80 dollars.", {"voice": "pip-en", "speed": 0.98, "lang": "en-us"}),
                      ["kokoro-v1.0.onnx", "voices-v1.0.bin"], ("Open 24 7.", {"voice": "bm_daniel", "speed": 0.98, "lang": "en-gb"})]
    assert saved(folder)["voice"] == "bm_daniel"


def test_a_narrator_is_any_voice_by_its_name(kokoro):
    """For a program that is no show, with several voices from one loaded model."""
    model = voice.model()
    for name, words in (("bm_daniel", None), ("pip-en", {"letters": ["EV"]})):
        sound, parts = voice.say({"text": "An EV is $80. Bye."}, voice.narrator(name, words, model))
        assert [part["words"] for part in parts] == [4, 1] and len(sound) == pytest.approx(parts[-1]["end"] * sfx.RATE, abs=24)
    assert kokoro[0] == ["kokoro-v1.0.onnx", "voices-v1.0.bin"] and len(kokoro) == 5   # loaded once
    assert kokoro[1] == ("An EV is 80 dollars.", {"voice": "bm_daniel", "speed": 1.0, "lang": "en-gb"})
    assert kokoro[3] == ("An E V is 80 dollars.", {"voice": "pip-en", "speed": 1.0, "lang": "en-us"})
    with pytest.raises(ValueError, match="no voice nobody"):
        voice.narrator("nobody")


def test_chinese_is_read_from_its_sounds(show, episode, kokoro, monkeypatch):
    monkeypatch.setattr(aloud, "mandarin", lambda tokenizer, words: lambda text: f"sounds of {text} with {words['readings']['点球']}")
    voice.record(show, episode(one("点球！") | {"lang": "zh"}))
    assert kokoro[1] == ("sounds of 点球！ with dian3 qiu2", {"voice": "pip-zh", "speed": 0.98, "is_phonemes": True})


def test_a_voice_the_model_does_not_have_is_named(folder, episode, kokoro, monkeypatch, capsys):
    monkeypatch.setenv("TEST_NIGHT_VOICE", "nobody")
    assert main(["voice", "--show", str(folder), "--episode", str(episode())]) == 2 and "no voice nobody" in capsys.readouterr().err


def test_the_command_says_what_it_recorded(folder, episode, kokoro, capsys):
    target = episode()
    assert main(["voice", "--show", str(folder), "--episode", str(target)]) == 0
    assert capsys.readouterr().out.startswith("The voice pip-en, 3 lines, 0:0") and (target / "timing.json").exists()


def test_a_script_without_lines_and_one_that_is_missing(folder, episode, kokoro, capsys):
    target = episode({"lang": "en", "segments": []})
    assert main(["voice", "--show", str(folder), "--episode", str(target)]) == 0 and saved(target)["lines"] == []
    (target / "script.json").unlink()
    capsys.readouterr()
    assert main(["voice", "--show", str(folder), "--episode", str(target)]) == 2 and len(capsys.readouterr().err.splitlines()) == 1


@pytest.fixture
def download(tmp_path, monkeypatch):
    """A models folder with one small file's hash, and a download that gives what `serve` holds."""
    serve, fetched = [b"good"], []

    def urlopen(url, timeout):
        fetched.append(url)
        return io.BytesIO(serve[0])
    monkeypatch.setenv("VDLC_SHOWS_MODELS", str(tmp_path / "models"))
    monkeypatch.setattr(voice, "SHA256", {"a.onnx": hashlib.sha256(b"good").hexdigest()})
    monkeypatch.setattr(voice.urllib.request, "urlopen", urlopen)
    return tmp_path / "models", serve, fetched


def test_the_model_is_fetched_once_and_a_damaged_file_again(download):
    folder, _, fetched = download
    assert voice.models() == folder and voice.models() == folder and fetched == [voice.RELEASE + "a.onnx"]
    (folder / "a.onnx").write_bytes(b"damaged")
    voice.models()
    assert len(fetched) == 2 and (folder / "a.onnx").read_bytes() == b"good"


def test_a_wrong_download_is_refused_and_leaves_nothing(download):
    folder, serve, _ = download
    serve[0] = b"bad"
    folder.mkdir()
    (folder / "a.onnx").write_bytes(b"old and bad")
    with pytest.raises(OSError, match="a.onnx .*SHA-256"):
        voice.models()
    assert not list(folder.iterdir())   # nothing wrong is left for the next run, or for the cache


def test_the_model_has_a_home_that_every_show_shares(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(voice, "SHA256", {})
    assert voice.models() == tmp_path / ".cache/vdlc-shows/kokoro"
