# Maintenance edits (RQ4)

| File or folder | Content |
|---|---|
| `RULES.txt`, `RULES_fresh.txt`, `FROZEN*.sha256` | rules and the hashes of the moment when they were fixed |
| `answers.zip`, `confirmation_run/answers.zip` | every answer of the models |
| `discarded_short_test_answers` | answers of the short trials, which were set aside and not used |
| `judge_results.jsonl`, `confirmation_run/judge_results.jsonl` | verdict of the judge for each edit |
| `edit_details_recorded_inputs` | for each edit, the numbers of the inputs that show the loss (see `../test_pools`) |
| `edit_details_tests` | the same for fixes that are judged by whole tests |
| `readings`, `confirmation_run/class6.json` | what the reading of each lost edit decided |
| `weaker_versions` | the family of weaker versions of each fix |
| `further_analyses/standard_mutation` | the versions made by standard mutation. They depend only on the fix, so the confirmation run uses the same files |
| `confirmation_run/cmp6.txt`, `cmpw2.json` | comparison of the selected tests |

In `edit_details_*`, tasks `r2`, `r4` and `r6` are the states of a chain after that round.
