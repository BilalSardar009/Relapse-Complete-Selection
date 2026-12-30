"""RCS for weakened checks. usage: rcw.py HARNESS OUTDIR"""
import sys,json,os,subprocess as SP,ast,random,hashlib,collections,glob,importlib.util as U,time,statistics as st
from concurrent.futures import ThreadPoolExecutor
import ops,forms
D='/home/claude/p7'; h=os.path.abspath(sys.argv[1]); name=os.path.basename(h)[:-3]; OUT=sys.argv[2]; os.makedirs(OUT,exist_ok=True); W=f'{D}/w/{name}'; os.makedirs(W,exist_ok=True); t0=time.time()
sys.path.insert(0,D); sp=U.spec_from_file_location('harness',h); H=U.module_from_spec(sp); sp.loader.exec_module(H); PKG=H.PKG; R0=dict(name=name,package=PKG,cve=H.CVE,earlier=H.EARLIER,versions=[H.V0,H.V1,H.V2])
def end(s,**k): R0.update(status=s,seconds=round(time.time()-t0),**k); json.dump(R0,open(f'{OUT}/{name}.json','w'),default=list); print(name,s,{a:b for a,b in k.items() if a in('why','caught','pool')},flush=True); sys.exit()
def sh(*a,**k): return SP.run(a,capture_output=True,text=True,timeout=900,**k)
py=f'{W}/env/bin/python'
if not os.path.exists(py):
    sh('uv','venv','-q','-p',getattr(H,'PY','3.12'),f'{W}/env'); r=sh('uv','pip','install','-q','-p',py,*([] if getattr(H,'NODEPS',0) else [f'{PKG}=={H.V2}']),*getattr(H,'EXTRA',[])); r.returncode and end('env failed',why=r.stderr[-300:])
L={}
for v in(H.V0,H.V1,H.V2):
    L[v]=d=f'{W}/{v}'
    if not os.path.exists(d):
        r=sh('uv','pip','install','-q','-p',py,'--no-deps','--target',d,f'{PKG}=={v}'); r.returncode and end('version failed',why=v+r.stderr[-300:])
if hasattr(H,'prepare'): H.prepare(L)
env={**os.environ,'PYTHONPATH':D,'PYTHONHASHSEED':'0','HOME':W}
def run(v,pool,var=None,cov=0):
    p=f'{W}/p{hashlib.md5(json.dumps(pool).encode()).hexdigest()[:10]}.json'; os.path.exists(p) or open(p,'w').write(json.dumps(pool)); a=[py,f'{D}/runner.py',h,L[v],p]; vf=None
    if var: vf=f"{W}/v{hashlib.md5(''.join(var.values()).encode()).hexdigest()}.json"; open(vf,'w').write(json.dumps(var)); a.append(vf)
    try: r=SP.run(a,capture_output=True,timeout=getattr(H,'RUNCAP',240),env={**env,**({'COV':'1'} if cov else {})},cwd=W); o=json.loads(r.stdout)
    except SP.TimeoutExpired: o={'error':'timeout'}
    except Exception as e: o={'error':'crash '+(r.stderr.decode()[-300:] if 'r' in dir() else repr(e))}
    if vf: os.remove(vf)
    return o
key=lambda x:json.dumps(x,sort_keys=True); rng=random.Random(7); SEEDS=H.SEEDS
def dec(x): return H.decode(x) if hasattr(H,'decode') else x
def harm(x):
    try: return bool(H.harm(dec(x)))
    except Exception: return False
