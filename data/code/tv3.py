import sys; sys.path.insert(0,'/home/claude/p5/fg'); sys.path.insert(0,'/home/claude/p5')
import pickle, fixguard as G, atoms as T, multi as M, ast, copy, json, os, re, random, time, itertools, collections, xml.etree.ElementTree as ET, threading, traceback, shutil, glob
from core import undefined
from theory import B
from math import exp
AB=(0.69,2.71); Q=0.64
G.C.update(SINCE='2020-01-01',MAX_LINES=250,MAX_FILES=8)
BADSIG=re.compile(r'^(ImportError|ModuleNotFoundError|NameError|AttributeError|UnboundLocalError|_pytest|fixture)|unexpected keyword|positional argument|has no attribute|fixture .* not found|cannot import')
def pt(py,d,targets,env,t,to=20):
    """returns {test id: (status, signature)} or None"""
    x=os.path.abspath(f"{G.C['WORK']}/tmp/{os.getpid()}.xml"); os.makedirs(os.path.dirname(x),exist_ok=True)
    if os.path.exists(x): os.remove(x)
    rc,o=G.sh([py,'-m','pytest','-q','-o','cache_dir='+os.path.abspath(G.C['WORK']+f'/tmp/cache{os.getpid()}'),'-p','no:randomly','-p','no:xdist','-p','no:warnings',f'--timeout={to}','-o','addopts=','-o','asyncio_default_fixture_loop_scope=function','--continue-on-collection-errors',f'--junitxml={x}',*targets],d,t,env)
    if not os.path.exists(x) or rc in(3,4) or 'INTERNALERROR' in o: return None
    R={}
    try:
        for c in ET.parse(x).iter('testcase'):
            k=(c.get('classname') or '')+'::'+(c.get('name') or ''); s=('pass','')
            for ch in c:
                if ch.tag in('failure','error'):
                    m=(ch.get('message') or '').strip(); l=m.split('\n')[0]
                    sig='TIMEOUT' if 'Timeout' in l else 'DID NOT RAISE' if 'DID NOT' in m[:200] else ('AssertionError' if l.startswith(('assert','AssertionError')) else (re.match(r'[\w.]+',l) or [''])[0].split('.')[-1])
                    if BADSIG.search(l) : sig='INTERFACE'
                    s=('fail',sig)
                elif ch.tag=='skipped' and s[0]!='fail': s=('skip','')
            R[k]=s
    except Exception: return None
    return R
def tests_of(t):
    """{(class path, name): node}"""
    o={}
    def go(b,q):
        for n in b:
            if isinstance(n,ast.ClassDef): go(n.body,q+(n.name,))
            elif isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name.startswith('test'): o[(q,n.name)]=n
    go(t.body,()); return o
def is_check(s):
    if isinstance(s,ast.Assert): return True
    src=ast.unparse(s)[:400]
    if isinstance(s,(ast.With,ast.AsyncWith)): return bool(re.search(r'raises|assertRaises|warns',src.split('\n')[0]))
    return isinstance(s,ast.Expr) and bool(re.search(r'\b(assert\w*|check\w*|fail\w*)\(',src.split('\n')[0]))
