import fixguard as G, atoms as T, pickle, glob, json, os, sys, time, random, itertools, collections
G.C.update(WORK='/home/claude/p2/work'); OUT='/home/claude/p4/lat2'; os.makedirs(OUT,exist_ok=True)
W1={'pymdown-extensions':'/home/claude/p3/work1'}
def load(f):
    st=pickle.load(open(f,'rb')); st['dir']=os.path.dirname(f); return st
def run(st,KMAX=8,CAP=256,budget=1500):
    rec=st['rec']; p=rec['project']; G.C['WORK']=W1.get(p,'/home/claude/p2/work'); fn=f"{OUT}/{p}_{rec['fix'][:10]}.json"
    if os.path.exists(fn): return
    A=T.atoms(st['olds'],st['news']); k=len(A); S=[x for x in st['keep'] if x[4]=='S']
    if k<2 or k>8 or not S: return
    rng=random.Random(rec['fix']); rng.shuffle(S); S=S[:120]; ks=[x[0] for x in S]
    d=os.path.abspath(f"{G.C['WORK']}/repos/{p}"); py=f"{G.C['WORK']}/env/{p}/bin/python"; env=G.penv(d,PYTHONPYCACHEPREFIX='/tmp/none_'+p+str(os.getpid()))
    G.git(d,'checkout','-qf',rec['fix']); G.git(d,'clean','-fdq','-e','*.egg-info'); G.put(d,st['news'])
    ids=sorted({l.rstrip('\n').split('\t')[2] for l in open(st['dir']+'/tests.txt')}-{'?'}) if os.path.exists(st['dir']+'/tests.txt') else []
    tg=ids if len(ids)<=400 else sorted({i.split('::')[0] for i in ids})
    a,_,_=G.pytest(py,d,tg,env,300); b,_,_=G.pytest(py,d,tg,env,300)
    if not a or not b: print(p,rec['cve'],'baseline unusable',flush=True); return
    ref={t for t in a if a[t]=='pass' and b.get(t)=='pass'}
    ex=k<=KMAX
    if ex: V=[tuple(i for i in range(k) if m>>i&1) for m in range(1,2**k)]
    else:                                                       # stratified: every single part, every single remaining part, the rest with a uniformly drawn size
        V=[(i,) for i in range(k)]+[tuple(j for j in range(k) if j!=i) for i in range(k)]+[tuple(range(k))]; seen=set(V)
        while len(V)<CAP:
            q=tuple(sorted(rng.sample(range(k),rng.randint(1,k))))
            if q not in seen: seen.add(q); V.append(q)
    V.sort(key=lambda v:(len(v),v)) if ex else None
    R=dict(project=p,cve=rec['cve'],fix=rec['fix'],date=rec['date'],k=k,exhaustive=ex,atoms=[dict(file=x['file'],lo=x['lo']+1,hi=x['hi'],kind=x['kind'],text=''.join(st['news'][x['file']].splitlines(True)[x['lo']:x['hi']])[:200]) for x in A],n_wit=len(S),n_tests=len(ref),v=[])
    t0=time.time(); cache={}
    for v in V:
        if time.time()-t0>budget: R['truncated']=True; break
        fs=T.build(st['news'],[A[i] for i in v]); key=tuple(sorted((f,G.dump(x) if G.okparse(x) else None) for f,x in fs.items()))
        if any(x is None for _,x in key): R['v'].append(dict(s=v,parse=False)); continue
        if key in cache: q=dict(cache[key]); q['s']=v; R['v'].append(q); continue
        G.put(d,fs); o=G.replay(py,d,ks,dict(env,FG_MAXTO='6'),60); hit=[j for j in range(len(ks)) if G.relapse(o[j],S[j][2],S[j][3])]
        r,rc,_=G.pytest(py,d,tg,env,300); fail=None if r is None else sorted(t for t in ref if r.get(t)!='pass')
        broken=sum(1 for x in o if x and x.get('kind')=='exc' and x.get('type') in('NameError','AttributeError','UnboundLocalError','ImportError'))
        q=dict(s=v,parse=True,hit=hit,aborted=r is None,nfail=len(ref) if fail is None else len(fail),fail=(fail or [])[:80],broken=broken); cache[key]=q; R['v'].append(q); G.put(d,st['news'])
    G.put(d,st['news']); R['secs']=round(time.time()-t0); json.dump(R,open(fn,'w')); sg=[q for q in R['v'] if q.get('hit')]; print(p,rec['cve'],'k',k,'variants',len(R['v']),'relapse',len(sg),'silent',sum(q['nfail']==0 for q in sg),R['secs'],'s',flush=True)
if __name__=='__main__':
    F=sorted(glob.glob('/home/claude/p2/work/rec/*/state.pkl'))+sorted(glob.glob('/home/claude/p3/work1/rec/*/state.pkl'))
    if sys.argv[1]=='list':
        for f in F: st=load(f); print(st['rec']['project'],st['rec']['cve'][:18],'k',len(T.atoms(st['olds'],st['news'])),'S',sum(x[4]=='S' for x in st['keep']))
    else:
        want=set(sys.argv[2].split(','))
        for f in F:
            if os.path.basename(os.path.dirname(f)).rsplit('_',1)[0] in want:
                try: run(load(f))
                except Exception as e: import traceback; print(f,traceback.format_exc()[-500:],flush=True)
        print('DONE',flush=True)
