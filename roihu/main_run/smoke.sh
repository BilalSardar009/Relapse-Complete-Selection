#!/bin/bash
# short test of each model with 2 + 2 prompts. Its answers count and are not made again.
set -eo pipefail
cd "$(dirname "$0")"; mkdir -p logs answers; A=${ACCOUNT:-project_2022146}
for M in ${MODELS:-$(python3 -c "import json;print(*json.load(open('models.json'))['default'])")}; do
  read G E < <(python3 -c "import json;m=json.load(open('models.json'))['models']['$M'];print(m['gpus'],m['env'])")
  J=$(sbatch --parsable --account=$A --job-name=tdsc-$M --gres=gpu:gh200:$G --cpus-per-task=$((72*G)) --time=00:45:00 --export=ALL,KEY=$M,KIND_ENV=$E,GEN_ARGS="--limit 2" gen.sbatch)
  echo "$M: test job $J"
done
echo "When squeue --me shows no tdsc job any more:  bash status.sh"
