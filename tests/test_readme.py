"""What the README promises about replies."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_posting_to_youtube_documents_ignored_punctuation():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = readme.split("## Posting to YouTube", 1)[1].split("\n## ", 1)[0]
    assert (
        "One or more of the marks `. , ; : ! ?` immediately after `/publish`, "
        "`public`, `short`, or `refilm` are ignored; punctuation after a custom "
        "title is kept."
    ) in section
