"""fresh test of 29 December 2026.   python fresh.py MODEL single|chain [--limit N]
single: 452 maintenance edits, seeds 0-2 (models that were never used before)
chain:  six rounds of maintenance of the same code, 113 fixes, seeds 0-2. Every round gets the code of the round before. An answer that cannot be read is dropped and the code stays as it was.
Finished answers are kept, so a job that ran out of time is simply submitted again. Nothing that a model writes is executed here."""
import warnings; warnings.filterwarnings("ignore")
import json, os, random, sys, time
import gen, edits_reader as E
HERE = gen.HERE; ROUNDS, SEEDS, LONGEST, CHUNK = 6, (0, 1, 2), 16000, 256
P = {p["name"]: p for p in (json.loads(l) for l in open(HERE + "/prompts_fresh.jsonl", encoding="utf8"))}; U = json.load(open(HERE + "/units_fresh.json")); FIX = sorted(U)

def tasks(fix, seed):
    r = random.Random(f"{fix}|{seed}"); o = []
    while len(o) < ROUNDS:
        q = r.sample(list(E.TASKS), 4)
        if not o or q[0] != o[-1]: o += q
    return o[:ROUNDS]
def block(i, s): return f"```python\n# FUNCTION {i}\n{s}\n```"
def prompt(fix, task, state):
    p = P[f"{fix}|{task}"]["prompt"]
    for i, (u, s) in enumerate(zip(U[fix], state), 1):
        a = block(i, u["src"]); assert p.count(a) == 1, (fix, i); p = p.replace(a, "\0%d\0" % i)
    for i, s in enumerate(state, 1): p = p.replace("\0%d\0" % i, block(i, s))
    return p
def read(ans, fix):
    out, why = E.read(ans, [dict(name=u["name"], src=u["src"]) for u in U[fix]])
    return (None, why) if out is None else (["\n\n".join([c for _, c in out[i]["extra"]] + [out[i]["main"]]) for i in range(1, len(U[fix]) + 1)], "ok")

def rows(f):
    if not os.path.exists(f): return {}
    good = {}
    for l in open(f, encoding="utf8"):
        try: r = json.loads(l); good[r["name"]] = r
        except (ValueError, KeyError): pass
    open(f, "w", encoding="utf8").write("".join(json.dumps(r) + "\n" for r in good.values())); return good

def main():
    key, mode = sys.argv[1:3]; m = gen.CFG["models"][key]; path = gen.folder(m); limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 0
    if not path: sys.exit(f"MISSING {m['repo']}")
    out = os.environ.get("OUT", HERE + "/answers_fresh") + f"/{key}-{mode}"; os.makedirs(out, exist_ok=True); names = list(P)[:limit] if limit else list(P); fixes = FIX[:limit] if limit else FIX; seeds = SEEDS[:1] if limit else SEEDS; t0 = time.time()
    import vllm
    from vllm import LLM, SamplingParams
    kw = dict(model=path, tensor_parallel_size=m["gpus"], max_model_len=gen.MAXLEN, seed=0, gpu_memory_utilization=0.90, trust_remote_code=m.get("trust_remote_code", False), **m["engine"])
    try: llm = LLM(**kw)
    except TypeError as e:
        if "attention_backend" not in str(e) or "attention_backend" not in kw: raise
        os.environ["VLLM_ATTENTION_BACKEND"] = kw.pop("attention_backend"); llm = LLM(**kw)
    tok = llm.get_tokenizer(); chat = m.get("chat"); extra = dict(chat_template_kwargs=chat) if chat else {}; own = dict(chat_template=open(f"{HERE}/{m['template']}", encoding="utf8").read()) if m.get("template") else {}; extra.update(own)
    def length(c):
        try: x = tok.apply_chat_template(c, add_generation_prompt=True, tokenize=True, **own, **(chat or {})); x = x["input_ids"] if hasattr(x, "keys") else x; return len(x[0] if x and isinstance(x[0], list) else x)
        except Exception: return len(c[0]["content"]) // 2
    def ask(todo):
        """todo: (file, name, seed, prompt, extra fields)"""
        for a in range(0, len(todo), CHUNK):
            C = todo[a:a + CHUNK]; conv = [[{"role": "user", "content": x[3]}] for x in C]; n = [length(c) for c in conv]; room = [min(LONGEST, gen.MAXLEN - q - 64) for q in n]; run = [i for i, r in enumerate(room) if r >= 1024]; res = {}
            if run:
                sp = [SamplingParams(temperature=gen.TEMP, top_p=gen.TOPP, seed=C[i][2], max_tokens=room[i], skip_special_tokens=False) for i in run]
                for i, o in zip(run, llm.chat([conv[i] for i in run], sp, use_tqdm=False, **extra)): res[i] = o.outputs[0]
            for i, x in enumerate(C):
                o = res.get(i); r = dict(name=x[1], seed=x[2], tokens_in=n[i], finish=o.finish_reason if o else "prompt_too_long", tokens_out=len(o.token_ids or []) if o else 0, answer=gen.final(o.text) if o else "", **x[4])
                with open(x[0], "a", encoding="utf8") as h: h.write(json.dumps(r) + "\n")
            print(f"{key} {mode} +{len(C)} (cut off {sum(o.finish_reason == 'length' for o in res.values())}), {round((time.time() - t0) / 60)} min", flush=True)
    json.dump(dict(model=m["repo"], snapshot=path, vllm=vllm.__version__, max_model_len=gen.MAXLEN, temperature=gen.TEMP, top_p=gen.TOPP, seeds=seeds, rounds=ROUNDS if mode == "chain" else 1, longest_answer=LONGEST, engine=m["engine"], chat_template=chat, template_file=m.get("template")), open(out + "/settings.json", "w"), indent=1)
    if mode == "single":
        for s in seeds: f = f"{out}/edits_seed{s}.jsonl"; have = rows(f); ask([(f, k, s, P[k]["prompt"], {}) for k in names if k not in have])
    else:
        state = {(x, s): [u["src"] for u in U[x]] for x in fixes for s in seeds}
        for r in range(1, (2 if limit else ROUNDS) + 1):
            todo = []; F = {s: f"{out}/round{r}_seed{s}.jsonl" for s in seeds}; have = {s: rows(F[s]) for s in seeds}
            for x in fixes:
                for s in seeds:
                    t = tasks(x, s)[r - 1]
                    if x not in have[s]: todo.append((F[s], x, s, prompt(x, t, state[x, s]), dict(round=r, task=t)))
            ask(todo); ok = 0
            for s in seeds:
                for x, a in rows(F[s]).items():
                    if (x, s) not in state: continue
                    new, why = read(a["answer"], x) if a["finish"] == "stop" else (None, a["finish"])
                    if new: state[x, s] = new; ok += 1
            json.dump([dict(name=x, seed=s, round=r, code=v) for (x, s), v in state.items()], open(f"{out}/state_round{r}.json", "w")); print(f"{key} round {r}: {ok} of {len(state)} answers could be read", flush=True)
    print("ALL DONE", key, mode)

if __name__ == "__main__": main()
