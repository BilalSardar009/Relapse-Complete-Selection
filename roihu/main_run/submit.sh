#!/bin/bash
# all prompts, one job for each model. Submit again to continue; finished answers are kept.   MODELS="glm53-flash" bash submit.sh   for one model
set -eo pipefail
cd "$(dirname "$0")"; mkdir -p logs answers; A=${ACCOUNT:-project_2022146}
for M in ${MODELS:-$(python3 -c "import json;print(*json.load(open('models.json'))['default'])")}; do
  if squeue --me -h -o %j 2>/dev/null | grep -qx "tdsc-$M"; then echo "$M is already in the queue, not submitted again"; continue; fi
  read G H E < <(python3 -c "import json;m=json.load(open('models.json'))['models']['$M'];print(m['gpus'],m['hours'],m['env'])")
  J=$(sbatch --parsable --account=$A --job-name=tdsc-$M --gres=gpu:gh200:$G --cpus-per-task=$((72*G)) --time=$(printf %02d:00:00 ${HOURS:-$H}) --export=ALL,KEY=$M,KIND_ENV=$E,GEN_ARGS= gen.sbatch)
  echo "$M: job $J, $G GPU(s), at most ${HOURS:-$H} hours, billed to $A"
done
