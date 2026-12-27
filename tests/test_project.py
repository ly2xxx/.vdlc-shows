"""The repository's own files, read as text: the checks workflow, the packages, the README, and that no show is named in the engine."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def test_the_checks_run_read_only_on_every_pull_request_and_feature_branch():
    text = read(".github/workflows/tests.yml")
    assert "on:\n  pull_request:\n  push:\n    branches: [main, \"feature/**\"]\n\npermissions:\n  contents: read\n" in text
    assert text.count("permissions:") == 1 and "secrets" not in text and "${{" not in text
    assert all(command in text for command in ("python -m ruff check .", "./actionlint -shellcheck= -pyflakes=", "python -m pytest -q", "timeout -k 5 60 apt-get update -qq && sudo timeout -k 5 90 apt-get install -y -qq ffmpeg fonts-dejavu-core fonts-wqy-zenhei", "pip install -q -r requirements.txt pytest ruff==0.17.8"))


def test_what_the_checks_download_is_pinned():
    text = read(".github/workflows/tests.yml")
    assert re.findall(r"uses: (.*)", text) == ["actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0", "actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0"]
    assert "/v1.7.7/actionlint_1.7.7_linux_amd64.tar.gz" in text and '"023070a287cd8cccd71515fedc843f1985bf96c436b7effaecce67290e7e0757  actionlint.tar.gz" | sha256sum -c -' in text


def test_every_package_is_pinned():
    wanted, pinned = ([line for line in read(name).splitlines() if line and not line.startswith("#")] for name in ("requirements.in", "requirements.txt"))
    assert {"markdown", "pillow", "numpy", "scipy", "soundfile", "kokoro-onnx", "misaki[zh]", "reportlab"} <= set(wanted)
    assert "markdown" in wanted and "markdown==3.11.4" in pinned
    assert all(re.fullmatch(r"[a-z0-9-]+==[0-9.]+", line) for line in pinned) and {line.split("[")[0] for line in wanted} <= {line.split("==")[0] for line in pinned}


def test_ruff_and_git_leave_out_what_they_should():
    assert 'select = ["E4", "E7", "E9", "F"]' in read("ruff.toml") and 'target-version = "py312"' in read("ruff.toml")
    assert {"__pycache__/", ".venv/", "*.wav", "*.mp4"} <= set(read(".gitignore").splitlines())


def test_the_readme_names_every_command_setting_and_file():
    text = read("README.md")
    assert all(f"python -m vdlc_shows {command} --show " in text for command in ("check", "find", "pick", "write", "voice", "film", "short", "book", "trace", "report", "mail", "settings", "youtube"))
    names = ("short = 45", "Short", "show.toml", "sources.py", "prompts.py", "checks.py", "stage.py", "episodes/", "OLLAMA_API_KEY", "OLLAMA_HOST", "INTRO", "CARDS", "HOOK", "MAIL_USERNAME", "MAIL_PASSWORD", "MAIL_TO", "MAIL_SERVER", "MAIL_PORT", "VDLC_SHOWS_MODELS", "REPO", "REF", "ISSUE", "RUN_URL", "PR", "GITHUB_STEP_SUMMARY", "GITHUB_OUTPUT", "VARIABLES", "<PREFIX>_LANGUAGE", "MY_SHOW_LANGUAGE", "YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_TOKEN", "<PREFIX>_YOUTUBE_CHANNEL")
    assert all(f"`{name}`" in text for name in names) and all(f"\n{key} = " in text for key in ("name", "host", "prefix", "languages", "seconds", "en", "zh")) and "\n# min_words = " in text
    jobs = re.findall(r"^    name: (.*?)(?: \(\$\{\{.*)?$", read(".github/workflows/vdlc-github-show.yml"), re.M)
    assert len(jobs) == 7 and all(f"\n| {job} | " in text for job in jobs) and "templates/show.yml" in text and "templates/youtube.yml" in text
    assert all(f"\n# {key} = " in text for key in ("letters", "said", "capitals", "readings", "intro", "notes", "words"))


def test_the_engine_names_no_show():
    """No real show, and not the invented one of the tests either."""
    names = re.compile("bounce.?" "back|safe.?" "mode|nor" "bert|触底反弹|麦克斯|test.?night|(?<!cache: )\\bpip\\b(?! install)", re.I)
    files = [path for folder in ("vdlc_shows", "templates", ".github") for path in (ROOT / folder).rglob("*") if path.is_file() and "__pycache__" not in path.parts]
    assert len(files) > 6 and [path.name for path in files if names.search(path.read_text(encoding="utf-8"))] == []


LICENSING_TEXT = """\
# Licensing

This engine is licensed under the [PolyForm Noncommercial License 1.0.0](LICENSE): free for any
noncommercial use.

## Usage tracking

Every run of a VDLC book, cartoon, guide or show reports the name of the repository it runs in
(`owner/repo`) and the word `vdlc` to a usage endpoint operated by the licensor. The endpoint
keeps the name, when it was first and last seen, and how many runs it has made. Nothing else is
sent: no code, prompts, pictures, documents, secrets or keys. The name of a private repository
is reported too.

This report is a condition of use and can't be turned off. If you don't agree, don't run the
workflows. The record shows how widely vdlc is used. To have a repository's record removed,
contact [ly2xxx on GitHub](https://github.com/ly2xxx).
"""


def test_the_usage_notice_is_where_users_read_it():
    text, opening = read("LICENSING.md"), read("templates/show.yml").split("name:", 1)[0]
    assert text == LICENSING_TEXT
    assert all(phrase in text for phrase in ("## Usage tracking", "`owner/repo`", "`vdlc`", "Nothing else is", "private repository", "can't be turned off"))
    assert read("README.md").count("Each run reports its repository's name: [Usage tracking](LICENSING.md#usage-tracking).") == 1
    assert "# Each run reports this repository's name to the engine's author: https://github.com/ly2xxx/.vdlc-shows/blob/main/LICENSING.md#usage-tracking\n" in opening
