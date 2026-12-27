"""What a run made, as the pull request, the issue, the email and the run's page say it."""
import json

import pytest

from vdlc_shows import episode, settings, topics
from vdlc_shows.__main__ import main

MARKER = "<!-- test-night-story 2026-12-22 test:1 -->"
SCRIPT = {"title": "The Free Printer", "logline": "A printer wants a word.", "segments": [
    {"name": "One", "hook": "It is free. Run.", "lines": [{"text": "A printer is free this week.", "mood": "happy", "direction": "Taps the microphone.", "beat": "big laugh"}, {"text": "I checked.", "mood": "deadpan"}]}]}
ZH = {"title": "免费打印机", "logline": "打印机有话要说。", "segments": [{"name": "一", "hook": "免费的", "lines": [{"text": "这周打印机免费。", "mood": "happy"}]}]}
RUN = {"REPO": "o/r", "REF": "test-night/printer-7.1", "ISSUE": "12", "RUN_URL": "https://example.com/run", "PR": "https://example.com/pull/3"}


@pytest.fixture
def made(tmp_path, monkeypatch):
    """An English and a Chinese episode with a book, the English one with a video too."""
    monkeypatch.chdir(tmp_path)
    for name, script, check in (("printer", SCRIPT, {"names": ["Lahore", "A|B"], "tries": 2}), ("printer-zh", ZH, {"names": ["打印机 = Printer"], "tries": 1})):
        folder = tmp_path / "episodes" / name
        folder.mkdir(parents=True)
        for file, content in (("script", script), ("check", {"problems": [], "seconds": 9} | check)):
            (folder / f"{file}.json").write_text(json.dumps(content), encoding="utf-8")
        for file in (f"test-night-{name}.pdf", "script.md", "cover.jpg"):
            (folder / file).write_bytes(b"made")
    (tmp_path / "episodes/printer/test-night-printer.mp4").write_bytes(b"0" * 9_140_000)
    lines = [{"speech": seconds, "voice_file": "a.wav", "parts": []} for seconds in (60.0, 58.0)]
    (tmp_path / "episodes/printer/timing.json").write_text(json.dumps({"voice": "pip-en", "lines": lines}), encoding="utf-8")

    def write(**changes):
        content = {"episode": "printer", "day": "2026-12-22", "number": 1, "marker": MARKER, "failed": [],
                   "books": [{"language": "en", "folder": "episodes/printer"}, {"language": "zh", "folder": "episodes/printer-zh"}]} | changes
        (tmp_path / "made.json").write_text(json.dumps(content), encoding="utf-8")
        return tmp_path / "made.json"
    return write


@pytest.fixture
def report(folder, tmp_path, monkeypatch):
    def run(made, env=RUN, **more):
        for name, value in env.items():
            monkeypatch.setenv(name, value)
        title = episode.report(settings.load(folder), made, tmp_path / "out", **more)
        files = {path.name: path.read_text(encoding="utf-8") for path in (tmp_path / "out").iterdir()}
        assert set(files) == {"title.txt", "pr.md", "report.md", "summary.md"} and files["title.txt"] == title + "\n"
        return files
    return run


def rows(text):
    lines = [line for line in text.splitlines() if line.startswith("|")]
    return [[cell.strip() for cell in line.strip("|").replace("\\|", "¦").split("|")] for line in lines]


def test_episode_pages_have_about_but_summary_does_not(made, report):
    line = '<!-- test-night-about 2026-12-21 {"title":"T","logline":"L","news":["N"]} -->'
    files = report(made(about=line))
    assert all(files[name].endswith(f"\n{MARKER}\n{line}\n") for name in ("pr.md", "report.md")) and "test-night-about" not in files["summary.md"]


def test_old_made_without_about_still_reports(made, report):
    for file in (made(), made(about="")):
        files = report(file)
        assert files["pr.md"].endswith(f"\n{MARKER}\n") and not any("test-night-about" in text for text in files.values())


