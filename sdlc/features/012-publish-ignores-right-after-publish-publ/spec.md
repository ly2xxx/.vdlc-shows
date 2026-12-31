<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md@bcb380b -->
## Summary
The YouTube publishing reply parser will ignore one or more sentence punctuation marks (`.`, `,`, `;`, `:`, `!`, `?`) immediately after `/publish`, `public`, `short`, or `refilm`, so replies such as `/publish short public.` mean the same as `/publish short public`. The same rule is applied by the inline shell parsing in `.github/workflows/vdlc-github-youtube.yml` and documented in `README.md`; all other publish and title behavior is unchanged.

## Behaviour
1. Given `asked("/publish.")` in `vdlc_shows/youtube.py`, when parsed, then it returns the same `Asked` as `asked("/publish")`, with no custom title taken from the `.`.
2. Given any comment equal to a command-only comment with exactly one of `. , ; : ! ?` immediately after `/publish`, `public`, `short`, or `refilm`, when parsed by `asked`, then it returns the same `Asked` as the command-only comment with that mark removed.
3. Given any comment equal to a command-only comment with two or more consecutive `. , ; : ! ?` marks immediately after one of those command words, when parsed by `asked`, then all those consecutive marks are ignored and the result is the same as the command-only comment with them removed.
4. Given `/publish public. A title`, when parsed by `asked`, then it returns the same `Asked` as `/publish public A title`.
5. Given `/publish public A title.`, when parsed by `asked`, then the custom title remains `A title.`; punctuation after a custom title is not stripped.
6. Given `/publish short public.` and a workflow fixture with only the Short artifact, when the `"Get the episode and its video"` step runs, then it succeeds with the same `folder` and `short` outputs as `/publish short public`, with no `video` output.
7. Given `/publish refilm.` and a workflow fixture with no video artifact, when the `"Get the episode and its video"` step runs, then it succeeds with the same `folder` and `film=true` output as `/publish refilm`.
8. Given a table of comments covering each listed mark after each of `/publish`, `public`, `short`, and `refilm`, when both `asked` and the workflow shell parsing in `.github/workflows/vdlc-github-youtube.yml` read the same comment, then the workflow’s `film` and `short` decisions match the request the Python parser reports after removing the ignored punctuation.
9. Given an empty comment, when parsed by `asked`, then it returns an `Asked` with no command requested and no custom title.
10. Given `README.md`, when read, then its `## Posting to YouTube` section states that `. , ; : ! ?` immediately after `/publish`, `public`, `short`, or `refilm` is ignored.

## Interfaces
### `vdlc_shows/youtube.py`
- Change the behavior of the existing `asked(comment: str) -> Asked`. The signature and return type stay unchanged; no new public name or field is required.

### `.github/workflows/vdlc-github-youtube.yml`
- No new step, action, environment variable, or output. The inline shell that matches command words from `COMMENT` and writes the existing step outputs (`folder`, `video`, `short`, `film`, `problem`) must apply the same punctuation rule. The known existing shell parser is the `run` script of the step named `"Get the episode and its video"`; any other inline shell command-word matching in this workflow must use the same rule. Existing step names, environment names, and output names stay unchanged.

### `README.md`
- Update the `## Posting to YouTube` section to document that sentence punctuation immediately after `/publish`, `public`, `short`, or `refilm` is ignored. No code interface changes.

## Out of scope
- Changing title handling outside punctuation immediately after `/publish`, `public`, `short`, or `refilm`.
- Ignoring punctuation elsewhere in a custom title.
- Changing YouTube upload, privacy, short-selection, refilm, or first-comment behavior.
- Supporting punctuation beyond `. , ; : ! ?`.
- Changing other reply commands such as `/pick`.

## Open questions
- The intent does not say whether several punctuation marks in a row are ignored. Assumption: one or more consecutive listed marks immediately after a command word are ignored.
- The intent says “in the shell twice too” but does not name both locations. Assumption: both are inline shell parsing within `.github/workflows/vdlc-github-youtube.yml`; no new shell entry point is added, and both must match the Python parser.
- The intent does not say whether punctuation after a custom title is stripped. Assumption: no; only punctuation immediately following the command words is ignored, and title text is otherwise unchanged.
- The intent does not explicitly say whether a bare `/publish.` is valid. Assumption: yes, it is treated the same as `/publish`.
- The facts do not show the fields of `Asked`. Assumption: the existing `Asked` representation is unchanged; only the parsed values change.
