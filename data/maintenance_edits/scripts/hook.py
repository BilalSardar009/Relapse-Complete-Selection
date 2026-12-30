import json,glob,ast,os,sys
sys.path.insert(0,'/home/claude/p10'); import edits as E
def edits(nm,news,olds,RA,RB,ran):
    I,MM=os.environ['EDIT_IN'],os.environ['EDIT_MODEL'].split(','); u,_=E.units(news,olds); key=lambda F:tuple(ast.dump(ast.parse(F[f])) for f in news); k0=key(news); done={}; R=[]
    b=ran(news)[0]; bad=b or frozenset()
    for M in MM:                                   # several models share the preparation; equal edits are run once and count once for each model
        seen={}
        for f in sorted(glob.glob(f'{I}/answers/{M}/edits_seed*.jsonl')):
            for l in open(f):
                r=json.loads(l); q,t=r['name'].split('|')
                if q!=nm: continue
                x=dict(model=M,task=t,seed=r['seed'],lost=False,base=len(bad)); R.append(x)
                if r['finish']!='stop': x['status']='cut_off'; continue
                got,why=E.read(r['answer'],u)
                if got is None: x['status']=why; continue
                F=E.put_back(news,u,got)
                try: k=key(F)
                except SyntaxError: x['status']='syntax_error'; continue
                if k==k0: x['status']='unchanged'; continue
                if k in seen: x.update({q:v for q,v in R[seen[k]].items() if q not in('task','seed')},same_as=seen[k]); continue
                seen[k]=len(R)-1; x['files']=F
                if k in done: x.update(done[k]); continue
                h,why=ran(F)
                if h is None: x.update(status='import_fails',why=why)
                else: h=h-bad; x.update(status='ran',hits=h,lost=bool(h&RB))
                done[k]={q:x[q] for q in('status','hits','lost','why') if q in x}
    return R
