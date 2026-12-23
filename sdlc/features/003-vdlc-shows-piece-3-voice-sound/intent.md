<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-3@04f4290 -->
# Intent: Voice, sound and video for VDLC shows

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
A show’s script is currently only text, so a producer must turn each episode into a watchable piece by hand: recording lines, adding reactions, timing captions and encoding video. That manual work slows daily publishing and makes it easy for the voice, captions, room sounds and cartoon to drift apart. The engine stops at the script, so a finished episode cannot yet be recorded or filmed.

## Outcome
The engine gains the voice and film stages for an episode: the script can be recorded as timed speech, with the show’s own pronunciation rules and room sounds, then rendered as the show’s video on its own stage. A producer can get a publishable episode without manually syncing audio, captions and video. The work stays show-agnostic, with show-specific words and sounds coming from the show’s folder and settings.

## Done when
- A show’s `show.toml` accepts an optional `[aloud]` table with `letters`, `said`, `capitals` and `readings`; `Show.aloud` is that table or `{}`, and anything else there is reported as a settings problem naming `aloud`.
- `python -m vdlc_shows voice --show S --episode E` records every line into `voice/<segment>-<line>.wav`, writes `timing.json` with each line’s `speech`, `voice_file` and `parts`, replaces an earlier recording first, reads a line’s `say` when given, and ends with exit code 2 and one line on a `ValueError` or `OSError`.
- `python -m vdlc_shows film --show S --episode E` writes `<prefix>-<episode>.mp4` from the timed script and the show’s stage, refuses a stage duration that does not match the sound, and leaves an earlier video untouched and no half video after a failure.
- Written lines are read through the approved `aloud` rules for money, score dashes, figures and Chinese readings while captions keep the script’s words, and every word of `timing.BEATS` has a deterministic room or cue sound.
- The voice and film tests run offline with a made-up speaker and a small script in place of ffmpeg; one real-ffmpeg film test is skipped without it, and `tests.yml` installs ffmpeg.
- The existing tests still pass.

## Not in scope
- 3D hosts, new voices, posting to video sites, the films engine (`ly2xxx/.vdlc-films`), or changes to the shows themselves.
- Changes to `check.py`, `report.py`, `mail.py`, `topics.py`, `scripts.py` or `write.py`.
- Any renamed or rewritten behaviour from the two shows’ existing voice and video code; this piece moves that behaviour into the engine.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-shows.md#rules-for-every-piece`
- `docs/vdlc-shows.md#facts-the-plan-must-not-guess`
- `docs/vdlc-shows.md#done`
- `docs/vdlc-shows.md#piece-3`

