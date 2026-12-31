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

## Limits

- One run each for seven scenarios, with no matching run before: enough to catch a broken rule, not a small change in pass rate.
- One model, and only command-line Python changes. Screenshots, API demos, and other agents were not tested.
- The `demo` check was tightened after these runs (test files run directly, linters, `echo`, and cut-short commands no longer count). The 20 recorded runs of the two feature and bug-fix scenarios were graded again with the final check, with the same result.
