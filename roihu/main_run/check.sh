#!/bin/bash
# checks everything before GPU time is used. on the GPU login node:  bash check.sh
cd "$(dirname "$0")"; HERE=$(pwd); A=${ACCOUNT:-project_2022146}; F=0; ok() { echo "  ok    $*"; }; bad() { echo "  FAIL  $*"; F=1; }
echo "billing account $A, folder $HERE"
[ "$(uname -m)" = aarch64 ] && ok "GPU login node" || bad "this is not the GPU login node"
mkdir -p logs answers && touch .w 2>/dev/null && rm -f .w && ok "folder is writable" || bad "cannot write to $HERE"
[ "$(cat prompts_tests.jsonl | wc -l)" = 21 ] && [ "$(cat prompts_edits.jsonl | wc -l)" = 452 ] && sha256sum --quiet -c SHA256 2>/dev/null && ok "prompts are complete and unchanged" || bad "prompts or scripts were changed: unzip again"
[ -x venv/bin/python ] && ( source load.sh module && python -c "import vllm" ) >/dev/null 2>&1 && ok "vLLM of the CSC module" || bad "vLLM module: run  bash setup.sh"
( source load.sh tse && cd "$HERE" && python -c "import vllm" ) >/dev/null 2>&1 && ok "vLLM of the TSE study (for GLM and DeepSeek)" || bad "TSE environment cannot be loaded"
for M in ${MODELS:-$(python3 -c "import json;print(*json.load(open('models.json'))['default'])")}; do R=$(python3 gen.py $M --where 2>&1 | tail -1); case "$R" in OK*) ok "$M ${R#OK }";; *) bad "$M: $R";; esac; done
for G in 1 4; do sbatch --test-only --account=$A --partition=gpumedium --gres=gpu:gh200:$G --cpus-per-task=$((72*G)) --time=10:00:00 --wrap true >/dev/null 2>&1 && ok "Slurm accepts $G GPU(s) on $A" || bad "Slurm refuses $G GPU(s) on $A (see: csc-projects)"; done
[ $F = 0 ] && echo "CHECK PASSED" || echo "CHECK FAILED: send me the FAIL lines"