assert all(harm(x) for x in SEEDS),[x for x in SEEDS if not harm(x)]
b=run(H.V0,SEEDS); c=run(H.V2,SEEDS,cov=1); b2=run(H.V2,SEEDS)
if 'error' in b or 'error' in c or 'error' in b2: end('harness error',why=[b.get('error'),c.get('error'),b2.get('error')])
S=[x for x,p,q in zip(SEEDS,b['res'],b2['res']) if p and not q]
if not S: end('seeds do not show the first flaw',why=[b['res'],b2['res']])
# functions of the check: run by a seed in the fixed version and different from the version before the first fix, plus text and list constants they use
def scope(new,cov):
    run_=collections.defaultdict(set); [run_[f].add((q,l)) for cc in cov for f,q,l,_,_ in cc]; SC={}; words=set()
    for f,qs in run_.items():
        s=open(f'{L[new]}/{f}').read(); t=ast.parse(s); F=ops.qn(t); G=ops.consts(t); of=f'{L[H.V0]}/{f}'
        try: ot=ast.parse(open(of).read()); OF=ops.qn(ot); OG=ops.consts(ot)
        except Exception: OF=OG={}
        same=lambda a,b:a is not None and b is not None and ast.dump(a)==ast.dump(b)
        names=[q for q,_ in sorted(qs) if q in F]; allq=set(names); ch=[q for q in names if not same(F[q],OF.get(q))]
        # constants used by the functions that ran and changed since, or used by a changed function
        def used(q): return {n.id for n in ast.walk(F[q]) if isinstance(n,ast.Name)}|{n.attr for n in ast.walk(F[q]) if isinstance(n,ast.Attribute)}
        for q in allq:
            u=used(q)
            if any(g.split('.')[-1] in u and not same(n,OG.get(g)) for g,n in G.items()) and q not in ch and not any(q==z for z in ch): pass
        cn=[g for g,n in G.items() if (any(g.split('.')[-1] in used(q) for q in ch)) or (not same(n,OG.get(g)) and any(g.split('.')[-1] in used(q) for q in allq))]
        # functions that use a changed constant belong to the check as well
        ch+=[q for q in names if q not in ch and any(g.split('.')[-1] in used(q) and not same(G[g],OG.get(g)) for g in cn)]
        if ch or cn: SC[f]=(ch,cn)
        for n in [F[q] for q in ch]+[G[g] for g in cn]:
            d={id(z.value) for z in ast.walk(n) if isinstance(z,ast.Expr)}
            for z in ast.walk(n):
                if isinstance(z,ast.Constant) and id(z) not in d and isinstance(z.value,(str,bytes)):
                    w=z.value.decode('latin1') if isinstance(z.value,bytes) else z.value
                    if 0<len(w)<=40 and not w.count(' ')>1: words.add(w)
    return SC,sorted(words)[:60]
def pool_of(words,cap):
    """every form gets one input before any form gets a second one"""
    P={key(x):('seed','',x) for x in S}; by=collections.defaultdict(list)
    for x0 in S:
        for f,pos,x in forms.expand(x0,words,getattr(H,'TRUSTED',())):
            try: q=key(x)
            except Exception: continue
            if q not in P: P[q]=(json.dumps(f),pos,x); by[json.dumps(f)].append(q)
    for v in by.values(): rng.shuffle(v)
    o=[q for q in P if P[q][0]=='seed']
    while len(o)<cap and any(by.values()):
        for k in sorted(by):
            while by[k]:
                q=by[k].pop()
                if harm(P[q][2]): o.append(q); break
    o=o[:max(cap,len(S))]; return [P[q][2] for q in o],[(P[q][0],P[q][1]) for q in o]
SC,words=scope(H.V2,c['cov']); 
if not SC: end('check not found',why='no executed function differs')
P,K=pool_of(words,getattr(H,'CAP',1200)); r2=run(H.V2,P); r0=run(H.V0,P)
if 'error' in r2 or 'error' in r0: end('pool error',why=[r2.get('error'),r0.get('error')])
I=[i for i in range(len(P)) if r0['res'][i] and not r2['res'][i]]; left=[P[i] for i in range(len(P)) if r2['res'][i]]; P=[P[i] for i in I]; K=[K[i] for i in I]; n=len(P); ns=sum(k[0]=='seed' for k in K)
r2b=run(H.V2,P,cov=1); assert not any(run(H.V2,P)['res']),'not stable'
V=[]
for f,(fn,cn) in SC.items():
    p=os.path.realpath(f'{L[H.V2]}/{f}')
    for k,o,w,s in ops.generate(open(p).read(),fn,cn): V.append((k,o,f+':'+w,{p:s}))
tot=collections.Counter(v[0] for v in V); lim={'W':300,'R':150,'C':250}; Z=[]
for k in lim:
    q=[v for v in V if v[0]==k]; rng.shuffle(q); Z+=q[:lim[k]]
with ThreadPoolExecutor(2) as ex: RR=list(ex.map(lambda v:run(H.V2,P,v[3]),Z))
A=[(v[0],v[1],v[2],frozenset(i for i,a in enumerate(r['res']) if a)) if 'error' not in r else (v[0],v[1],v[2],None) for v,r in zip(Z,RR)]
def fam(ks): return [a[3] for a in A if a[0] in ks and a[3]]
def minimal(F): F=set(F); return [a for a in F if not any(b<a for b in F)]
def hit(F,r):
    F=list(minimal(F)); T=set()
    while F:
        c=collections.Counter(i for a in F for i in a); m=max(c.values()); j=r.choice(sorted(i for i in c if c[i]==m)); T.add(j); F=[a for a in F if j not in a]
    return T
