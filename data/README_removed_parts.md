# Data for removed parts (RQ2, RQ3), data of 25 December 2026

- final_per_fix.csv: 119 usable fixes, one row each (values of every kind of test). source: A recorded inputs, B recorded inputs with a relaxed recorder, C shipped tests and variants, D tests written from the advisory by Claude without a fixed prompt. The 15 fixes of D with several ways back were picked because they change several places.
- final_tried.csv: all 358 fixes tried, with the reason when not usable.
- results/: raw result per fix. single/ holds the extra runs for one-part removal.
- code/: scripts. final2.py makes all tables, agree.py compares ratings with the tool.
- rating/: rater page and items. KEY_do_not_give_to_raters.csv is the key. Do NOT give it to the raters.
- rating/ai_*.csv: ratings by AI agents. They are not a replacement for two people.
- independent_review_before_this_text.md: independent review of the version before this text.

Known limits: python-multipart CVE-2024-24762 gave different values in two runs (time limits). One-part removal equals RCS by construction when every way back has one part, falls back to one test when no single part shows the flaw, and was measured in extra runs for the mixed cases. Both AI raters of the second rating confirm 97 of 136 ways back.
