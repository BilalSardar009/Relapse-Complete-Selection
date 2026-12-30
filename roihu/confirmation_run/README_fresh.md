# Fresh test on Roihu (TDSC)
Billed to project_2022146. The models only write answers. Nothing they write is executed on Roihu.

GPU login node, one command at a time, in the folder `tdsc-models` that you already have:
1. `unzip -o tdsc-fresh.zip`  (adds files, changes none of the old ones)
2. `bash fresh_setup.sh`  must end with FRESH SETUP DONE
3. `bash fresh_smoke.sh`  short test, 4 jobs
4. `bash fresh_status.sh`  send me this output before the full runs
5. `bash fresh_submit.sh`  7 jobs
6. `bash fresh_status.sh`  until every line says COMPLETE. If a job ran out of time, run step 5 again; finished answers are kept
7. `bash fresh_pack.sh`  makes `tdsc-fresh-answers.zip`. Send this file back
Please do not change prompts, rules or answers.
