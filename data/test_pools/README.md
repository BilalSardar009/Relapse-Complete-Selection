# Pools of tests

All vulnerabilities concerned are public and fixed. The inputs only serve to check whether a fix still holds.

## recorded_inputs
One file for each of the 93 fixes of the main sample with recorded inputs, 19,379 inputs in total. 87 of them are part of RQ4. An input is one call of a changed function. The list starts with the group from which tests are selected (`selection_inputs`), followed by the held-out group that judges (`held_out_inputs`). The position in the list, counted from 0, is the number that `maintenance_edits/edit_details_recorded_inputs` uses.

- `arguments` is the text form of the arguments, cut after 4,000 characters. `length` is the full length. Objects without a text form show only their type.
- `with_fix` and `without_fix` give the kind of result (`ret` returned, `exc` refused with an exception), and `compared` names the property that differs.
- `origin` is `carved` for a call of the project tests and `mutated` for a changed one.

The pools were rebuilt with the scripts of the study on 30 December 2026, after the experiments. For 85 of the 87 fixes of RQ4, the sizes are those of the last run of the judge. For 80 of the 93 fixes, they are also those of `final_per_fix.csv` (RQ2 and RQ3). The other 13 differ from that earlier run, because a replay has time limits and some objects depend on the clock or on temporary folders. Two fixes contain recorded clock times, so their held-out groups differ: `nltk_43aaca1b90` (7 inputs in the last run, 10 here) and `pyjwt_ba4853a75f` (31 and 30). Their held-out positions need not match the numbers in the edit details.

## generated_variants
Variants of the shipped security tests and the tests written from the advisories, for the fixes whose pool consists of whole tests. `files` holds the test files, and `fail_to_pass_tests` the names that fail without the fix and pass with it. They were generated again on 30 December 2026 with the frozen generator (`code/tv3.py`), which draws from a fixed seed for each fix.

The pools of the second sample were not kept. Its selected tests and results are in `second_sample`.
