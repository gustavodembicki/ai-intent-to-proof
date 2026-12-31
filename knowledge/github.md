# Git and GitHub Workflow

## Authorization

- Branches, commits, pushes, pull requests, comments, reviews, tags, and releases are side effects. Perform only those authorized by the request or the approved contract.
- Never rewrite published history, force-push, delete branches or tags, bypass hooks, or discard changes without explicit authorization for that action. If a force push is authorized, use lease protection.
- Never change Git configuration, or weaken CI, branch protection, or required checks, to work around a problem.

## Before acting

- Follow repository rules for branches, commits, pull requests, and CI.
- Inspect status, the current branch, and the full diff. Preserve unrelated and user-authored changes, and stage exact intended paths.
- Remove secrets, debug output, and accidental artifacts.

## Commits and pull requests

- Keep each commit focused; explain why in the message when it is not obvious. Never claim tests that did not run.
- Write the pull request description with the report below.
- After publishing, report CI exactly — passing, failing, pending, or skipped. Work is not ready until required checks pass.
- Do not merge, close, release, or resolve another person's conversation unless requested.

## Pull request report

Use this structure for every pull request description. When the repository's own template takes precedence, place the same content under its headings rather than dropping any of it.

Write it for a person who has not seen the work: they must understand what changes for them, see it working, and be able to validate it themselves, without expanding anything.

    ## What changes for you
    One to three lines in plain words: what was wrong or missing and what is different now. Link the issue or contract intent.
    Then the demos from `delivery.md`, executed in this session, before and after: screenshots, terminal captures, or a command with its real output.

    ## How to validate it
    Numbered steps from a clean checkout: commands to copy and paste, and what to do or open.
    **Good:** what the reviewer should see. **Bad:** what means it does not work, so do not merge.

    ## Where to look in the diff
    The one or two files that hold the change, and what the rest is. For high-risk changes, the lines to read closely.

    ## Impact and risks
    One line per material effect on behavior, compatibility, data, performance, or security; or "None" with the reason. Include the projected monthly cost when the change adds recurring cloud usage.
    **Not verified / risks:** what was not proven and residual risks; or "None".
    **CI:** passing, failing, pending, or skipped.

    ## Architecture
    ### Before
    ```mermaid
    flowchart LR
      ...
    ```
    ### After
    ```mermaid
    flowchart LR
      ...
    ```

    ## How it was checked
    A short list, one line per acceptance criterion: what was run and what it showed, including failures and regression checks.

    <details><summary>Rationale and alternatives</summary>

    Why this approach, and alternatives rejected when material.

    </details>

    <details><summary>Rollout, rollback, and cost assumptions</summary>

    Rollout, rollback, and migration steps, and the assumptions behind any projected cost. Omit when there is nothing to say.

    </details>

- Run the validation steps exactly as written before publishing them. If one cannot be run here, say so next to it. Name any step that costs money or touches real data.
- "Run the tests" is not a validation step on its own: CI already does that. When no behavior can be shown, say why and give the closest check a person can make.
- Never put the demos, the validation steps, what was checked, risks, unverified items, failures, or CI status inside `<details>`; concision must not hide them.
- Include the Architecture section only when components, flows, boundaries, or data ownership change. Draw the same scope before and after so the two diagrams compare directly, and keep them small. Omit the section otherwise; never add a diagram for its own sake.
- Keep it short: trim the demos and drop empty optional sections. Never claim a result in the report that did not happen.
