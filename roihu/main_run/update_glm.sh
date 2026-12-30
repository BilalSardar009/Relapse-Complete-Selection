#!/bin/bash
# sets only the test answers of GLM aside. All other answers stay where they are
cd "$(dirname "$0")"; N=discarded_test_answers/glm53-flash_2
if squeue --me -h -o %j 2>/dev/null | grep -qx tdsc-glm53-flash; then echo "a GLM job is still in the queue, wait until it has finished"; exit 1; fi
if [ -d answers/glm53-flash ] && [ ! -e $N ]; then mkdir -p discarded_test_answers; mv answers/glm53-flash $N && echo "GLM test answers set aside"; else echo "nothing to set aside"; fi
sha256sum --quiet -c SHA256 && echo "GLM UPDATE DONE"
