<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/usage-tracking.md#rules-for-every-piece,docs/usage-tracking.md#facts-the-plan-must-not-guess,docs/usage-tracking.md#piece-1@62bd74b -->
# Intent: Every show run reports its repository

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The licensor of the VDLC engine cannot see how widely it is used or which repositories run it, so the record of adoption and license contact is incomplete. Users also have no clear notice that a run reports the repository's name, making the condition of use unclear. This piece adds that visibility and the matching notice.

## Outcome
Every run of the show workflow that does something reports exactly once with only the repository name (`owner/repo`) and `vdlc`, and reporting never stops a run. Users can read what is sent in `LICENSING.md`, the README and the workflow they copy; posting to YouTube reports nothing. The notice and the reporting step land together, with `LICENSING.md` on the default branch no later than the first ping.

## Done when
- `LICENSING.md` is on the default branch before the first ping with the approved usage-tracking text, naming `owner/repo`, `vdlc`, "Nothing else is", "private repository", and "can't be turned off".
- The README's Licence section adds the sentence linking `LICENSING.md#usage-tracking`, and `templates/show.yml`'s opening comment names that notice.
- Each `daily`, `pick`, `by hand` and `quiet` rehearsal run sends exactly one ping whose JSON body is `{"repository": "owner/studio", "product": "vdlc"}`, with `--max-time 10` and a single attempt; the run where the ping fails logs the warning and goes on.
- The reporting step is the first step of `find` and of `write` (with the `write` condition for a skipped `find`), both scripts and URLs are the same, it names no secret, and no other job uses `PING_URL`.
- Tests use a stand-in `curl` first in `PATH` so they never send a real ping; the new project, workflow and rehearsal checks pass, and `vdlc-github-youtube.yml` is unchanged.
- The existing tests still pass.

## Not in scope
A switch to turn reporting off, retries, counting each workflow apart, the endpoint itself, any data beyond the repository name and product `vdlc`, and any reporting from `vdlc-github-youtube.yml`.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/usage-tracking.md#rules-for-every-piece`
- `docs/usage-tracking.md#facts-the-plan-must-not-guess`
- `docs/usage-tracking.md#piece-1`