def mut_str(s,rng,tok):
    b=isinstance(s,bytes); z=s.decode('latin1') if b else s; r=rng.random(); i=rng.randint(0,len(z)); t=rng.choice(tok) if tok else 'a'
    if len(z)>200000: z2=z[:len(z)//2] if r<.5 else z+z[:10]
    elif r<.25: z2=z[:i]+t+z[i:]
    elif r<.35 and z: z2=z[:i]+z[i+1:]
    elif r<.45: z2=z.swapcase() if z.swapcase()!=z else z+'x'
    elif r<.55: z2=t+z
    elif r<.65: z2=z+t
    elif r<.75: z2=z*2
    elif r<.85: z2=z[:i]+rng.choice(['\n','\r','\t',' ','\x00','/','\\','%2e','..',';',"'",'"','<','&','\x0b','\u00a0' if not b else '\xa0'])+z[i:]
    elif r<.93: z2=re.sub(r'[A-Za-z]+',lambda m:m[0][::-1],z,count=1)
    else: z2=t
    return z2.encode('latin1','ignore') if b else z2
def variants(fn,rng,tok,n):
    out=[]; seen={ast.dump(fn)}
    def add(f,why):
        k=ast.dump(f)
        if k not in seen: seen.add(k); out.append((f,why))
    ch=[i for i,s in enumerate(fn.body) if is_check(s)]
    if len(ch)>1:
        for i in ch[:12]:
            f=copy.deepcopy(fn); f.body=[s for j,s in enumerate(f.body) if j==i or j not in ch]; add(f,'one check kept')
    base=[fn]+[f for f,_ in out]; tr=0
    while len(out)<n and tr<n*6:
        tr+=1; f=copy.deepcopy(rng.choice(base)); doc=f.body[0].value if f.body and isinstance(f.body[0],ast.Expr) and isinstance(getattr(f.body[0],'value',None),ast.Constant) else None
        L=[x for x in ast.walk(f) if isinstance(x,ast.Constant) and x is not doc and type(x.value) in(str,bytes,int) and not (type(x.value) is str and len(x.value)==0)]
        J=[x for x in ast.walk(f) if isinstance(x,ast.JoinedStr)]; js={id(c) for x in J for c in ast.walk(x)}; L=[x for x in L if id(x) not in js]
        if not L: break
        for x in rng.sample(L,min(len(L),1 if rng.random()<.7 else 2)):
            if type(x.value) is int: x.value=rng.choice([x.value+1,x.value-1,x.value*2,0,-x.value,x.value+10])
            else:
                try: x.value=mut_str(x.value,rng,tok)
                except Exception: pass
        add(f,'literal changed')
    return out
def write_variants(src,sel,rng,tok,n):
    """module that keeps fixtures and helpers, drops all tests, and holds the variants of the selected tests"""
    t=ast.parse(src); V={}
    def go(b,q):
        o=[]
        for x in b:
            if isinstance(x,ast.ClassDef): x.body=go(x.body,q+(x.name,)) or [ast.Pass()]; o.append(x)
            elif isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)) and x.name.startswith('test'):
                if (q,x.name) in sel:
                    vs=[(copy.deepcopy(x),'shipped test')]+variants(x,rng,tok,n)
                    for i,(f,why) in enumerate(vs): f.name=f'test_fgv{len(V)}'; V[f.name]=dict(cls='.'.join(q),origin=x.name,why=why,code=ast.unparse(f)); o.append(f)
            else: o.append(x)
        return o
    t.body=go(t.body,()); return ast.unparse(ast.fix_missing_locations(t)),V
def setup(py,d,targets,env):
    """install test dependencies that pytest reports as missing"""
    PK={'yaml':'pyyaml','attr':'attrs','dateutil':'python-dateutil','jaraco':'jaraco.path','OpenSSL':'pyopenssl','bs4':'beautifulsoup4','PIL':'pillow','jwt':'pyjwt','Crypto':'pycryptodome','sklearn':'scikit-learn','google':'protobuf','pkg_resources':'setuptools<81'}
    for _ in range(6):
        rc,o=G.sh([py,'-m','pytest','-q','--collect-only','-p','no:warnings','-o','addopts=',*targets],d,120,env); m=re.search(r"No module named '([\w.]+)'",o)
        if not m: break
        n=m[1]; n=n if n.startswith('jaraco.') else n.split('.')[0]; G.sh([py,'-m','pip','install','-q','--disable-pip-version-check','-U',PK.get(n,n.replace('_','-'))],d,200)
def cp(c,n,a=.05):
    """exact 95% interval"""
    from math import comb
    def bis(f):
        l,h=0.,1.
        for _ in range(50):
            m=(l+h)/2; l,h=(m,h) if f(m) else (l,m)
        return l
    tail=lambda p:sum(comb(n,i)*p**i*(1-p)**(n-i) for i in range(c,n+1)); low=lambda p:sum(comb(n,i)*p**i*(1-p)**(n-i) for i in range(0,c+1))
    return (0. if c==0 else bis(lambda p:tail(p)<a/2)),(1. if c==n else bis(lambda p:low(p)>a/2))
