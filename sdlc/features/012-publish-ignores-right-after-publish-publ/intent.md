<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea@85c5eac -->
# Intent: Ignore sentence punctuation after /publish commands

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
People who reply to an episode pull request often write normal sentences, so a publishing command can be followed immediately by punctuation. Today replies such as `/publish short public.` are not read as the public-Short request; the trailing punctuation is treated as a title or stops a command word from being recognized. That produces surprising publish results and makes reviewers retry or clean up YouTube metadata.

## Outcome
Publishing replies recognize `/publish`, `public`, `short`, and `refilm` even when immediately followed by `.`, `,`, `;`, `:`, `!`, or `?`; for example, `/publish short public.` means the same as `/publish short public` and does not create a title from the punctuation. The same rule applies in `vdlc_shows/youtube.py` and the workflow shell used by `.github/workflows/vdlc-github-youtube.yml`, and `README.md` documents the accepted replies.

## Done when
- A reply exactly `/publish short public.` is interpreted as the same request as `/publish short public`, with no custom title taken from the trailing punctuation.
- A reply with one of `. , ; : ! ?` immediately after `/publish`, `public`, `short`, or `refilm` recognizes that command word as if the punctuation were absent.
- The Python publishing parser and the workflow shell parser agree on those cases.
- `README.md` shows that sentence punctuation immediately after these command words is ignored.
- The existing tests still pass.

## Not in scope
- Changing title handling outside punctuation immediately after `/publish`, `public`, `short`, or `refilm`.
- Ignoring punctuation elsewhere in a custom title.
- Changing YouTube upload, privacy, short-selection, refilm, or first-comment behavior.
- Supporting punctuation beyond `. , ; : ! ?`, or changing other reply commands such as `/pick`.

## Open questions
- The idea does not say whether several punctuation marks in a row should be ignored. Assumption: one or more of the listed marks immediately after a command word are ignored.
- The idea says “in the shell twice too” but does not name the paths. Assumption: both shell parsing locations are within `.github/workflows/vdlc-github-youtube.yml` and must match the Python parser.
- The idea does not say whether punctuation after a custom title should be stripped. Assumption: no; only punctuation immediately following the command words is ignored, and title text is otherwise unchanged.
- The idea does not explicitly say whether a bare `/publish.` is valid. Assumption: yes, it is treated the same as `/publish`.

## Read with this
The idea names these files. Follow them where they are more exact than this intent.
- `tests/test_youtube.py`
- `tests/test_youtube_workflow.py`

