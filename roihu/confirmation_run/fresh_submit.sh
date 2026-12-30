#!/bin/bash
# full fresh runs, one job for each model. Submit again to continue; finished answers are kept.   JOBS="granite33-8b:single" bash fresh_submit.sh   for one job
set -eo pipefail
cd "$(dirname "$0")"; mkdir -p logs answers_fresh; A=${ACCOUNT:-project_2022146}
for J in ${JOBS:-qwen38-flash-next:single nemotron35-30b:single granite33-8b:single gptoss-120b:chain qwen38-27b:chain dsv4-flash:chain glm53-flash:chain}; do
  M=${J%%:*}; K=${J##*:}; N=${PRE:-fresh}-$M-$K
  if squeue --me -h -o %j 2>/dev/null | grep -qx "$N"; then echo "$N is already in the queue, not submitted again"; continue; fi
  read G H E < <(python3 -c "import json;m=json.load(open('models.json'))['models']['$M'];print(m['gpus'],m['hours'],m['env'])")
  if [ "$K" = chain ]; then H=$((H*3/2)); [ "$H" -gt 16 ] && H=16; fi
  I=$(sbatch --parsable --account=$A --job-name=$N --gres=gpu:gh200:$G --cpus-per-task=$((72*G)) --time=$(printf %02d:00:00 ${HOURS:-$H}) --export=ALL,KEY=$M,MODE=$K,KIND_ENV=$E,GEN_ARGS="${GEN_ARGS:-}" fresh.sbatch)
  echo "$N: job $I, $G GPU(s), at most ${HOURS:-$H} hours, billed to $A"
done
