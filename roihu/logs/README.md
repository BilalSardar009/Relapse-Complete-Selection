# Logs of the generation jobs on Roihu

Output of all 29 jobs that ran the open models on 28 and 29 December 2026. The number at the end of a name is the job number.

- `tdsc-*`: first run and main run, with short trials and repeated jobs
- `fsmoke-*`: short tests before the confirmation run, whose answers were set aside
- `fresh-*`: the seven jobs of the confirmation run

Two jobs did not finish. `tdsc-qwen38-27b-4359627` reached its time limit and was continued by later jobs, which keep finished answers. `fsmoke-qwen38-flash-next-single-4389657` failed because the downloaded model lacked its chat template, as noted in `RULES_fresh.txt`. The user name and the addresses of the compute nodes were replaced by `USER` and `NODE`. Nothing else was changed.
