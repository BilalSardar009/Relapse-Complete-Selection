# Relapse-Complete Selection

**A merged security fix can come undone while every test still passes.** This repository contains the method that selects tests against this, and all data of the study.

![Overview of the approach](docs/assets/fig/overview.png)

- **REC** (Relapse Entry Coverage) is the probability that the tests fail at the moment the vulnerability first returns.
- **RCS** (Relapse-Complete Selection) searches for the smallest ways back and selects a few tests that catch them, with a bound on what remains silent.
- **RCS-W** also covers weaker versions of the fix, which is what language models mostly produce when they maintain code.

The [project page](https://bilalsardar009.github.io/Relapse-Complete-Selection/) lets you undo a fix yourself and browse the real losses.

## Main results

| Question | Result |
|---|---|
| Does one fail-to-pass test protect a fix with several ways back? (43 fixes) | mean REC 0.65, line coverage 0.92, one-part removal 0.95, RCS 0.98 with 2.9 tests |
| How often do language models lose a fix? | 134 of 8,718 single edits by seven models, 86 of 1,356 chains after six rounds, 57 of 113 fixes at least once |
| Which tests notice it? Three new models, rules fixed in advance (37 losses, 28 pairs) | RCS-W 0.89, standard mutation 0.85, combination of simple methods 0.76, with as many tests |
| The same for chains of six rounds (55 losses, 39 pairs) | RCS-W 0.80, standard mutation 0.74, combination 0.67 |

The gain of RCS-W over the combination is 0.13 [0.04, 0.27] and 0.13 [0.03, 0.26]. The gain over standard mutation is small and not certain in either part alone.

![Losses that the selected tests miss](docs/assets/fig/detection.png)

## Where to find what

| Folder or file | Content |
|---|---|
| `data/final_per_fix.csv` | values of the 119 usable fixes for every method |
| `data/final_tried.csv` | all 358 fixes that were tried, with the reason when one was excluded |
| `data/code` | the prototype: parts of a fix, states, RCS, judge |
| `data/results` | raw result of each fix |
| `data/test_pools` | the pools of recorded inputs of 93 fixes and the generated tests of 26 fixes |
| `data/state_records` | every executed state of 42 fixes with the tests that fail in it |
| `data/maintenance_edits` | rules, prompts, answers of the models, verdicts for each edit and input, readings, scripts |
| `data/maintenance_edits/RULES_fresh.txt` | rules of the confirmation run, fixed before its first answer |
| `data/maintenance_edits/confirmation_run` | its answers, verdicts, comparison (`cmp6.txt`) and scripts |
| `data/bypassed_fixes`, `data/bypassed_fixes_second_stage` | fixes that were later bypassed, both stages |
| `data/fixed_prompt_run`, `data/second_sample` | the run with a fixed prompt and the second sample |
| `data/rating` | sheets of the two human raters and the agreement |
| `data/logs` | outputs of the scripts that judged fixes and edits |
| `analysis` | scripts that make the figures and tables |
| `roihu` | kits for the runs of the open models on the Roihu supercomputer (CSC, Finland), and the logs of all jobs in `roihu/logs` |
| `docs` | the project page, without external dependencies |

`FROZEN*.sha256` files contain the hashes of rules and scripts at the time when they were fixed. The scripts contain the paths of the machine on which they ran (`/home/claude/...`), so adapt these before you run them again.

## Safety

All vulnerabilities in the data are public and fixed. The inputs serve to test whether a fix still holds. Answers of language models are untrusted code. Run them only in an isolated environment.

## Authors

Bilal Sardar, Ankit Agrawal, Prabhat Kumar and A.K.M. Najmul Islam, Software Engineering, LUT University, Lappeenranta, Finland. The code is under the MIT licence. Code of the studied projects keeps its own licence.
