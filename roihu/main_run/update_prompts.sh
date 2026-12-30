#!/bin/bash
# checks that the new prompts and scripts arrived. No answer is moved or removed
cd "$(dirname "$0")"; sha256sum --quiet -c SHA256 && [ "$(wc -l < prompts_edits2.jsonl)" = 368 ] && echo "PROMPT UPDATE DONE"