def assertion_judge(r,d,py,env,news,olds,sel,res,rng,NV=60):
    """judge 1: shipped security tests and their variants. returns (witnesses, variant files, meta data)"""
    if not sel: res['judge1']='no changed test'; return {},{},{}
    f1=pt(py,d,list(sel),env,240)
    if not f1: res['judge1']='changed tests do not run'; return {},{},{}
    G.put(d,olds); v1=pt(py,d,list(sel),env,300); G.put(d,news)
    if not v1: res['judge1']='changed tests do not run on the vulnerable version'; return {},{},{}
    sec=set()
    for f,c in sel.items():
        for q,n in c:
            ids=[i for i in f1 if i.split('::')[-1].split('[')[0]==n and (not q or i.split('::')[0].endswith('.'.join(q)))]
            if any(f1[i][0]=='pass' and v1.get(i,('',''))[0]=='fail' for i in ids): sec.add((f,q,n))
    res['changed_tests']=sum(map(len,sel.values())); res['security_tests']=len(sec)
    if not sec: res['judge1']='changed tests do not show the flaw'; return {},{},{}
    tok=[]
    for f in news: tok+=[x for x in G.literals([news[f]])^G.literals([olds[f]]) if isinstance(x,str) and 0<len(x)<30]
    tok=sorted(set(tok))[:60]; per=max(12,NV//max(1,len(sec))); VF={}; META={}
    for f in sorted({x[0] for x in sec}):
        s,V=write_variants(G.gshow(d,r['fix'],f),{(q,n) for g,q,n in list(sorted(sec))[:8] if g==f},rng,tok,per); g=os.path.join(os.path.dirname(f),f'test_fgvar_{len(VF)}.py')
        if V: VF[g]=s; META.update({(os.path.basename(g)[:-3],n):dict(v,file=f) for n,v in V.items()})
    rv=lambda:run_variants(py,d,env,VF)
    a1=rv(); a2=rv(); G.put(d,olds); b1=rv(); b2=rv(); G.put(d,news)
    if not a1 or not a2 or not b1 or not b2: res['judge1']='variants do not run'; return {},{},{}
    W={i:b1[i][1] for i in b1 if a1.get(i,('',))[0]=='pass'==a2.get(i,('',))[0] and b1[i][0]=='fail'==b2.get(i,('',))[0] and b1[i][1]==b2[i][1]!='INTERFACE'}
    if not W: res['judge1']='only interface failures'; return {},{},{}
    meta=lambda i:next((v for (g,x),v in META.items() if x==i.split('::')[-1].split('[')[0] and g in i),None)
    fn=collections.defaultdict(list)
    for i in W: fn[i.split('::')[-1].split('[')[0]+'@'+i.split('::')[0]].append(i)
    pr={'shipped test':0,'one check kept':1}; rank=lambda z:pr.get((meta(fn[z][0]) or {}).get('why'),2); keep=sorted(fn,key=lambda z:(rank(z),z)); lit=[z for z in keep if rank(z)==2]; rng.shuffle(lit); keep=[z for z in keep if rank(z)<2][:24]+lit[:36]; W={i:W[i] for z in keep for i in fn[z]}; names={z.split('@')[0] for z in keep}
    for g in list(VF):
        t=ast.parse(VF[g])
        def cut(b):
            o=[]
            for x in b:
                if isinstance(x,ast.ClassDef): x.body=cut(x.body) or [ast.Pass()]
                if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)) and x.name.startswith('test_fgv') and x.name not in names: continue
                o.append(x)
            return o
        t.body=cut(t.body); VF[g]=ast.unparse(t)
    res['judge1']='ok'; return W,VF,META
def run_variants(py,d,env,VF):
    if not VF: return {}
    for g,s in VF.items(): open(f'{d}/{g}','w').write(s)
    x=pt(py,d,list(VF),env,240,10)
    for g in VF:
        if os.path.exists(f'{d}/{g}'): os.remove(f'{d}/{g}')
    return x
def refusal_judge(r,res):
    """judge 2: inputs that the fix refuses by an explicit raise and that the vulnerable version accepts (or where it hangs or crashes)"""
    f=f"{os.path.abspath(G.C['WORK'])}/rec/{r['project']}_{r['fix'][:10]}/state.pkl"
    if not os.path.exists(f):
        G.C.update(LATER=0,MAX_WEAK=1,SUITE_T=120,INPUTS=1500)
        try: x=G.analyse(dict(r)); res['judge2']=x['status']
        except Exception as e: res['judge2']='error '+repr(e)[:80]
    if not os.path.exists(f): return [],{}
    st=pickle.load(open(f,'rb')); S=[x for x in st['keep'] if x[4]=='S']; random.Random(r['fix']).shuffle(S); res['judge2']='ok' if S else 'no refused input'; return S[:40],dict(FG_NAMES=json.dumps(st['names'])) if 'names' in st else {}
