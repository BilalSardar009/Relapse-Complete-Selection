#!/bin/bash
# run once after unzipping into tdsc-models: checks the files and that the three new models can be found
cd "$(dirname "$0")"; sha256sum --quiet -c SHA256_fresh || exit 1
for M in qwen38-flash-next nemotron35-30b granite33-8b; do python3 gen.py $M --where; done
[ -f models.json ] && [ -f load.sh ] && [ "$(wc -l < prompts_fresh.jsonl)" = 452 ] && echo "FRESH SETUP DONE"
