"""The emails: without settings or with wrong ones the show goes on. No mail server is used."""
import smtplib

import pytest

from vdlc_shows import mail
from vdlc_shows.__main__ import main

GOOD = {"MAIL_USERNAME": "pip@example.com", "MAIL_PASSWORD": "pass word", "MAIL_TO": "users@example.com"}
BODY = "Tonight: **Legs**\n\n<details><summary>The whole set</summary>\n\n**Hook**\n\n> line *(mimes)*\n\n</details>\n\n<!-- test-night-story 2026-12-22 ai ars:one -->\n"


@pytest.fixture
def post(folder, tmp_path, monkeypatch):
    """Runs the mail command with these settings; gives the exit code and what reached the server."""
    class Server:
        sent, error = [], None

        def __init__(self, host, port, context, timeout):
            if Server.error:
                raise Server.error
            Server.sent.append((host, port))

        def __enter__(self):
            return self

        def __exit__(self, *error):
            return False

        def login(self, user, password):
            Server.sent.append((user, password))

        def send_message(self, message):
            Server.sent.append(message)
    monkeypatch.setattr(mail.smtplib, "SMTP_SSL", Server)
    (tmp_path / "body.md").write_text(BODY, encoding="utf-8")

    def run(settings, *attach, subject="Test Night episode: Legs", error=None):
        Server.error = error
        for name, value in settings.items():
            monkeypatch.setenv(name, value)
        files = [part for path in attach for part in ("--attach", str(path))]
        return main(["mail", "--show", str(folder), "--subject", subject, "--body-file", str(tmp_path / "body.md"), *files]), Server.sent
    return run


@pytest.mark.parametrize("missing", [*GOOD, None])
def test_mail_skips_without_settings(post, capsys, missing):
    code, sent = post({name: value for name, value in GOOD.items() if missing and name != missing} | ({missing: " "} if missing else {}))
    assert code == 0 and not sent and "mail: skipped" in capsys.readouterr().out


@pytest.mark.parametrize("settings, error", [({}, smtplib.SMTPAuthenticationError(535, b"no\n100% wrong")), ({}, OSError("no such host")), ({"MAIL_PORT": "many"}, None),
                                             ({"MAIL_TO": "a@b.c\nBcc: d@e.f"}, None)])
def test_mail_failure_warns_and_carries_on(post, capsys, settings, error):
    code, _ = post(GOOD | settings, error=error)
    warning = capsys.readouterr().out
    assert code == 0 and warning.startswith("::warning title=Test Night mail::not sent") and warning.count("\n") == 1 and "pass word" not in warning


@pytest.mark.parametrize("settings, error, said", [
    ({"MAIL_PORT": "port-word"}, None, "ValueError"), ({"MAIL_TO": "users@example.com\nBcc: d@example.com"}, None, "ValueError"),
    ({}, smtplib.SMTPRecipientsRefused({"users@example.com": (550, b"no such user")}), "SMTPRecipientsRefused"),
    ({}, smtplib.SMTPAuthenticationError(535, b"pip@example.com is not accepted"), "SMTPAuthenticationError 535"),
    ({"MAIL_SERVER": "mail.example.com"}, OSError("mail.example.com is not there"), "OSError")])
def test_mail_secrets_not_printed(post, capsys, settings, error, said):
    """An error's own words can repeat a setting, so the warning gives only its kind and the server's code."""
    code, _ = post(GOOD | settings, error=error)
    out, err = capsys.readouterr()
    assert code == 0 and err == "" and out == f"::warning title=Test Night mail::not sent ({said}). Check the MAIL_* secrets.\n"


def test_mail_sends_text_and_html(post, tmp_path):
    (tmp_path / "legs.pdf").write_bytes(b"book")
    (tmp_path / "legs.mp4").write_bytes(b"film")
    code, (server, login, message) = post(GOOD, tmp_path / "legs.pdf", tmp_path / "gone.pdf", tmp_path / "legs.mp4", subject="Two\nlines")
    assert code == 0 and server == ("smtp.gmail.com", 465) and login == ("pip@example.com", "pass word")
    assert (message["Subject"], message["From"], message["To"]) == ("Two lines", "pip@example.com", "users@example.com")
    assert [(part.get_filename(), part.get_content_type(), part.get_content()) for part in message.iter_attachments()] == [
        ("legs.pdf", "application/pdf", b"book"), ("legs.mp4", "video/mp4", b"film")]
    plain, page = (message.get_body((kind,)).get_content() for kind in ("plain", "html"))
    assert "test-night-story" not in plain + page and "<strong>Hook</strong>" in page and "<em>(mimes)</em>" in page   # the set inside <details> is formatted


def test_mail_server_and_port_overrides(post):
    _, sent = post(GOOD | {"MAIL_SERVER": "mail.example.com", "MAIL_PORT": "2465"})
    assert sent[0] == ("mail.example.com", 2465)


def test_attachments_in_order_and_limit(post, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(mail, "LIMIT", 11)
    for name, size in (("a.pdf", 6), ("b.mp4", 5), ("c.txt", 4)):
        (tmp_path / name).write_bytes(b"x" * size)
    _, sent = post(GOOD, *(tmp_path / name for name in ("a.pdf", "b.mp4", "c.txt")))
    assert [part.get_filename() for part in sent[2].iter_attachments()] == ["a.pdf", "c.txt"]
    assert "artifacts):* b.mp4" in sent[2].get_body(("plain",)).get_content() and "too large to attach: b.mp4" in capsys.readouterr().out


def test_mail_missing_body_file_error(folder, tmp_path, capsys):
    assert main(["mail", "--show", str(folder), "--subject", "s", "--body-file", str(tmp_path / "gone.md")]) == 2 and "gone.md" in capsys.readouterr().err


def test_a_show_that_is_not_right_is_an_error(tmp_path, capsys):
    (tmp_path / "body.md").write_text(BODY, encoding="utf-8")
    assert main(["mail", "--show", str(tmp_path), "--subject", "s", "--body-file", str(tmp_path / "body.md")]) == 2
    assert capsys.readouterr().err == "error: show.toml is missing\n"