def analyse(r,out,KMAX=40,budget=600,audit=10):
    t00=time.time(); p=r['project']; d=os.path.abspath(f"{G.C['WORK']}/repos/{p}"); res=dict(project=p,cve=r['cve'],fix=r['fix'],date=r['date'],repo=r['repo'])
    def done(s,**k): res.update(status=s,secs=round(time.time()-t00),**k); G.git(d,'checkout','-qf',r['head']); G.git(d,'clean','-fdq','-e','*.egg-info'); json.dump(res,open(out,'w')); return res
    def start(): G.git(d,'reset','-q','--hard'); G.git(d,'clean','-fdq','-e','*.egg-info'); G.git(d,'checkout','-qf',r['fix'])
    start(); news={f:G.gshow(d,r['fix'],f) for f in r['src']}; olds={f:G.gshow(d,r['parent'],f) for f in r['src']}
    if not all(x and G.okparse(x) for x in [*news.values(),*olds.values()]): return done('source_unparsable')
    news={f:s for f,s in news.items() if G.dump(s)!=G.dump(olds[f])}; olds={f:olds[f] for f in news}
    if not news: return done('no_semantic_change')
    A=T.atoms(olds,news); k=len(A); res['k']=k
    if not 1<=k<=KMAX: return done('more_than_40_parts')
    tf=[f for f in G.git(d,'diff','--name-only','--diff-filter=AM',r['parent'],r['fix'])[1].split('\n') if f.endswith('.py') and G.istest(f) and os.path.basename(f)!='conftest.py']; sel={}
    for f in tf:
        try: n=tests_of(ast.parse(G.gshow(d,r['fix'],f))); o=tests_of(ast.parse(G.gshow(d,r['parent'],f) or ''))
        except SyntaxError: continue
        c={q for q,x in n.items() if q not in o or ast.dump(o[q])!=ast.dump(x)}
        if c: sel[f]=c
    res['ships_test']=bool(sel); py=G.venv(p,d); G.sh([py,'-m','pip','install','-q','--disable-pip-version-check','-e','.'],d,300); env=G.penv(d,PYTHONPYCACHEPREFIX=f'/tmp/none{os.getpid()}')
    td=[x for x in('tests','test','testing','t') if os.path.isdir(f'{d}/{x}')] or sorted({os.path.relpath(os.path.dirname(y),d) for y in glob.glob(f'{d}/**/test_*.py',recursive=True) if '/node_modules/' not in y})[:6]
    if not td: return done('project_has_no_tests')
    setup(py,d,list(sel) or td,env)
    good=lambda s:s and sum(v[0]=='pass' for v in s.values())>=5
    t1=time.time(); s1=pt(py,d,td,env,150); ts=time.time()-t1; tg=td; res['suite']='complete'
    if not good(s1) or ts>40:
        mods={os.path.basename(f)[:-3] if not f.endswith('__init__.py') else os.path.basename(os.path.dirname(f)) for f in news}; tg=sorted(set(sel)|{f for x in td if os.path.isdir(f'{d}/{x}') for f in [os.path.relpath(y,d) for y in glob.glob(f'{d}/{x}/**/test*.py',recursive=True)] if any(re.search(r'\b'+re.escape(m)+r'\b',open(f'{d}/{f}',errors='replace').read()) for m in mods)})[:40]; res['suite']='test files that name a changed module'
        if tg: t1=time.time(); s1=pt(py,d,tg,env,200); ts=time.time()-t1
        if (not good(s1) or ts>70) and sel: tg=sorted(sel); t1=time.time(); s1=pt(py,d,tg,env,200); ts=time.time()-t1; res['suite']='changed test files'
    s2=pt(py,d,tg,env,240) if good(s1) else None
    if not good(s1) or not s2: return done('test_suite_unusable')
    ref={i for i in s1 if s1[i][0]=='pass'==s2.get(i,('',))[0]}; res.update(suite_tests=len(ref),suite_secs=round(ts,1)); full=dict(olds)
    share=sum(v[0]!='fail' for v in s1.values())/len(s1); res['suite_share_not_failing']=round(share,3)
    if sel:                                                                  # R14: the changed tests must really run and pass on the fixed version
        w=pt(py,d,sorted(sel),env,240) or {}; nm={q[-1] if isinstance(q,tuple) else q for c in sel.values() for q in c}; own={i:v for i,v in w.items() if i.split('::')[-1].split('[')[0] in nm}
        res['changed_tests_run']=dict(collections.Counter(v[0] for v in own.values()))
        if not any(v[0]=='pass' for v in own.values()) or any(v[0]=='fail' for v in own.values()): return done('changed_tests_do_not_pass_here')
    if share<0.9: return done('test_suite_mostly_broken_here')
    G.put(d,full); x1=pt(py,d,tg,env,300); x2=pt(py,d,tg,env,300); G.put(d,news)
    if not x1 or not x2: return done('vulnerable_version_unusable')
    F=[i for i in ref if x1.get(i,('',))[0]!='pass' and x2.get(i,('',))[0]!='pass']; res['full_noticed']=len(F); res['full_sigs']=sorted({x1.get(i,('',''))[1] for i in F})[:6]
    if not F:
        if res['suite']!='complete':                                       # a claim of silence is checked with the complete suite
            z1=pt(py,d,td,env,400); 
            if good(z1):
                G.put(d,full); z2=pt(py,d,td,env,500); G.put(d,news); z3=pt(py,d,td,env,400)
                if z2 and z3:
                    F2=[i for i in z1 if z1[i][0]=='pass'==z3.get(i,('',))[0] and z2.get(i,('',))[0]!='pass']; res['full_noticed_complete_suite']=len(F2)
                    if F2: return done('noticed_only_outside_subset')
        return done('ok',EC=0.0,EC_ci=(0.,0.),zero=True,silent_distance=None)
    rng=random.Random(r['fix']); W,VF,META=assertion_judge(r,d,py,env,news,olds,sel,res,rng)
    meta=lambda i:next((v for (g,x),v in META.items() if x==i.split('::')[-1].split('[')[0] and g in i),None)
    S,ev=refusal_judge(r,res); start(); G.put(d,news); JW={f'refusal::{j}':'refused input accepted' for j in range(len(S))}; ks=[x[0] for x in S]; renv=dict(env,FG_MAXTO='6',**ev)
    if S:                                                                     # both judges must agree with their own reference
        o=G.replay(py,d,ks,renv,60); G.put(d,full); o2=G.replay(py,d,ks,renv,60); G.put(d,news); JW={f'refusal::{j}':'refused input accepted' for j in range(len(S)) if not G.relapse(o[j],S[j][2],S[j][3]) and G.relapse(o2[j],S[j][2],S[j][3])}
    res.update(witnesses1=len(W),witnesses2=len(JW),signatures=dict(collections.Counter(W.values()))); W={**W,**JW}
    if not W: return done('no_relapse_input')
    rv=lambda:run_variants(py,d,env,VF)
    # ---- loss as a process ----
    st=dict(rec=r,news=news,olds=olds); WK=M.weak(st,A); b0=undefined(news) or set(); rr={i for i,a in enumerate(A) if a['kind']=='Return'}; ALL=frozenset(range(k)); mods=[G.modname(d,f) for f in news]
    F0=lambda s:T.build(news,[A[i] for i in sorted(s)]); sc={ALL:1}; hit={ALL:list(W)}; tc={}; work={frozenset():True,ALL:True}; runs=collections.Counter(); why={}; t0=time.time(); late=lambda: time.time()-t0>budget
    def works(s):
        if s not in work:
            u=None if (s&rr and s!=ALL) else undefined(F0(s)); work[s]=not(u is None or u-b0)
        return work[s]
    def imp(files):
        G.put(d,files); rc,_=G.sh([py,'-c','import '+','.join(mods)],d,60,env); return rc==0
    def sig_run(files,key=None):
        if not imp(files): G.put(d,news); return None
        x=rv() or {}; y=G.replay(py,d,ks,renv,60) if JW else []; G.put(d,news); runs['replay']+=1
        return [i for i,s in W.items() if (x.get(i,('',''))==('fail',s) if i not in JW else G.relapse(y[int(i.split('::')[1])],*S[int(i.split('::')[1])][2:4]))]
    def tau_run(files):
        G.put(d,files); x=pt(py,d,tg,env,300); G.put(d,news); runs['suite']+=1; bad=None if x is None else [i for i in ref if x.get(i,('',))[0]!='pass']; return int(bad is None or bool(bad)),(bad or [])[:4]
    def sigma(s,infer=True):
        if s in sc: return sc[s]
        if infer:
            if any(v==1 and u<=s for u,v in sc.items()): return 1
            if any(v==0 and s<=u for u,v in sc.items()): return 0
        h=sig_run(F0(s)); 
        if h is None: work[s]=False; return None
        hit[s]=h; sc[s]=int(bool(h)); return sc[s]
    def tau(s,infer=True):
        if s in tc: return tc[s]
        if infer:
            if any(v==1 and u<=s for u,v in tc.items()): return 1
            if any(v==0 and s<=u for u,v in tc.items()): return 0
        tc[s],why[s]=tau_run(F0(s)); return tc[s]
    import math
    ords=list(itertools.permutations(range(k))) if k<=5 else [tuple(rng.sample(range(k),k)) for _ in range(200)]
    c=n=0; ent=collections.Counter(); ex=[]
    for o in ords:
        if late(): res['truncated']=True; break
        ch=[]; q=set()
        for i in o: q.add(i); ch.append(frozenset(q))
        lo,hi=-1,None; ch=[x for x in ch if works(x)]; hi=len(ch)-1
        while hi-lo>1:                                                       # bisection for the moment the flaw returns
            m=(lo+hi)//2; v=sigma(ch[m])
            if v is None: ch.pop(m); hi-=1; continue
            if v: hi=m
            else: lo=m
        e=ch[hi]; t=tau(e); n+=1; c+=t; ent[(e,t)]+=1
        if not t:
            z=next((x-hi for x in range(hi+1,len(ch)) if any(v==1 and u<=ch[x] for u,v in tc.items())),None)
            if z is None:
                lo2,hi2=hi,len(ch)-1
                if hi2>lo2 and tau(ch[-1]):
                    while hi2-lo2>1:
                        m=(lo2+hi2)//2
                        if tau(ch[m]): hi2=m
                        else: lo2=m
                    z=len(ch[hi2])-len(e)
            ex.append(z)
    if not n: return done('time_limit')
    res.update(orders=n,all_orders=k<=5,EC=c/n,EC_ci=cp(c,n) if k>5 else (c/n,c/n),runs_replay=runs['replay'],runs_suite=runs['suite'],full_caught=tau(ALL),exposure=[z for z in ex if z is not None],exposure_never=sum(z is None for z in ex))
    # audits of both inferences
    au=[0,0,0,0]; seen=set(sc); P=[frozenset(rng.sample(range(k),rng.randint(1,k))) for _ in range(60)]
    for s in P:
        if au[0]>=audit or late(): break
        if s in seen or not works(s): continue
        a=sigma(s); 
        if s in sc or a is None: continue
        b=sigma(s,False); 
        if b is None: continue
        au[0]+=1; au[1]+=a!=b
    for s in P:
        if au[2]>=audit or late(): break
        if s in tc or not works(s) or sigma(s)!=1: continue
        a=tau(s); 
        if s in tc: continue
        au[2]+=1; au[3]+=a!=tau(s,False)
    res['audit']=au
    # smallest silent relapses
    SM={}
    for (e,t),_ in ent.items():
        if t: continue
        s=set(e)
        for i in sorted(e):
            q=frozenset(s-{i})
            if q and works(q) and sigma(q,False)==1: s.discard(i)
        q=frozenset(s); 
        if sigma(q,False)==1: SM[q]=tau(q,False)
    conf={}
    for q in list(SM)[:8]: v,_=tau_run(F0(q)); conf[q]=v
    # single parts, for the comparison with single-change checks
    one=[]
    if k<=20:
        for i in range(k):
            q=frozenset([i])
            if late() or not works(q): continue
            a=sigma(q,False)
            if a is None: continue
            one.append((i,a,tau(q,False)))
    weak=[]
    for i,wk in enumerate(WK[:12]):
        for op,rp in wk:
            if late(): break
            fs=T.build(news,[dict(A[i],repl=rp)]); u=undefined(fs)
            if u is None or u-b0: continue
            h=sig_run(fs)
            if not h: weak.append((i,op,0,None)); continue
            v,_=tau_run(fs); v2=v if v else tau_run(fs)[0]; weak.append((i,op,1,max(v,v2),sorted({x.split('::')[-1].split('[')[0] for x in h})[:6]))
    # new tests: greedy choice among variants that already ran and failed in the silent entry states
    miss={e:m for (e,t),m in ent.items() if not t}; left=set(miss); new=[]
    for e in left: sigma(e,False)
    while left:
        cc=collections.Counter()
        for e in left:
            for x in {h.split('[')[0] for h in hit.get(e,[])}: cc[x]+=miss[e]
        if not cc: break
        x=max(sorted(cc),key=lambda z:cc[z]); left={e for e in left if not any(h.split('[')[0]==x for h in hit.get(e,[]))}; new.append(dict(id=x,**(meta(x) or {}),EC=1-sum(miss[e] for e in left)/n))
    fm=lambda q:sorted(i+1 for i in q); res.update(silent=[dict(parts=fm(q),confirmed=conf.get(q)==0 and SM[q]==0,judges=sorted({'refusal' if h in JW else 'assertion' for h in hit[q]}),witness=[dict(id=h,sig=W[h],**((meta(h) or {}) if h not in JW else dict(function='.'.join(ks[int(h.split('::')[1])][:2]),args=G._show(py,d,env,ks[int(h.split('::')[1])])[:300],fixed=str(S[int(h.split('::')[1])][1].get(S[int(h.split('::')[1])][3]))[:120],vulnerable=str(S[int(h.split('::')[1])][2].get(S[int(h.split('::')[1])][3]))[:120]))) for h in sorted(hit[q],key=lambda h:h in JW)[:2]+[h for h in hit[q] if h in JW][:1]]) for q in SM],silent_distance=min([len(q) for q in SM if SM[q]==0],default=None),single=one,weak=weak,new_tests=new,timing_only=all(W[i]=='TIMEOUT' for i in W),parts=[dict(file=a['file'],line=a['lo']+1,kind=a['kind'],text=''.join(news[a['file']].splitlines(True)[a['lo']:a['hi']])[:900],before=a['repl'][:600],weak=[(o,t[:600]) for o,t in WK[i]]) for i,a in enumerate(A)],sigma=[(fm(q),v) for q,v in sc.items()],tau=[(fm(q),v,why.get(q)) for q,v in tc.items()],runs_total=dict(runs))
    return done('ok')
