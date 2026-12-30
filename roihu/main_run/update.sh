#!/bin/bash
# sets the test answers of DeepSeek, GLM and Qwen aside. gpt-oss-120b is not touched, also while its job runs
cd "$(dirname "$0")"
for M in dsv4-flash glm53-flash qwen38-27b; do
  if [ -d "answers/$M" ] && [ ! -e "discarded_test_answers/$M" ]; then mkdir -p discarded_test_answers; mv "answers/$M" "discarded_test_answers/$M" && echo "$M: test answers set aside"; else echo "$M: nothing to set aside"; fi
done
sha256sum --quiet -c SHA256 && echo "UPDATE DONE"