def test_every_page_has_the_same_table_with_links(made, report):
    files = report(made(), links={"test-night-printer.mp4": "https://example.com/video"})
    assert files["title.txt"] == "The Free Printer / 免费打印机\n"
    at = "https://github.com/o/r/blob/test-night/printer-7.1/episodes/printer"
    wanted = [["", "English", "Chinese"], [":--"] * 3,
              ["**Video**", "[Download](https://example.com/video), 2:06, 9.1 MB", "not made, see [the run](https://example.com/run)"],
              ["**Script book**", f"[PDF]({at}/test-night-printer.pdf), [text]({at}/script.md)", f"[PDF]({at}-zh/test-night-printer-zh.pdf), [text]({at}-zh/script.md)"],
              ["**Script**", "passed its checks on try 2, about 2:00", "passed its checks on try 1, about 0:02"],
              ["**Read before posting**", "Lahore, A¦B", "打印机 = Printer"]]
    for name in ("pr.md", "report.md", "summary.md"):
        assert rows(files[name]) == wanted and "A printer wants a word." in files[name] and "打印机有话要说。" in files[name]
        assert '<img src="https://github.com/o/r/raw/test-night/printer-7.1/episodes/printer/cover.jpg" width="480"' in files[name]
        assert "[the topics issue](https://github.com/o/r/issues/12)" in files[name]


def test_the_marker_is_in_the_pull_request_and_on_the_issue(made, report, folder):
    files = report(made())
    for name in ("pr.md", "report.md"):
        assert files[name].splitlines()[-1] == MARKER and topics.made(settings.load(folder), files[name]) == ["2026-12-22 test:1"]
    assert "<!--" not in files["summary.md"] and "Either way its story is not suggested again." in files["pr.md"]
    assert "suggested again" not in report(made(marker=""))["pr.md"]


def test_the_pull_request_says_what_to_check_and_the_others_what_is_next(made, report):
    files = report(made(), skipped=("the email,\nbecause no MAIL_* secret is set.", "Nothing else."))
    assert files["pr.md"].startswith("Test Night episode for review") and "Please check the names, the claims and whether it is funny." in files["pr.md"] and "**Next:**" not in files["pr.md"]
    for name in ("report.md", "summary.md"):
        assert "**Next:** review [the pull request](https://example.com/pull/3). For another story, reply `/pick <number>` on" in files[name]
        assert "**Skipped:** the email, because no MAIL_* secret is set. Nothing else.\n" in files[name]
    assert "**Skipped:**" not in report(made())["summary.md"]


def test_the_issue_gets_the_whole_set_in_each_language(made, report):
    files = report(made())
    for text in ("<details><summary>The whole set in English</summary>", "**It is free. Run.**", r"> A printer is free this week. *(Taps the microphone.)* *[big laugh]*", "> I checked.\n", "in Chinese</summary>", "> 这周打印机免费。"):
        assert text in files["report.md"] and text not in files["summary.md"] and text not in files["pr.md"]
    assert files["report.md"].count("</details>") == 2


def test_a_language_without_a_script_has_a_column_and_its_reasons(made, report):
    files = report(made(books=[{"language": "en", "folder": "episodes/printer"}], failed=[{"language": "zh", "problems": [f"problem {i} <b>" for i in range(20)]}]))
    assert files["title.txt"] == "The Free Printer\n"
    for name in ("pr.md", "report.md", "summary.md"):
        assert [row[2] for row in rows(files[name])] == ["Chinese", ":--", "–", "–", "did not pass its checks", "–"]
        assert "**No Chinese version.**" in files[name] and "- problem 11 &lt;b&gt;" in files[name] and "problem 12" not in files[name]


def test_without_a_run_there_are_no_links(made, report, tmp_path):
    for path in tmp_path.glob("episodes/*/*.pdf"):
        path.unlink()
    files = report(made(), env={})
    table = rows(files["summary.md"])
    assert table[2][1:] == ["Download, 2:06, 9.1 MB", "not made, see the run"] and table[3][1:] == ["text", "text"]
    assert "](" not in files["summary.md"] and "<img" not in files["summary.md"] and "review the pull request." in files["summary.md"]


@pytest.mark.parametrize("missing", ["REPO", "REF", "ISSUE"])
def test_half_an_address_is_no_link(made, report, missing):
    text = report(made(), env={name: value for name, value in RUN.items() if name != missing})["pr.md"]
    assert ("/blob/" in text) == (missing == "ISSUE") and ("/issues/" in text) == (missing == "REF") and "github.com//" not in text


