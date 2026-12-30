import json,glob,os,shutil,sys; sys.path.insert(0,'/home/claude/p10/kit2'); I='/home/claude/p10/in6/answers_fresh'; O='/home/claude/p10/in6/answers'; shutil.rmtree(O,ignore_errors=True)
NM={'qwen38-flash-next-single':'qwen38-flash-next','nemotron35-30b-single':'nemotron35-30b','granite33-8b-single':'granite33-8b'}
for a,b in NM.items():
    os.makedirs(f'{O}/{b}'); [shutil.copy(f,f'{O}/{b}/') for f in glob.glob(f'{I}/{a}/edits_seed*.jsonl')]
for d in glob.glob(I+'/*-chain'):
    b=os.path.basename(d); os.makedirs(f'{O}/{b}'); H={s:open(f'{O}/{b}/edits_seed{s}.jsonl','w') for s in range(3)}; n=0
    for r in(2,4,6):
        S=json.load(open(f'{d}/state_round{r}.json')); assert len(S)==339
        for x in S: H[x['seed']].write(json.dumps(dict(name=f"{x['name']}|r{r}",seed=x['seed'],finish='stop',answer='\n\n'.join(f'```python\n# FUNCTION {i}\n{c}\n```' for i,c in enumerate(x['code'],1))))+'\n'); n+=1
    print(b,n)
