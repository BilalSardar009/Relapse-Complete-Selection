"""Multi-state version: every part is intact (0), weakened (1..m) or lost (last). Variants are executed only when the algorithm asks for them."""
from core import *
import lattice as L, fixguard as G, random, time, difflib
import warnings
from theory import weights,fit,ret_rule,B
from math import exp
Q=float(os.environ.get('Q','0.64')); MW=2; VMAX=400
def weak(st,A):
    W=[]
    for i,a in enumerate(A):
        f=a['file']; new=st['news'][f]; NL=new.splitlines(True); o=[]; 
        if a['kind'] in('delete',): W.append(o); continue
        rng=random.Random(st['rec']['fix']+str(i)); E=G.seg_edits(new,set(range(a['lo']+1,a['hi']+1))); rng.shuffle(E); seen=set()
        order={'wrapping call removed':0,'condition operand dropped':0,'boundary moved':0,'list entry dropped':1,'limit enlarged':1,'keyword argument dropped':1,'method call removed':1,'raise removed':2,'guard never fires':2}
        E=sorted([e for e in E if e[0] in order],key=lambda e:order[e[0]])
        for op,l,tx in E:
            if not (a['lo']+1<=l<=a['hi']): continue
            TL=tx.splitlines(True); dl=len(TL)-len(NL)
            if TL[:a['lo']]!=NL[:a['lo']] or (TL[a['hi']+dl:]!=NL[a['hi']:]): continue
            r=''.join(TL[a['lo']:a['hi']+dl])
            if r in seen or r==a['repl'] or not T.ok(tx) or ast.dump(ast.parse(tx))==ast.dump(ast.parse(new)): continue
            v=T.build(st['news'],[dict(a,repl=a['repl'])])[f]
            if T.ok(v) and ast.dump(ast.parse(v))==ast.dump(ast.parse(tx)): continue
            seen.add(r); o.append((op,r))
            if len(o)>=MW: break
        W.append(o)
    return W
