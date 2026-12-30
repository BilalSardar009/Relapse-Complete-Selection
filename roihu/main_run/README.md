# Open-model runs for the TDSC paper (Roihu)

Four models answer two sets of prompts with three seeds. Everything is billed to project_2022146.
- tests: regression tests for 21 fixes from one fixed prompt (63 answers for each model)
- edits: ordinary maintenance of the fixed code of 113 fixes, four tasks (1,356 answers for each model)

The models only write answers. Nothing they write is executed on Roihu.

On the GPU login node, in the unzipped folder, one command at a time:
1. `bash setup.sh` ends with SETUP DONE
2. `bash check.sh` ends with CHECK PASSED
3. `bash smoke.sh` starts a short test of each model
4. `bash status.sh` shows the state. After the test, each model has 2 tests and 2 edits
5. `bash submit.sh` starts the full runs
6. `bash status.sh` until each model is COMPLETE. If a job ran out of time, run `bash submit.sh` again; finished answers are kept
7. `bash pack.sh` makes `tdsc-answers.zip`. Send this file back

One model only: `MODELS="glm53-flash" bash submit.sh`. All models that you can read: `bash find_models.sh`.
Further models in models.json: qwen38-flash-next, nemotron35-30b, granite33-8b.
Please do not change the prompts, the rules or an answer.
