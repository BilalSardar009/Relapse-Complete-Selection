#!/bin/bash
cd "$(dirname "$0")"; squeue --me -o "%.10i %.32j %.10T %.10M %.20R"
python3 - <<'P'
import glob, json, os, collections
for d in sorted(glob.glob("answers_fresh/*-*")):
    if not os.path.isdir(d): continue
    n = 0; c = collections.Counter(); t = []
    for f in glob.glob(d + "/*_seed*.jsonl"):
        for l in open(f, encoding="utf8"):
            try: r = json.loads(l)
            except ValueError: continue
            n += 1; c["cut off"] += r["finish"] != "stop"; c["empty"] += not r["answer"].strip(); t.append(r["tokens_out"])
    want = 1356 if d.endswith("single") else 2034
    print(f"{os.path.basename(d):28} {n:5} of {want}  cut off {c['cut off']}  empty {c['empty']}  mean length {sum(t) // max(1, len(t))} tokens  {'COMPLETE' if n >= want else ''}")
P
for f in $(ls -t logs/fresh-*.out logs/fsmoke-*.out 2>/dev/null | head -7); do echo "== $f"; grep -a "round\|cut off\|DONE\|Error\|MISSING" "$f" | tail -2 | cut -c1-200; done
