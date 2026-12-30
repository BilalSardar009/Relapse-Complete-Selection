#!/bin/bash
# short test: three answers from each new model and two rounds for three fixes from gpt-oss
cd "$(dirname "$0")"; PRE=fsmoke HOURS=1 GEN_ARGS="--limit 3" JOBS="qwen38-flash-next:single nemotron35-30b:single granite33-8b:single gptoss-120b:chain" bash fresh_submit.sh
