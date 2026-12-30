# source load.sh tse|module    the two environments in which these models already ran on Roihu
if [ "$1" = tse ]; then                                         # vLLM of the TSE study: GLM and DeepSeek need it. Reading it costs no billing units.
  module purge 2>/dev/null || true; unset PYTHONPATH PYTHONHOME VIRTUAL_ENV
  export PROJECT=project_2022302; source /projappl/project_2022302/spd/spd-tse/slurm/env.sh || true
else                                                            # CSC module and the small venv made by setup.sh
  module load python-vllm >/dev/null 2>&1 || module load python-vllm
  source "${HERE:-$(pwd)}/venv/bin/activate"
fi
