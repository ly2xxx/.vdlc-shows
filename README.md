# VDLC shows

The engine behind daily cartoon stand-up shows. Each day it finds the stories, writes a two to three minute set about one of them, checks it against the facts, records the voice, films the video, makes the script book and opens a pull request for a person to review.

It is being built in pieces, and the workflow that runs all of this comes last. Today it can check a show's folder, ask the model and send an email. The design and what is done: [`docs/vdlc-shows.md`](docs/vdlc-shows.md).

## A show

A show is a folder in a studio repository, such as `shows/my-show`. The engine holds nothing of its own about any show.

| File | Holds |
| :-- | :-- |
| `show.toml` | The settings, below |
| `sources.py` | `items(done)`: the news to choose from. `facts(topic)`: the fact sheet |
| `prompts.py` | The host's character and the prompts |
| `checks.py` | Checks only this show needs |
| `stage.py` | `Show(script)` with `duration`, `frame(t)` and `stills()`, and `host_sheet()` |

Other files in the folder can be imported from these with `from . import look`. [`tests/fixtures/show`](tests/fixtures/show) is a small invented show to copy from. Finished episodes go in the folder's `episodes/`.

```toml
name = "My Show"
host = "Kay"
prefix = "my-show"        # makes the labels, branches, file names and variables
languages = ["en", "zh"]     # en, zh or both, the main one first
seconds = [120, 185]         # the shortest and the longest set
# model = "..."              # the text model; deepseek-v4.1-flash:cloud without it

[voices]
en = "am_puck"
zh = "zm_yunxi"
```

## Commands

Run them from the root of the studio repository, with this repository on `PYTHONPATH` and its `requirements.txt` installed.

```bash
python -m vdlc_shows check --show shows/my-show
```

says what is there and what is missing.

```bash
python -m vdlc_shows mail --show shows/my-show --subject "Tonight" --body-file report.md --attach book.pdf
```

sends an email. Without the mail settings, or with wrong ones, it says so and the run goes on.

## Settings in the environment

| Name | For |
| :-- | :-- |
| `OLLAMA_API_KEY` | The model that writes. `OLLAMA_HOST` replaces `https://ollama.com` |
| `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO` | Emails, optional. For Gmail the password is an app password. `MAIL_SERVER` and `MAIL_PORT` replace `smtp.gmail.com` and 465 |
| `<PREFIX>_MODEL` | Another text model for one show, such as `MY_SHOW_MODEL` |
| `<PREFIX>_VOICE`, `<PREFIX>_VOICE_<LANGUAGE>` | Another voice, for the show's main language and for its other one, such as `MY_SHOW_VOICE_ZH` |

## Tests

```bash
python -m pytest -q
```

They need no network, key or mail server.
