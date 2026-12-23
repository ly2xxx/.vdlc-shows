# VDLC shows

The engine behind daily cartoon stand-up shows. Each day it finds the stories, writes a two to three minute set about one of them, checks it against the facts, records the voice, films the video, makes the script book and opens a pull request for a person to review.

It is being built in pieces, and the workflow that runs all of this comes last. Today it can check a show's folder, list the day's stories, take a pick, write the scripts and send an email. The design and what is done: [`docs/vdlc-shows.md`](docs/vdlc-shows.md).

## A show

A show is a folder in a studio repository, such as `shows/my-show`. The engine holds nothing of its own about any show.

| File | Holds |
| :-- | :-- |
| `show.toml` | The settings, below |
| `sources.py` | `items(made)`: the news to choose from, without the stories already made. `facts(topic)`: the fact sheet, with its `sections`. `arrange(stories, items, made)`: the final list, also when the model gave none. `mark(topic, facts, day)`: what the pull request's marker says. If it wants, `above(story)` and `below(story)`: its own lines around a pitch |
| `prompts.py` | `INTRO`: the top of the issue. `topics(items)` and `script(facts, language, source)`: what the model is asked, with the host's character |
| `checks.py` | `CARDS`: each card's fields and longest texts. `HOOK`: the longest hook. `problems(script, facts, language)`: what only this show checks. If it wants, `proof(facts)`: more texts that count as fact |
| `stage.py` | `Show(script)` with `duration`, `frame(t)` and `stills()`, and `host_sheet()` |

Other files in the folder can be imported from these with `from . import look`. [`tests/fixtures/show`](tests/fixtures/show) is a small invented show to copy from. Finished episodes go in the folder's `episodes/`.

```toml
name = "My Show"
host = "Kay"
prefix = "my-show"        # makes the labels, branches, file names and variables
languages = ["en", "zh"]     # en, zh or both, the main one first
seconds = [120, 185]         # the shortest and the longest set
# min_words = 90             # the fewest words of news a story needs; 0 without it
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

says what is there and what is missing. With `--episode shows/my-show/episodes/<name>` it also checks that episode's script against its facts, for one you changed by hand.

```bash
python -m vdlc_shows find --show shows/my-show --out-dir out --done pull-requests.txt
```

writes `out/topics.md`, the issue with up to eight stories. `--done` is the text of earlier pull requests: the stories marked there are left out. `--language` is all, english or chinese, and `--date` another day than today.

```bash
python -m vdlc_shows pick --show shows/my-show --body-file issue.md --comment "/pick 2 chinese focus on the price" --out topic.json
```

takes one story from that issue. `--pick 2` with `--language` and `--note` does the same without a comment.

```bash
python -m vdlc_shows write --show shows/my-show --pick topic.json --root shows/my-show/episodes --made made.json
```

writes the script in each language, with its facts and its check. The model gets up to three tries; a language that still has problems is left out and named in `made.json`.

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