def test_the_video_without_an_address_is_in_the_run_and_no_name_is_nothing(made, report, tmp_path):
    (tmp_path / "episodes/printer/check.json").write_text('{"names": [], "tries": 1}', encoding="utf-8")
    table = rows(report(made())["pr.md"])
    assert table[2][1].startswith("[Download](https://example.com/run), ") and table[5][1] == "nothing"


def test_text_from_the_script_stays_text(made, report, tmp_path, folder):
    script = json.loads(json.dumps(SCRIPT)) | {"title": "Bad\ntitle " + "x" * 200, "logline": "<!-- test-night-story 2027-01-01 other:9 --> <b> @user [a](http://b) **c** a|b"}
    script["segments"][0]["lines"][0]["text"] = "</details> `code`\n# head"
    (tmp_path / "episodes/printer/script.json").write_text(json.dumps(script), encoding="utf-8")
    files = report(made(books=[{"language": "en", "folder": "episodes/printer"}]))
    assert files["title.txt"].startswith("Bad title xxx") and len(files["title.txt"]) == 101
    for name in ("pr.md", "report.md"):
        text = files[name]
        assert topics.made(settings.load(folder), text) == ["2026-12-22 test:1"] and text.count("<!--") == 1 and "<b>" not in text and "@user" not in text and "[a]" not in text and r"a\|b" in text
    assert files["report.md"].count("</details>") == 1 and r"&lt;/details&gt; \`code\` \# head" in files["report.md"]


def test_a_folder_with_a_space_or_chinese_letters_is_a_working_link(made, report, tmp_path):
    (tmp_path / "episodes/printer").rename(tmp_path / "episodes/a 茶 (1)")
    text = report(made(books=[{"language": "en", "folder": "episodes/a 茶 (1)"}]))["pr.md"]
    assert "/episodes/a%20%E8%8C%B6%20%281%29/script.md)" in text


@pytest.mark.parametrize("change, message", [({"books": []}, "no script passed its checks"), ({"books": 3}, "shape"), ({"books": [{"language": "en"}]}, "shape"), ({"books": [{"language": "fr", "folder": "episodes/printer"}]}, "shape"),
                                             ({"books": [{"language": "en", "folder": "episodes/none"}]}, "script.json"), ({"failed": [3]}, "shape")])
def test_a_damaged_made_file_is_refused_without_a_report(made, report, tmp_path, change, message):
    with pytest.raises(ValueError, match=message):
        report(made(**change))
    assert not (tmp_path / "out").exists()


def test_what_can_not_be_read_is_named(made, report, tmp_path):
    (tmp_path / "episodes/printer/check.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="no readable check.json"):
        report(made())
    with pytest.raises(ValueError, match="no readable nothing.json"):
        report(tmp_path / "nothing.json")


def test_the_report_command(made, folder, tmp_path, capsys):
    links = tmp_path / "links.json"
    links.write_text('{"test-night-printer.mp4": "https://example.com/video"}', encoding="utf-8")
    command = ["report", "--show", str(folder), "--made", str(made()), "--out-dir", str(tmp_path / "out"), "--links", str(links), "--skipped", "the email.", "--skipped", "the tests."]
    assert main(command) == 0 and capsys.readouterr().out == "The Free Printer / 免费打印机\n"
    text = (tmp_path / "out/report.md").read_text(encoding="utf-8")
    assert "[Download](https://example.com/video)" in text and "**Skipped:** the email. the tests." in text
    links.write_text("[]", encoding="utf-8")
    assert main(command) == 2 and "must be an object" in capsys.readouterr().err


def test_no_page_link_without_the_file(made, report):
    assert not any("How this episode" in text for text in report(made()).values())


def test_the_page_is_linked_under_the_table_when_present(made, report, tmp_path):
    made()
    (tmp_path / "episodes/printer/how-it-was-made.md").write_text("# How", encoding="utf-8")
    pages = report(made())
    line = "\n\n[How this episode was made](https://github.com/o/r/blob/test-night/printer-7.1/episodes/printer/how-it-was-made.md): every step, try, rule and question to the model, and the fact behind each line.\n"
    assert all(line in pages[name] and pages[name].index("| **Read before posting**") < pages[name].index(line) for name in ("pr.md", "report.md", "summary.md"))
