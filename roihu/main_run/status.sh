#!/bin/bash
cd "$(dirname "$0")"; squeue --me -o "%.10i %.20j %.3t %.11M %R" 2>/dev/null | grep -E "JOBID|tdsc" || true
python3 - <<'P'
import json, glob, os, collections
for d in sorted(glob.glob("answers/*/")):
    n = collections.Counter(); c = collections.Counter()
    for f in glob.glob(d + "*.jsonl"):
        for l in open(f, encoding="utf8"):
            try: r = json.loads(l)
            except ValueError: continue
            n[os.path.basename(f).split("_seed")[0]] += 1; c["empty"] += not r["answer"]; c["cut off"] += r["finish"] == "length"; c["too long"] += r["finish"] == "prompt_too_long"
    print(f"{os.path.basename(d[:-1]):18s} tests {n['tests']:3d} of 63   edits {n['edits']:4d} of 1356   new edits {n['edits2']:4d} of 1104   {'COMPLETE' if (n['tests'], n['edits'], n['edits2']) == (63, 1356, 1104) else 'open'}   {dict(c)}")
P
for M in $(python3 -c "import json;print(*json.load(open('models.json'))['models'])"); do f=$(ls -t logs/tdsc-$M-*.out 2>/dev/null | head -1); [ -n "$f" ] && echo "$M: $(tail -n 1 "$f" | cut -c1-160)"; done; true
