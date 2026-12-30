#!/bin/bash
cd "$(dirname "$0")"; rm -f tdsc-fresh-answers.zip; python3 - <<'P'
import glob, zipfile
z = zipfile.ZipFile("tdsc-fresh-answers.zip", "w", zipfile.ZIP_DEFLATED)
for f in sorted(glob.glob("answers_fresh/*/*")): z.write(f)
z.close(); print("PACKED tdsc-fresh-answers.zip")
P