COV=[frozenset(map(str,z)) for z in r2b['cov']]; ch={(f,q) for f,(fn,_) in SC.items() for q in fn}
COV=[frozenset((f,q,a,l) for f,q,_,a,l in z if (f,q) in ch) for z in r2b['cov']]
def cover(r):
    need=set().union(*COV); T=set(); o=list(range(n)); 
    while need:
        g=[(len(COV[i]&need),r.random(),i) for i in o]; m=max(g)
        if not m[0]: break
        T.add(m[2]); need-=COV[m[2]]
    return T
def fill(T,s,r):
    T=set(T); q=[i for i in range(n) if i not in T]; r.shuffle(q); return T|set(q[:max(0,s-len(T))])
cell=lambda lv:[frozenset(v) for v in (lambda d:([d[K[i][0] if lv==1 else K[i]].append(i) for i in range(n) if K[i][0]!='seed'],d.values())[1])(collections.defaultdict(list))]
C1,C2=cell(1),cell(2)      # one set for each form; one for each form and position
def two(cv,rm): return cv|rm
M=collections.defaultdict(list)
for rep in range(200):
    r=random.Random(rep); T=hit(fam('WR'),r) or {r.randrange(n)}; F1=hit(fam('WR')+C1,r) or T; F2=hit(fam('WR')+C2,r) or T; cv=cover(r); rm=hit(fam('R'),r) or {r.randrange(n)}
    Q={'one test':{r.randrange(n)},'coverage + removal':cv|rm,'RCS, code only':T,'random, same size as code only':fill((),len(T),r),'RCS with forms':F1,'random, same size as forms':fill((),len(F1),r),'coverage + removal, filled to forms':fill(cv|rm,len(F1),r),'coverage + removal, filled to positions':fill(cv|rm,len(F2),r),'RCS with forms and positions':F2,'random, same size as positions':fill((),len(F2),r),'whole pool':set(range(n))}
    for k,t in Q.items(): M[k].append(sorted(t))
# the real weakened version is run only now
r1=run(H.V1,P); 
if 'error' in r1: end('real version error',why=r1['error'])
B={i for i in range(n) if r1['res'][i]}; res={k:dict(caught=sum(bool(B&set(t)) for t in v)/len(v),size=st.mean(map(len,v))) for k,v in M.items()}
gen={}   # share of all generated weakened versions that each kind of test catches
F=[a[3] for a in A if a[0] in 'WR' and a[3]]
sf=f'{D}/second/{name}.json'; second=None
if os.path.exists(sf): z=json.load(open(sf)); a1,a2=run(H.V1,z),run(H.V2,z); second=[a1.get('res'),a2.get('res')]
for k,v in M.items(): gen[k]=st.mean(sum(bool(a&set(t)) for a in F)/len(F) for t in v) if F else None
# at the time of the first fix: does the changed input already get through?
bypass=None
try:
    c1=run(H.V1,S,cov=1); S1,w1=scope(H.V1,c1['cov']); keep=S; Q,QK=pool_of(w1,getattr(H,'CAP',1200)); q1=run(H.V1,Q); q0=run(H.V0,Q); q2=run(H.V2,Q); b=[(k,x,c) for k,x,a,b,c in zip(QK,Q,q1['res'],q0['res'],q2['res']) if a and b]; bypass=dict(tried=len(Q),through=len(b),closed_by_second_fix=sum(not c for *_,c in b),examples=[x for _,x,c in b if not c][:5])
except Exception as e: bypass=dict(error=repr(e)[:200])
end('ok',pool=n,seeds=ns,scope={f:list(map(list,v)) for f,v in SC.items()},versions_made=dict(tot),versions_run=dict(collections.Counter(a[0] for a in A)),not_working=sum(a[3] is None for a in A),no_effect=sum(a[3]==frozenset() for a in A),relapse=dict(collections.Counter(a[0] for a in A if a[3])),minimal=len(minimal(fam('WR'))),caught={k:round(v['caught'],2) for k,v in res.items()},methods=res,generated=gen,real_witnesses=len(B),real_kinds=dict(collections.Counter(K[i][0] for i in B)),forms=len(C1),forms_pos=len(C2),holds_code=any(a<=B for a in fam('WR')),holds_forms=any(a<=B for a in fam('WR')+C1),holds_pos=any(a<=B for a in fam('WR')+C2),left_open=len(left),left_examples=left[:5],bypass=bypass,A=[(a[0],a[1],a[2],sorted(a[3]) if a[3] is not None else None) for a in A],P=P,K=K,second=second,real=sorted(B),M={k:v[:1] for k,v in M.items()})