def go(st,ab,audit=25,seed=1):
    rec=st['rec']; p=rec['project']; G.C['WORK']=L.W1.get(p,'/home/claude/p2/work'); A=T.atoms(st['olds'],st['news']); k=len(A); S=[x for x in st['keep'] if x[4]=='S']; 
    if not S or k>8: return
    W=weak(st,A); rng=random.Random(seed); rng.shuffle(S); S=S[:60]; ks=[x[0] for x in S]; b0=undefined(st['news']) or set(); rr={i for i,a in enumerate(A) if a['kind']=='Return'}
    st_=[list(range(len(w)+2)) for w in W]; n=1
    while True:                                     # keep the state space tractable
        n=1
        for x in st_: n*=len(x)
        if n<=VMAX: break
        i=max(range(k),key=lambda i:len(st_[i])); 
        if len(st_[i])<=2: break
        st_[i].pop(-2)
    lost=[len(W[i])+1 for i in range(k)]; V=[]; bd={}
    for q in itertools.product(*[sorted({0,lost[i]}|{x for x in st_[i] if x<=len(W[i])}) for i in range(k)]):
        if not any(q): continue
        if k>1 and any(q[i]==lost[i] for i in rr): continue
        fs=T.build(st['news'],[dict(A[i],repl=A[i]['repl'] if q[i]==lost[i] else W[i][q[i]-1][1]) for i in range(k) if q[i]]); u=undefined(fs)
        if u is None or u-b0: continue
        V.append(q); bd[q]=fs
    le=lambda a,b: all(x==0 or x==y or y==lost[i] for i,(x,y) in enumerate(zip(a,b)))
    a_,b_=ab; nw=[max(1,len([x for x in st_[i] if 0<x<=len(W[i])])) for i in range(k)]; hw=[any(0<x<=len(W[i]) for x in st_[i]) for i in range(k)]
    def wt(q):
        j=sum(1 for x in q if x); z=exp(B(a_+j,b_+k-j)-B(a_,b_))
        for i,x in enumerate(q):
            if x and hw[i]: z*=(1-Q) if x==lost[i] else Q/nw[i]
        return z
    w={q:wt(q) for q in V}
    d=os.path.abspath(f"{G.C['WORK']}/repos/{p}"); py=f"{G.C['WORK']}/env/{p}/bin/python"; env=G.penv(d); G.git(d,'checkout','-qf',rec['fix']); G.git(d,'clean','-fdq','-e','*.egg-info'); G.put(d,st['news'])
    ids=sorted({l.rstrip('\n').split('\t')[2] for l in open(st['dir']+'/tests.txt')}-{'?'}); tg=ids if len(ids)<=400 else sorted({i.split('::')[0] for i in ids})
    a,_,_=G.pytest(py,d,tg,env,300); b,_,_=G.pytest(py,d,tg,env,300); 
    if not a or not b: return
    ref={t for t in a if a[t]=='pass' and b.get(t)=='pass'}
    sc={};tc={};hits={}
    def sig(q):
        if q not in sc: G.put(d,bd[q]); o=G.replay(py,d,ks,dict(env,FG_MAXTO='6'),60); G.put(d,st['news']); h=[j for j in range(len(ks)) if G.relapse(o[j],S[j][2],S[j][3])]; hits[q]=h; sc[q]=int(bool(h))
        return sc[q]
    def tau(q):
        if q not in tc: G.put(d,bd[q]); r,_,_=G.pytest(py,d,tg,env,300); G.put(d,st['news']); tc[q]=int(r is None or any(r.get(t)!='pass' for t in ref))
        return tc[q]
    up={s:[u for u in V if le(s,u)] for s in V}; dn={s:[u for u in V if le(u,s)] for s in V}; T0={}; tr=[]; t0=time.time(); top=max(V,key=lambda q:sum(1 for x,l in zip(q,lost) if x==l))
    for q in V: sig(q)                                                       # security effect: always executed
    tsig=time.time()-t0; S0=dict(sc); RS=[q for q in V if sc[q]]; D=sum(w[q] for q in RS)
    if not RS: return
    def setv(s,v):
        for u in (up[s] if v else dn[s]): T0.setdefault(u,v)
    def bounds():
        a=sum(w[s] for s in RS if T0.get(s)==1); u=sum(w[s] for s in RS if s not in T0); return a/D,(a+u)/D
    first=max(RS,key=lambda q:(sum(1 for x,l in zip(q,lost) if x==l),q)); setv(first,tau(first))
    while True:
        lo,hi=bounds(); tr.append((len(tc),round(lo,4),round(hi,4)))
        C=[s for s in RS if s not in T0]
        if not C or time.time()-t0>2400: break
        def g(s):
            x=sum(w[u] for u in up[s] if u not in T0 and sc[u]); y=sum(w[u] for u in dn[s] if u not in T0 and sc[u]); return min(x,y)+.05*max(x,y)
        s=max(C,key=lambda s:(g(s),s)); setv(s,tau(s))
    ns,nt=len(sc),len(tc); un=[q for q in RS if q not in tc and q in T0]; rng.shuffle(un); un=un[:audit]; es=et=mt=0; true={}
    for q in un:
        mt+=1; et+=tau(q)!=T0[q]
    ms=[q for q in RS if T0.get(q)==0]; mn=[q for q in ms if not any(u!=q and le(u,q) for u in ms)]
    def nm(q): return ' + '.join((f'part {i+1} lost' if x==lost[i] else f'part {i+1} weakened ({W[i][x-1][0]})') for i,x in enumerate(q) if x)
    R=dict(project=p,cve=rec['cve'],fix=rec['fix'],k=k,V=len(V),c_lo=tr[-1][1],c_hi=tr[-1][2],n_relapse=len(RS),single=[sum(T0.get(q)==1 for q in RS if sum(map(bool,q))==1),sum(1 for q in RS if sum(map(bool,q))==1)],lost_single=[[int(sc.get(tuple(lost[i] if j==i else 0 for j in range(k)),-1)) for i in range(k)]],secs_replay=round(tsig),states=[(q,sc[q],T0.get(q),w[q]) for q in V],lost=lost,replays=ns,suites=nt,full_caught=tc.get(top),trace=tr,audit=[len(un),es,mt,et],silent_minimal=[nm(q) for q in mn],hits={str(q):h for q,h in hits.items()},secs=round(time.time()-t0),weak=[[o for o,_ in x] for x in W])
    os.makedirs('/home/claude/p4/multi',exist_ok=True); json.dump(R,open(f"/home/claude/p4/multi/{p}_{rec['fix'][:10]}.json",'w'))
    print(p,rec['cve'][:16],'k',k,'states',len(V),'relapse',len(RS),'c in [%.3f,%.3f]'%(R['c_lo'],R['c_hi']),'full',tc.get(top),'single',R['single'],'suites',nt,'| audit wrong',f'{et}/{mt}','| smallest missed losses',R['silent_minimal'][:5],R['secs'],'s',flush=True)
if __name__=='__main__':
    (_,a,b),_,_,_=fit(12); want=sys.argv[1].split(',')
    for f in sorted(glob.glob('/home/claude/p2/work/rec/*/state.pkl'))+sorted(glob.glob('/home/claude/p3/work1/rec/*/state.pkl')):
        n=os.path.basename(os.path.dirname(f))
        if n.rsplit('_',1)[0] not in want or os.path.exists(f'/home/claude/p4/multi/{n}.json'): continue
        try: go(L.load(f),(a,b))
        except Exception: import traceback; print(n,traceback.format_exc()[-400:],flush=True)
    print('DONE',flush=True)
