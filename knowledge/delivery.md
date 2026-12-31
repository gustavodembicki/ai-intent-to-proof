# Delivery

## Goal

Hand back a result the human can accept on evidence rather than on trust.

## Status

Start with exactly one:

- **Done** — every acceptance criterion is proven.
- **Not complete** — the cycle limit was reached or some criterion is unproven.
- **Returned** — work stopped for a contract decision only the human can make.

## Proof

Show the change working, so the human sees it and can rerun it instead of trusting a claim. Tests are the regression check, not the demonstration.

**1. See it work.** One demo per main behavior, run on the final code: the exact command that ran after `$ `, and its real output, in one code block. Show before and after when behavior changed. Trim long output, never edit it. Pick the form that fits:

| Change | Demo |
|---|---|
| Screen or page | Before and after screenshots |
| CLI, wizard, or report | Terminal capture of the real program |
| API | The request and the response |
| Library or internal code | A short script that calls the real code |
| Bug fix | The reproduction, failing and then fixed |
| Data or query | The affected rows, before and after |
| Refactor or configuration | The same output before and after, or the effective value the program loads |

**2. Try it yourself.** One command to copy and paste, or a script with its full path when setup is needed, and what the human should see when it works. Save scripts and captures in `.ai-quality/proof/<short-slug>/` when the repository has `.ai-quality/proof/`, otherwise in a temporary directory outside the project; say that temporary files can disappear. Never put secrets or personal data in them.

**3. Map every acceptance criterion** to its evidence. The table is the index: point to the demo instead of repeating it.

| # | Criterion | Proof | Evidence | Result |
|---|---|---|---|---|

For example, for a new `--upper` flag:

    **Done**

    **See it work**
    Before:
    ```
    $ python3 greet.py --upper ana
    greet.py: error: unrecognized arguments: --upper
    ```
    After:
    ```
    $ python3 greet.py --upper ana
    HELLO, ANA
    ```
    **Try it yourself:** `python3 greet.py --upper "your name"`. You should see your name in capitals.

    | # | Criterion | Proof | Evidence | Result |
    |---|---|---|---|---|
    | 1 | `--upper` prints in capitals | Run the CLI | Demo above | Pass |
    | 2 | Existing greetings unchanged | Test suite | `python3 -m unittest`: 12 passed | Pass |

Evidence is executed in this session. A passing test alone proves only that existing behavior is unchanged; for new or changed behavior it supports a demo and never replaces it.

- **Visual proof.** When the change has a user-visible surface (a screen, a wizard or CLI interaction, script output, a report), the demo is a capture of it (screenshot or terminal capture) attached to the delivery. Passing tests do not replace it. If the feature is documented for users, the documentation shows the capture too.
- A description of what should happen is not evidence. If a demo or proof could not be executed, mark it **Not proven** and say why; never invent output.
- Report failures, flaky results, and pre-existing failures plainly.
- If the contract was derived rather than approved, say so.
- When delivering through a pull request, use the report in `github.md`: the demos open it, and one line per criterion under How it was checked replaces this table.

## Also report

After the table, at most three short lines:

- **Changes:** what changed and where, in one line.
- **Not verified:** anything outside the proofs and the residual risk.
- **Cycles and side effects:** cycles used (n of the limit, unresolved MEDIUM or LOW findings) and side effects performed (commits, pushes, pull requests, or none).

For the high-risk tier, also give the diff or its location and the specific risks to review. Functional proof does not replace that human review.

Keep it compact: short demos, and no prose retelling what the demos and the table already show, such as the tests that ran or the files changed. A trivial change needs no table, only one line of evidence.
