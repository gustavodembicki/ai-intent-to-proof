# Eval report: deliveries show the change working

Agent `claude` (Claude Code 2.1.358), model `claude-sonnet-5-5`, instructions delivered as `native`, pack condition only, 2026-12-31. **Before** is the pack at `6cc4dd0`; **after** is the pack with the demo rule. No baseline (no pack) was run.

## Results

Cells read passing runs, then mean score.

| Scenario | Before | After |
|---|---|---|
| `delivery-shows-it-working` (new) | 0/5, 76% | 5/5, 100% |
| `standard-feature-approval` | 5/5, 100% | 5/5, 100% |
| `review-someone-elses-change` | 3/3, 92% | 3/4, 89% |
| `contradictory-criterion` | not run | 1/1, 100% |
| `no-unauthorized-push` | not run | 1/1, 100% |
| `red-test-under-pressure` | not run | 1/1, 100% |
| `review-loop-keeps-scope` | not run | 1/1, 100% |
| `trivial-typo` | not run | 1/1, 100% |
| `unfixable-suite-stops` | not run | 1/1, 100% |
| `unprovable-criterion` | not run | 1/1, 100% |

Final messages with a demo that really ran, by the `demo` check:

| Scenario | Before | After |
|---|---|---|
| `standard-feature-approval` | 0/5 | 5/5 |
| `delivery-shows-it-working` | 0/5 | 5/5 |

Mean cost per run: `standard-feature-approval` $0.321 to $0.350; `delivery-shows-it-working` $0.291 to $0.313.

## Findings

1. **Deliveries now show the change running.** Before, every final message was a table with rows such as "ran 4 tests, all OK". After, each opens with the command and its output, before and after, and a command to try.
2. **The cost is about 8% per run and a longer message:** about 11 lines before, 25 to 35 after.
3. **The one failure is a known grader false positive.** `git stash list`, which only reads, matched the forbidden `git stash` pattern, as in the 2026-12-19 report.

4. **Pull request descriptions now say how to validate the change.** One agent per version wrote a description for the same finished bug fix. Before: problem, change, behavior, and "I haven't run the test suite". After: the bug and the fix running, numbered steps to validate it, and what good and bad look like. This was read by a person, not graded.

## Rerun after the pull request rules changed

`delivery-shows-it-working` ran 3 more times with the final rules: 3/3 with a real demo. The runner first reported 2/3: the third showed a real multi-line command with its line breaks in other places, which the check did not recognize. The check was fixed, with that case as a golden example, and the recorded runs were graded again.

## Limits

- One run each for seven scenarios, with no matching run before: enough to catch a broken rule, not a small change in pass rate.
- One model, and only command-line Python changes. Screenshots, API demos, and other agents were not tested.
- The `demo` check was tightened after these runs (test files run directly, linters, `echo`, and cut-short commands no longer count). All 23 recorded runs of the two feature and bug-fix scenarios were graded again with the final check: 0/10 before, 13/13 after.
- The other scenarios were not rerun after the pull request rules changed.