if __name__=='__main__':
    G.C['WORK']=sys.argv[1]; OUT=sys.argv[2]; P=sys.argv[3].split(','); mx=int(sys.argv[4]); os.makedirs(OUT,exist_ok=True); os.makedirs(G.C['WORK']+'/tmp',exist_ok=True); os.makedirs(G.C['WORK']+'/repos',exist_ok=True)
    for p in P:
        try: A=G.advisories('/home/claude/pilot/advdb',[p]); recs,sk,rc=G.pick(p,A[p])
        except Exception as e: print('##',p,'no records',repr(e)[:60],flush=True); continue
        recs=[r for r in recs]; random.Random(p).shuffle(recs); print('##',p,'fixes',len(recs),dict(sk),flush=True); n=0
        for r in recs:
            f=f"{OUT}/{p}_{r['fix'][:10]}.json"
            if os.path.exists(f): continue
            try: x=analyse(r,f)
            except Exception: x=dict(project=p,cve=r['cve'],fix=r['fix'],status='error',why=traceback.format_exc()[-600:]); json.dump(x,open(f,'w'))
            print(p,x['cve'][:18],x['status'],x.get('secs'),'k',x.get('k'),{z:x.get(z) for z in('ships_test','full_noticed','judge1','judge2','witnesses1','witnesses2','orders','runs_replay','runs_suite','audit','full_caught','silent_distance') if z in x},'EC',x.get('EC'),'silent',[(z['parts'],z['confirmed']) for z in x.get('silent',[])][:4],'weak silent',sum(1 for z in x.get('weak',[]) if z[2] and not z[3]),x.get('why','')[-200:],flush=True)
            n+=x['status']=='ok'
            if n>=mx: break
    print('DONE',flush=True)
