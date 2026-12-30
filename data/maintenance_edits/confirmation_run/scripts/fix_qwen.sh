#!/bin/bash
# gives Qwen3.8-Flash-Next its official chat template, which is missing in the downloaded copy. Run on the login node in tdsc-models.
set -eo pipefail
cd "$(dirname "$0")"
F=qwen38-flash-next.jinja; REV=812d96e10a0dd82b69d749e68693698cf6c36daa
[ -s $F ] || curl -fsSL -m 60 -o $F "${BASE:-https://huggingface.co/Qwen/Qwen3.8-Flash-Next/resolve}/$REV/chat_template.jinja" || { rm -f $F; echo "DOWNLOAD FAILED"; exit 1; }
grep -q "im_start" $F || { echo "THIS IS NOT THE TEMPLATE"; head -c 300 $F; exit 1; }
echo "template: $(wc -c < $F) bytes, enable_thinking appears $(grep -o enable_thinking $F | wc -l) times"
cp -n fresh.py fresh_before_template.py || true; cp fresh_new.py fresh.py
python3 - <<'P'
import json
d = json.load(open("models.json")); d["models"]["qwen38-flash-next"]["template"] = "qwen38-flash-next.jinja"; json.dump(d, open("models.json", "w"), indent=1)
print("nemotron", d["models"]["nemotron35-30b"].get("chat")); print("qwen", d["models"]["qwen38-flash-next"]["chat"], d["models"]["qwen38-flash-next"]["template"])
P
echo "FIX DONE"
