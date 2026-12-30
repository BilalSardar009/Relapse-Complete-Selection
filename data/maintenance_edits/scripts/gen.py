"""One model answers all prompts: tests for 21 fixes and 452 maintenance edits, three seeds each. One answer for each prompt and seed.
Finished answers are kept, so a job that ran out of time is simply submitted again.   python gen.py MODEL [--limit N] [--where]"""
import glob, json, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); CFG = json.load(open(HERE + "/models.json"))
MAXLEN, TEMP, TOPP, SEEDS, CHUNK = 32768, 0.7, 0.95, (0, 1, 2), 256
KINDS = {"tests": 20000, "edits": 16000, "edits2": 16000}                       # longest answer in tokens, thinking included

def folder(m):
    for r in CFG["roots"]:
        for s in sorted(glob.glob(f"{r}/models--{m['repo'].replace('/', '--')}/snapshots/*"), reverse=True):
            if os.path.exists(s + "/config.json") and glob.glob(s + "/*.safetensors"): return s

B2U = None
def bytelevel(t):
    """some tokenizers hand back their internal letters (Ġ for a space, Ċ for a new line); turn them into text"""
    global B2U
    if "Ċ" not in t and "Ġ" not in t: return t
    if B2U is None:
        b = [*range(33, 127), *range(161, 173), *range(174, 256)]; c = b[:]; n = 0
        for x in range(256):
            if x not in b: b.append(x); c.append(256 + n); n += 1
        B2U = {chr(y): x for x, y in zip(b, c)}
    o = bytearray()
    for ch in t: o += bytes([B2U[ch]]) if ch in B2U else ch.encode()
    return o.decode("utf8", "replace")

def final(t):
    """the answer without the thinking part"""
    t = bytelevel(t)
    if "<|channel|>" in t: t = t.split("<|channel|>final", 1)[1] if "<|channel|>final" in t else ""
    if "<|message|>" in t: t = t.split("<|message|>", 1)[1]
    t = t.rsplit("</think>", 1)[-1]
    if t.lstrip().startswith("<think>"): t = ""                 # still thinking when the limit was reached
    return re.sub(r"<[|｜][^|｜<>\n]{1,40}[|｜]>", "", t).strip()

def main():
    key = sys.argv[1]; m = CFG["models"][key]; path = folder(m)
    if not path: sys.exit(f"MISSING {m['repo']}")
    if "--where" in sys.argv: print("OK", path); return
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 0
    out = os.environ.get("OUT", HERE + "/answers") + "/" + key; os.makedirs(out, exist_ok=True); todo = []
    for s in SEEDS[:1] if limit else SEEDS:
        for k in KINDS:
            f = f"{out}/{k}_seed{s}.jsonl"; have = set()
            if os.path.exists(f):
                L = open(f, encoding="utf8").read().split("\n"); good = []
                for l in L:
                    try: have.add(json.loads(l)["name"]); good.append(l)
                    except (ValueError, KeyError): pass
                open(f, "w", encoding="utf8").write("".join(l + "\n" for l in good))      # drops a half-written last line
            P = [json.loads(l) for l in open(f"{HERE}/prompts_{k}.jsonl", encoding="utf8") if l.strip()]
            todo += [(k, s, f, p) for p in (P[:limit] if limit else P) if p["name"] not in have]
    print(key, path, "open prompts:", len(todo), flush=True)
    if not todo: return
    import vllm
    from vllm import LLM, SamplingParams
    kw = dict(model=path, tensor_parallel_size=m["gpus"], max_model_len=MAXLEN, seed=0, gpu_memory_utilization=0.90, trust_remote_code=m.get("trust_remote_code", False), **m["engine"])
    try: llm = LLM(**kw)
    except TypeError as e:
        if "attention_backend" not in str(e) or "attention_backend" not in kw: raise
        os.environ["VLLM_ATTENTION_BACKEND"] = kw.pop("attention_backend"); llm = LLM(**kw)
    tok = llm.get_tokenizer(); chat = m.get("chat"); extra = dict(chat_template_kwargs=chat) if chat else {}
    def length(c):
        try:
            x = tok.apply_chat_template(c, add_generation_prompt=True, tokenize=True, **(chat or {})); x = x["input_ids"] if hasattr(x, "keys") else x
            return len(x[0] if x and isinstance(x[0], list) else x)
        except Exception: return len(c[0]["content"]) // 2
    json.dump(dict(model=m["repo"], snapshot=path, vllm=vllm.__version__, max_model_len=MAXLEN, temperature=TEMP, top_p=TOPP, seeds=SEEDS, longest_answer=KINDS, engine=m["engine"], gpus=m["gpus"], thinking=("reasoning effort " + chat["reasoning_effort"] if "reasoning_effort" in chat else "off") if chat else "default of the model", chat_template=chat), open(out + "/settings.json", "w"), indent=1)
    done = 0; t0 = time.time()
    while todo:
        kind, seed = todo[0][:2]; C = [x for x in todo if x[:2] == (kind, seed)][:CHUNK]; ids = {id(x) for x in C}; todo = [x for x in todo if id(x) not in ids]
        conv = [[{"role": "user", "content": x[3]["prompt"]}] for x in C]; n = [length(c) for c in conv]; room = [min(KINDS[kind], MAXLEN - a - 64) for a in n]
        run = [i for i, r in enumerate(room) if r >= 1024]; res = {}
        if run:
            sp = [SamplingParams(temperature=TEMP, top_p=TOPP, seed=seed, max_tokens=room[i], skip_special_tokens=False) for i in run]
            for i, o in zip(run, llm.chat([conv[i] for i in run], sp, use_tqdm=False, **extra)): res[i] = o.outputs[0]
        with open(C[0][2], "a", encoding="utf8") as h:
            for i, x in enumerate(C):
                o = res.get(i); r = dict(name=x[3]["name"], seed=seed, tokens_in=n[i])
                r.update(dict(finish=o.finish_reason, tokens_out=len(o.token_ids or []), thinking_closed="</think>" in o.text or "<|channel|>final" in o.text, answer=final(o.text), raw_tail="" if final(o.text) else o.text[-1500:]) if o else dict(finish="prompt_too_long", tokens_out=0, answer=""))
                h.write(json.dumps(r) + "\n")
            h.flush()
        done += len(C); e = sum((res[i].finish_reason if i in res else "") == "length" for i in range(len(C)))
        print(f"{kind} seed {seed}: +{len(C)} (cut off {e}), {done} done, {len(todo)} open, {round((time.time() - t0) / 60)} min", flush=True)
    print("ALL DONE", key)

if __name__ == "__main__": main()
