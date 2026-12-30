#!/bin/bash
# once, on the GPU login node, about two minutes
set -eo pipefail
cd "$(dirname "$0")"; mkdir -p logs answers
[ "$(uname -m)" = aarch64 ] || { echo "Please run this on the GPU login node (roihu-gpu-login)."; exit 1; }
module load python-vllm
[ -d venv ] || python3 -m venv --system-site-packages venv
source venv/bin/activate; python fix_cutlass.py "$(pwd)/venv"
python -c "import vllm, torch; print('SETUP DONE, vllm', vllm.__version__, 'torch', torch.__version__)"
