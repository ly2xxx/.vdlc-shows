# VDLC shows

The engine behind daily cartoon stand-up shows. Each day it finds the stories, writes a two to three minute set about one of them, checks it against the facts, records the voice, films the video, makes the script book and opens a pull request for a person to review.

The design and what is done: [`docs/vdlc-shows.md`](docs/vdlc-shows.md).

## The daily run

[`vdlc-github-show.yml`](.github/workflows/vdlc-github-show.yml) makes an episode on GitHub Actions, one job for each stage. Each job's page says what it made.

| Job | Makes | Its page says |
| :-- | :-- | :-- |
| 1 · Find the stories | An issue with the day's stories, the best first; repeats of the last episode's news come after the new ones | The stories |
| 2 · Write the script | The script in each language, from the first story. When none passes the checks, from the second or the third. For a show with Shorts, also the best parts of the English one | Each try and what the checks found; which parts are the best |
| 3 · Record the voice | The voice, for each language on its own from here | The voice and its length |
| 4 · Film the video | The video, to download for 30 days. For a show with Shorts, then the Short, in the same way; one that fails stops nothing | Its length, size and loudness |
| 5 · Make the script book | The PDF, the text and the cover, while the video is being filmed | Its pages |
| 6 · Open the pull request | The pull request with the scripts, the books and a page of [how the episode was made](#the-runs-notes), a comment on the issue and an email | A table of all that was made |
| Report what went wrong | Only after a failure: a comment on the issue with the reason, and without a pull request also what each step did | The same |

A video, voice or book that fails never stops the pull request. A reply `/pick 2 focus on the price` on the issue makes another story, starting at job 2.

To run a show with it:

1. Make the show's folder, below.
2. Copy [`templates/show.yml`](templates/show.yml) to `.github/workflows/` in the studio repository. Change its names, folder and hour, and put this repository's full commit id where it says `COMMIT`. The show then runs exactly that version of the engine until you change it.
3. Add the secret `OLLAMA_API_KEY`, and the `MAIL_…` ones if you want emails.
4. In the studio repository, under Settings → Actions → General, allow GitHub Actions to create pull requests.

## Shorts

With `short = 45` in its `show.toml`, a show also makes an upright video of each English set, at most 45 seconds long, with the best parts and not simply the first ones.

1. **Choosing.** When the script has passed its checks, the model reads the finished set with the lengths and the laughs, and ranks its five best clips: one part from its first line, so with the set-up, to a punchline. For each it says whether a stranger must have heard another part, and such a clip goes to the end. They go into `script.json`, the best first: `"short": [{"part": 4, "from": 1, "to": 2}]`, with the numbers of the part and of its first and last line. The first line of part 1, the news, goes in front of the clips when it takes at most 15 seconds and the best clip is not from part 1 already, and it needs no laugh. When the model gives none, a fixed rule takes the loudest laughs with the shortest way to them. So the choice never costs an episode.
2. **Filming.** After the voice, the news first and then the best clips, as many as fit by their recorded lengths, then the closing question, with the [calendar](docs/calendar.md)'s page when the set has one. A clip never stops in the middle of a joke.
3. **Changing it.** Edit `"short"` in the pull request's `script.json`, where a clip may start at any line, or take it out for the fixed rule, and reply `/publish short refilm`. A changed list plays as it is written. `check --episode` names a clip that doesn't work.

The show's `stage.py` has a class `Short`, made from `vdlc_shows.tall.Short`. It gives the show's `NAME` and colours, `font(size, bold)`, and draws three things: `room(t, beat, laughing)`, the wide room without the host; `card(card)`, a card with a clear ground; and `host(img, t, row, before, speaking, talking)`, the host in the middle of a picture of 1080 by 1920. If it wants, `headline(d)`: what stands on top, the episode's title without it; and `page(card, day)`: the calendar's page for the closing screen, an RGBA picture of `tall.PAGE`, drawn by the engine without it. The captions, the laughs, the times and the closing question are the engine's.

## Posting to YouTube

[`vdlc-github-youtube.yml`](.github/workflows/vdlc-github-youtube.yml) posts an episode's English video on the show's own channel. A person asks for it on the episode's pull request, open or merged. The daily run can also upload each new episode by itself, always private: the last lines of [`templates/show.yml`](templates/show.yml) do that. Only a person makes a video public.

| Reply | Does |
| :-- | :-- |
| `/publish` | Uploads the video, private, with its title, description, sources, hashtags, cover, "not made for kids" and the AI label |
| `/publish public` | Makes that video public and writes its first comment. If it isn't there yet, it is uploaded public |
| `/publish A title of your own` | The same with another title; also after `public`, and for a video that is already there |
| `/publish refilm` | Records and films the episode again with today's code and script, and uploads that. YouTube can't replace a video, so an earlier copy stays until you delete it |
| `/publish short` | Only about the [Short](#shorts); also with `public`, `refilm` and a title |

One or more of the marks `. , ; : ! ?` immediately after `/publish`, `public`, `short`, or `refilm` are ignored; punctuation after a custom title is kept.

On a new public video, the first comment is the episode's end-card question, a blank line, then the `Sources:` block, with its heading. A video that has a comment of the channel's own already keeps it.

An episode without a pull request of its own is posted with **Run workflow**, by its folder name: it is filmed on the spot, and the run's page has the answer.

Without `refilm` it posts the video that the pull request's own run made, so within the 30 days that GitHub keeps it. A video that this workflow uploaded is found again by a tag with the episode's name, and never uploaded twice; it doesn't know of one you uploaded by hand. The answer, or the reason why it failed, is a comment on the pull request.

A new episode takes its Short along, always private, also after `/publish public`: only `/publish short public` makes the Short public. Its title ends in `#Shorts`, and its description names the full show. YouTube has no key for the link from a Short to the full video, so choose the episode under **Related video** in YouTube Studio once both are there.

To set it up for a show:

1. In a Google Cloud project, turn on the YouTube Data API v3, publish the sign-in screen ("In production", or the key ends after 7 days) and make an OAuth client.
2. Make a refresh token with the scope `https://www.googleapis.com/auth/youtube.force-ssl`, with the show's channel chosen.
3. Save the secrets `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET` and one token for each show, such as `YOUTUBE_TOKEN_MY_SHOW`.
4. Copy [`templates/youtube.yml`](templates/youtube.yml) to `.github/workflows/` and change what its first line says.

A key for another channel posts nothing: the channel's name must have the show's name in it, or the variable `MY_SHOW_YOUTUBE_CHANNEL` must hold its ID.

## A show

A show is a folder in a studio repository, such as `shows/my-show`. The engine holds nothing of its own about any show.

| File | Holds |
| :-- | :-- |
| `show.toml` | The settings, below |
| `sources.py` | `items(made)`: the news to choose from, without the stories already made. `facts(topic)`: the fact sheet, with its `sections`. `arrange(stories, items, made)`: the final list, also when the model gave none. `mark(topic, facts, day)`: what the pull request's marker says. If it wants, `above(story)` and `below(story)`: its own lines around a pitch |
| `prompts.py` | `INTRO`: the top of the issue. `topics(items)` and `script(facts, language, source)`: what the model is asked, with the host's character |
| `checks.py` | `CARDS`: each card's fields and longest texts. One named `calendar`, with `good` and `avoid`, may stand once in a set, in its last segment but one, and is on the Short's closing screen. `HOOK`: the longest hook. `problems(script, facts, language)`: what only this show checks. If it wants, `proof(facts)`: more texts that count as fact, and `describe(card, language)`: a card in words, for the script book |
| `stage.py` | `Show(script)` with `duration`, `frame(t)` and `stills()`, and `host_sheet()`. For Shorts, also a [class `Short`](#shorts). If it wants, `Show.cover()`: the picture that stands for the episode in a list of videos; without it, that is the first scene. A frame is an RGB Pillow image, all of one even size, 24 a second. The times come from `vdlc_shows.timing`: `LEAD` seconds of walking on, `timeline(script)`, then `WALK_OFF` and `END_CARD`. The engine sets the show's `mouth`, one true or false a frame |

Other files in the folder can be imported from these with `from . import look`. [`tests/fixtures/show`](tests/fixtures/show) is a small invented show to copy from. Finished episodes go in the folder's `episodes/`.

```toml
name = "My Show"
host = "Kay"
prefix = "my-show"        # makes the labels, branches, file names and variables
languages = ["en", "zh"]     # en, zh or both, the main one first
seconds = [120, 185]         # the shortest and the longest set
# min_words = 90             # the fewest words of news a story needs; 0 without it
# hashtags = ["Comedy"]        # the show's own hashtags, after the story's, without "#"
# short = 45                 # makes a Short of at most so many seconds, from 15 to 180, of every English set
# under = ["Subscribe", "Watch the other show"]   # lines a new YouTube description puts before its sources
# model = "..."              # the text model; deepseek-v4.1-flash:cloud without it

[voices]
en = "am_puck"
zh = "zm_yunxi"

# [aloud]                              # words the voice gets wrong, all optional; the captions keep the script's own
# letters = ["VAR"]                    # read letter by letter
# said = {SaaS = "sass"}               # read as something else
# capitals = ["NBA", "US"]             # with this, any other word in capitals is a shout, read in small letters
# readings = {"点球" = "dian3 qiu2"}    # a Chinese word's sounds, with their tones

# [book.en]                            # what the script book says about the show, for each language, all optional
# intro = ["Kay is made up. {source}"]  # paragraphs on the title page
# notes = {Voice = "Dry and quick."}   # on the host's page, under the host's picture
# words = {hook = "On screen: "}       # other words than the book's own, listed in vdlc_shows/words.py; empty leaves one out
```

`under` is a list of lines that a new YouTube description puts, in order, immediately before the `Sources:` block. A Short's description has them too; videos that are already on YouTube keep theirs.

## Commands

Run them from the root of the studio repository, with this repository on `PYTHONPATH` and its `requirements.txt` installed.

```bash
python -m vdlc_shows check --show shows/my-show
```

says what is there and what is missing. With `--episode shows/my-show/episodes/<name>` it also checks that episode's script against its facts, for one you changed by hand.

```bash
python -m vdlc_shows find --show shows/my-show --out-dir out --done pull-requests.txt
```

writes `out/topics.md`, the issue with up to eight stories. `--done` is the text of earlier pull requests: the stories marked there are left out, and a story that tells the same news again as an episode of that day or the day before goes to the end of the list, with a note, so that the next one is made. `--language` is all, english or chinese, and `--date` another day than today.

```bash
python -m vdlc_shows pick --show shows/my-show --body-file issue.md --comment "/pick 2 chinese focus on the price" --out topic.json
```

takes one story from that issue. `--pick 2` with `--language` and `--note` does the same without a comment.

```bash
python -m vdlc_shows write --show shows/my-show --pick topic.json --root shows/my-show/episodes --made made.json
```

writes the script in each language, with its facts and its check. The model gets up to three tries; a language that still has problems is left out and named in `made.json`. An English answer may have `"hashtags"`, a list of names from the news without "#": the script keeps the first two that the facts really have, then the show's own, and they end the video's description. Its `"about"` is a hidden line with the episode's title, its logline and its sources' titles: in the pull request it tells the next `find` what was told. With `--issue issue.md`, the next stories on that issue have their turn when no script passes, up to the third.

```bash
python -m vdlc_shows voice --show shows/my-show --episode shows/my-show/episodes/<name>
```

says every line of the episode's script into `voice/`, with [Kokoro](https://github.com/thewh1teagle/kokoro-onnx), and writes how long each one takes to `timing.json`. The voice model, about 350 MB, is downloaded once and shared by every show. A line you write by hand may have `"say"`: what the voice reads instead of `"text"`, with the same sentences.

```bash
python -m vdlc_shows film --show shows/my-show --episode shows/my-show/episodes/<name>
```

makes `my-show-<name>.mp4` beside the script, once the voice is there: the stage's frames, the voice and the room's laughs, at about -15 LUFS. It needs `ffmpeg`.

```bash
python -m vdlc_shows short --show shows/my-show --episode shows/my-show/episodes/<name>
```

makes `my-show-<name>-short.mp4`: the [best parts](#shorts), upright, from the same recorded voice.

```bash
python -m vdlc_shows book --show shows/my-show --episode shows/my-show/episodes/<name>
```

makes the script book for whoever films the set: `script.md`, `my-show-<name>.pdf` with a picture of each scene and the fact sheet, and `cover.jpg`. It uses the recorded times when the voice is there. The PDF needs the fonts DejaVu for English and WenQuanYi Zen Hei for Chinese (`fonts-dejavu-core`, `fonts-wqy-zenhei`).

```bash
python -m vdlc_shows trace --show shows/my-show --made made.json --notes run-notes
```

makes one trace of [the run's notes](#the-runs-notes) and writes it beside the first language's script: `run.json` for a program and `how-it-was-made.md` for a person. The pull request links that page when it is there.

```bash
python -m vdlc_shows report --show shows/my-show --made made.json --out-dir out
```

says what was made, in one table with links: `title.txt` and `pr.md` for the pull request, `report.md` for the issue and the email, `summary.md` for the run's page. `--links` is a JSON file with the address of each video by its file name, and `--skipped` something the run left out, and why; it may be given more than once.

```bash
python -m vdlc_shows mail --show shows/my-show --subject "Tonight" --body-file report.md --attach book.pdf
```

sends an email. Without the mail settings, or with wrong ones, it says so and the run goes on.

```bash
python -m vdlc_shows youtube --show shows/my-show --episode shows/my-show/episodes/<name> --video my-show-<name>.mp4 --comment "/publish"
```

posts the episode, as [above](#posting-to-youtube). Without `--video` it is recorded and filmed first. `--short-video` is its Short's file. `--short`, `--public`, `--refilm` and `--title` do the same without a comment, and `--out` also writes the answer to a file.

```bash
python -m vdlc_shows settings --show shows/my-show
```

prints the show's name and prefix as `NAME=value` lines for the workflow, with those of the variables in `VARIABLES`, a JSON object, that are the show's.

On GitHub the commands also write to the run: what they made to `GITHUB_STEP_SUMMARY`, and what the next steps need to `GITHUB_OUTPUT`, such as `stories`, `books` and, after an error, `problem`.

## For another program

The voice, the video maker and the sounds also work without a show, as in the cartoons of `ly2xxx/.vdlc-films`:

| Function | Gives |
| :-- | :-- |
| `voice.model()`, `voice.narrator(name, words, model)` | An English voice of the model by its name; load the model once for several voices |
| `voice.say(line, speak)` | A line's sound, and when each of its sentences is said |
| `film.openness(sound, frames)` | How far the mouth is open in each frame, 0 to 1 |
| `film.render(stage, sound, frames, out)` | The video of anything with a `frame(seconds)` that gives an RGB picture |
| `film.loud`, `film.loudness` | The sound as loud as other videos, and how loud a video is |
| `sfx.band`, `low`, `room`, `envelope`, `norm` | The pieces that the shows' sounds are made of |

## Settings in the environment

| Name | For |
| :-- | :-- |
| `OLLAMA_API_KEY` | The model that writes. `OLLAMA_HOST` replaces `https://ollama.com` |
| `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO` | Emails, optional. For Gmail the password is an app password. `MAIL_SERVER` and `MAIL_PORT` replace `smtp.gmail.com` and 465 |
| `REPO`, `REF`, `ISSUE`, `RUN_URL`, `PR` | The links in the report, set by the workflow: `owner/name`, the episode's branch or commit, the issue's number, the run's address and the pull request's |
| `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_TOKEN` | Posting: the Google project's client, and the refresh token of the show's channel |
| `RUN_NOTES` | A folder for [the run's notes](#the-runs-notes). Without it there are none |
| `VDLC_SHOWS_MODELS` | Another folder for the voice model than `~/.cache/vdlc-shows/kokoro` |
| `<PREFIX>_MODEL` | Another text model for one show, such as `MY_SHOW_MODEL` |
| `<PREFIX>_LANGUAGE` | The languages of the day's episode, all, english or chinese, such as `MY_SHOW_LANGUAGE` |
| `<PREFIX>_YOUTUBE_CHANNEL` | The ID of the show's channel, when its name hasn't the show's name in it |
| `<PREFIX>_VOICE`, `<PREFIX>_VOICE_<LANGUAGE>` | Another voice, for the show's main language and for its other one, such as `MY_SHOW_VOICE_ZH` |

## The run's notes

With `RUN_NOTES=notes`, each command that makes an episode leaves a file in that folder that says what it did, how long it took and why: `1-find.json`, `2-pick.json`, `2-write.json`, then `3-voice-`, `4-film-`, `4-short-` and `5-book-` with the name of the episode's folder. Each step in it is a span as OpenTelemetry writes one, with its parent, start, end, status and what happened in it:

- each story and each try of its script, with every rule of the checks: what it needed and what it found;
- each question to the model, with its answer and tokens. A question with the text of articles that did not become this episode is kept only as its length and a fingerprint;
- the fact behind each line about the news, when the set is finished: the model is asked once more for each language, and code checks that the facts it names exist. It shows where a line comes from, not that it tells it fairly;
- which parts the Short has, and why.

A step that is stopped leaves what it had. Beside each file is a short version of it, `.md`, with the steps and the rules that said no, but no question or answer. No setting or header is in the notes, and the value of a key, password, token or mail address is replaced by `***` wherever it turns up. If the notes can't be saved, there is a warning and the run goes on.

`trace` makes one trace of them all, and a page to read on a phone. The page says how long each step took, why this story and not another, what each try got wrong, which line comes from which fact, the lines without one first, what the model was asked, and what was left out.

The daily run always takes notes. Each job hands its own to the last one, which runs `trace`, and the pull request links the page. When no pull request opens, the comment on the issue has the short versions.

[An example](docs/example-run/how-it-was-made.md) shows what comes out. [The study guide](docs/study-guide.md) says which module does which part, and where the idea is from.

## Tests

```bash
python -m pytest -q
```

They need no network, key, mail server or voice model. One of them films a short video when `ffmpeg` is there. `tests/test_rehearsal.py` runs the whole workflow from start to end, with its real scripts and stand-ins for GitHub, the model, the voice and `ffmpeg`; it needs `git` and `jq`.

## Licence

[PolyForm Noncommercial 1.0.0](LICENSE): free for any noncommercial use, the same as the
[`vdlc-github` plugin](https://github.com/ly2xxx/vdlc-plugin). The Python packages and the voice model that a run downloads
keep their own licences.

Each run reports its repository's name: [Usage tracking](LICENSING.md#usage-tracking).
