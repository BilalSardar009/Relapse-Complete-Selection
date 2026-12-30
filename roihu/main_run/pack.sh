#!/bin/bash
# makes the file to send back; also possible before everything is finished
cd "$(dirname "$0")"; python3 - <<'P'
import zipfile, glob, os
with zipfile.ZipFile("tdsc-answers.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in glob.glob("answers/**/*", recursive=True) + glob.glob("discarded_test_answers/**/*", recursive=True):
        if os.path.isfile(f): z.write(f)
print("send back:", os.path.abspath("tdsc-answers.zip"), round(os.path.getsize("tdsc-answers.zip") / 1e6, 1), "MB")
P
