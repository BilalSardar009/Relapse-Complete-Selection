#!/bin/bash
#SBATCH --partition=gpumedium
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --output=logs/%x-%j.out
# submitted by submit.sh or smoke.sh with KEY, KIND_ENV, the GPUs and the account
set -eo pipefail
cd "$SLURM_SUBMIT_DIR"; HERE=$(pwd)
source ./load.sh "$KIND_ENV"; cd "$HERE"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 VLLM_CACHE_ROOT=$HERE/cache/vllm TRITON_CACHE_DIR=$HERE/cache/triton XDG_CACHE_HOME=$HERE/cache/xdg PYTHONUNBUFFERED=1 VLLM_WORKER_MULTIPROC_METHOD=spawn
mkdir -p cache/vllm cache/triton cache/xdg
python -c "import vllm, sys; print('vllm', vllm.__version__, sys.executable)"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true
python gen.py "$KEY" ${GEN_ARGS:-}
