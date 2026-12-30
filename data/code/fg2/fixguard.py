import ast, difflib, os, re, sys, json, subprocess as S, pickle, random, shutil, collections, time, xml.etree.ElementTree as ET, threading, itertools, math
try: import tomllib
except ImportError: import tomli as tomllib
HERE=os.path.dirname(os.path.abspath(__file__))
C=dict(WORK='work',SINCE='2022-01-01',MAX_LINES=150,MAX_FILES=6,INPUTS=1500,MAX_WEAK=14,T=0.5,SUITE_T=240,SEED=7,LATER=4,PY=sys.executable,DMAX=300)
COMPS=['kind','effects','type','value','state','eargs']      # coarse -> fine
def sh(cmd,cwd=None,t=300,env=None,inp=None):
    p=S.Popen(cmd,cwd=cwd,stdout=S.PIPE,stderr=S.STDOUT,stdin=S.PIPE if inp else S.DEVNULL,env=env,start_new_session=True)
    try: o,_=p.communicate(inp,timeout=t); return p.returncode,o.decode('utf8','replace')
    except S.TimeoutExpired:
        import signal
        try: os.killpg(p.pid,signal.SIGKILL)
        except Exception: p.kill()
        p.communicate(); return -9,'TIMEOUT'
def git(d,*a,t=300): return sh(['git','-C',d,*a],t=t)
def gshow(d,rev,f):
    r=S.run(['git','-C',d,'show',f'{rev}:{f}'],capture_output=True); return None if r.returncode else r.stdout.decode('utf8','replace')
istest=lambda f: bool(re.search(r'(^|/)(tests?|testing|t)(/|$)|(^|/)test_[^/]*$|_tests?\.py$|conftest',f))
nosrc=lambda f: bool(re.search(r'(^|/)(docs?|examples?|benchmarks?|tools|scripts)/|__version__|_version|(^|/)version\.py|setup\.py|noxfile|tasks\.py',f))
# ---------- 1. selection ----------
def advisories(db,projects):
    import yaml, glob
    L=getattr(yaml,'CSafeLoader',yaml.SafeLoader); out={}
    for p in projects:
        for f in sorted(glob.glob(f'{db}/vulns/{p}/*.yaml')):
            d=yaml.load(open(f),Loader=L)
            if d.get('withdrawn'): continue
            c=set(); intro=set()
            for r in d.get('references',[]):
                m=re.match(r'https://github.com/([^/]+/[^/]+)/commit/([0-9a-f]{7,40})',r['url'])
                if m: c.add((m[1].lower(),m[2],0))
            for a in d.get('affected',[]):
                for r in a.get('ranges',[]):
                    if r['type']=='GIT':
                        rp=re.sub(r'\.git$','',r.get('repo','').replace('https://github.com/','').lower())
                        for e in r['events']:
                            if 'fixed' in e: c.add((rp,e['fixed'],1))
                            if e.get('introduced','0')!='0': intro.add(e['introduced'][:7])
            ids=[d['id']]+d.get('aliases',[])
            c={x for x in c if x[1][:7] not in intro}            # advisories also link the commit that introduced the bug
            if c: out.setdefault(p,{})[next((i for i in ids if i.startswith('CVE')),d['id'])]=sorted(c)
    return out
def pick(p,rows):
    """one record per usable fix commit on the default branch; everything skipped is counted with a reason"""
    rc=collections.Counter(r for v in rows.values() for r,_,_ in v).most_common(1)[0][0]; d=f"{C['WORK']}/repos/{p}"
    if not os.path.isdir(d):
        r,o=sh(['git','clone','-q',f'https://github.com/{rc}',d],t=600)
        if r: return [],{'clone_failed':len(rows)},rc
    git(d,'checkout','-qf','HEAD'); head=git(d,'rev-parse','origin/HEAD')[1].strip()
    if ' ' in head or len(head)!=40: head=git(d,'rev-parse','HEAD')[1].strip()
    sk=collections.Counter(); use={}
    for cve,v in rows.items():
        hs=[]; ev=set()
        for r,h,isfix in v:
            if r!=rc: continue
            x,o=git(d,'rev-parse','--verify','-q',h+'^{commit}'); o=o.strip()
            if x==0 and git(d,'merge-base','--is-ancestor',o,head)[0]==0 and o not in hs: hs.append(o)
            if x==0 and isfix: ev.add(o)
        if not hs: sk['not_on_default_branch']+=1; continue
        best=None
        for h in hs:
            par=git(d,'rev-list','--parents','-n1',h)[1].split()
            if len(par)<2: continue
            fs=[f for f in git(d,'diff','--name-only','--diff-filter=M',par[1],h)[1].split('\n') if f]
            src=[f for f in fs if f.endswith('.py') and not istest(f) and not nosrc(f)]
            n=sum(int(x) for l in git(d,'diff','--numstat',par[1],h,'--',*src)[1].split('\n') if l for x in l.split('\t')[:2] if x.isdigit()) if src else 0
            rank=(h in ev,int(git(d,'show','-s','--format=%ct',h)[1].split()[-1]))      # commits marked as fixed first, then the latest one
            if src and (best is None or rank>best['rank']): best=dict(rank=rank,candidates=len(hs),project=p,repo=rc,cve=cve,fix=h,parent=par[1],src=src,lines=n,date=git(d,'show','-s','--format=%cs',h)[1].strip()[-10:],head=head)
        if not best: sk['no_python_source_change']+=1
        elif best['date']<C['SINCE']: sk['before_'+C['SINCE']]+=1
        elif best['lines']>C['MAX_LINES'] or len(best['src'])>C['MAX_FILES']: sk['too_large_or_tangled']+=1
        elif best['fix'] in use: use[best['fix']]['cve']+='+'+cve; sk['same_commit_as_other_cve']+=1
        else: use[best['fix']]=best
    return list(use.values()),dict(sk),rc
# ---------- 2. weakenings of a fix ----------
def dump(s):
    t=ast.parse(s)
    for n in ast.walk(t):
        if isinstance(n,(ast.Module,ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)) and n.body and isinstance(n.body[0],ast.Expr) and isinstance(n.body[0].value,ast.Constant) and isinstance(n.body[0].value.value,str):
            n.body=n.body[1:] or [ast.Pass()]
    return ast.dump(t)
def okparse(s):
    try: ast.parse(s); return True
    except Exception: return False
def blocks(old,new):
    a,b=old.splitlines(True),new.splitlines(True); ops=[o for o in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes() if o[0]!='equal']
    def build(rem):
        out=[];p=0
        for i,(t,i1,i2,j1,j2) in enumerate(ops):
            out+=b[p:j1]+(a[i1:i2] if i in rem else b[j1:j2]); p=j2
        return ''.join(out+b[p:])
    return ops,build
def seg_edits(new,lines):
    """operator weakenings on AST nodes that lie on lines the fix added or changed"""
    t=ast.parse(new); L=new.splitlines(True); off=[0]
    for l in L: off.append(off[-1]+len(l.encode()))
    B=new.encode(); pos=lambda ln,c: off[ln-1]+c; res=[]
    def rep(n,txt,op): res.append((op,n.lineno,(B[:pos(n.lineno,n.col_offset)]+txt.encode()+B[pos(n.end_lineno,n.end_col_offset):]).decode('utf8','replace')))
    U=ast.unparse
    for n in ast.walk(t):
        if not hasattr(n,'lineno') or not any(x in lines for x in range(n.lineno,min(n.end_lineno,n.lineno+3)+1)): continue
        hit=n.lineno in lines
        if isinstance(n,(ast.If,ast.IfExp)) and n.test.lineno in lines:
            rep(n.test,'(False)','guard never fires'); rep(n.test,'(True)','guard always fires')
        if isinstance(n,ast.BoolOp):
            for i,v in enumerate(n.values):
                r=[x for x in n.values if x is not v]; rep(n,'('+U(r[0] if len(r)==1 else ast.BoolOp(n.op,r))+')','condition operand dropped')
        if hit and isinstance(n,ast.Compare) and len(n.ops)==1:
            m={ast.Lt:ast.LtE,ast.LtE:ast.Lt,ast.Gt:ast.GtE,ast.GtE:ast.Gt}.get(type(n.ops[0]))
            if m: rep(n,'('+U(ast.Compare(n.left,[m()],n.comparators))+')','boundary moved')
        if isinstance(n,(ast.Tuple,ast.List,ast.Set)) and isinstance(getattr(n,'ctx',ast.Load()),ast.Load) and 2<=len(n.elts)<=40:
            for e in n.elts[:40]:
                if e.lineno in lines: r=[x for x in n.elts if x is not e]; rep(n,U(type(n)(r,ast.Load()) if not isinstance(n,ast.Set) else ast.Set(r)),'list entry dropped')
        if hit and isinstance(n,ast.Call):
            if len(n.args)==1 and not n.keywords and not isinstance(n.args[0],ast.Starred): rep(n,'('+U(n.args[0])+')','wrapping call removed')
            if not n.args and isinstance(n.func,ast.Attribute): rep(n,'('+U(n.func.value)+')','method call removed')
            for kw in n.keywords:
                if kw.arg: rep(n,U(ast.Call(n.func,n.args,[x for x in n.keywords if x is not kw])),'keyword argument dropped')
        if hit and isinstance(n,ast.Raise): rep(n,'pass','raise removed')
        if hit and isinstance(n,ast.Constant) and type(n.value) is int and n.value>9: rep(n,str(n.value*1000),'limit enlarged')
    return res
def weakenings(olds,news,rng):
    """returns full removal + block removals + operator weakenings; each is {file:text}"""
    full={f:olds[f] for f in news}; W=[]; seen={tuple(dump(news[f]) for f in news)}; glued=0; blk=[]
    def add(kind,desc,ch):
        tx={**news,**ch}
        if not all(okparse(x) for x in ch.values()): return None
        k=tuple(dump(tx[f]) for f in news)
        if k in seen: return False
        seen.add(k); W.append(dict(kind=kind,desc=desc,files=ch)); return True
    nb=0
    for f in news:
        ops,build=blocks(olds[f],news[f]); bad=[]
        for i,o in enumerate(ops):
            r=add('block',f'{f}:{o[3]+1}-{o[4]}',{f:build({i})})
            if r is None: bad.append(i)
            elif r: blk.append((f,i,len(W)-1)); nb+=1
        if len(bad)>1 and len(bad)<len(ops): add('block',f'{f}: {len(bad)} linked blocks',{f:build(set(bad))})
        glued+=len(bad)
    seen.add(tuple(dump(full[f]) for f in news))        # a one-block fix keeps its block as a cut; no other weakening may repeat the full removal
    ops_=[]
    for f in news:
        ops,_=blocks(olds[f],news[f]); ln={x for o in ops for x in range(o[3]+1,o[4]+1)}
        for op,l,txt in seg_edits(news[f],ln): ops_.append((op,f'{f}:{l}',{f:txt}))
    rng.shuffle(ops_); by=collections.defaultdict(list)
    for o in ops_: by[o[0]].append(o)
    while by and len(W)<C['MAX_WEAK']:                       # round-robin over operator types
        for k in list(by):
            if not by[k]: del by[k]; continue
            o=by[k].pop(); 
            if len(W)<C['MAX_WEAK']: add(o[0],o[1],o[2])
    pairs=[(x,y) for x,y in itertools.combinations(blk,2)][:0]
    return dict(kind='full removal',desc='all changes of the fix undone',files=full),W,blk
# ---------- 3. environment, tests, carving ----------
def venv(p,d):
    v=os.path.abspath(f"{C['WORK']}/env/{p}"); py=v+'/bin/python'
    if not os.path.exists(v+'/.ok'):
        sh([C['PY'],'-m','virtualenv','-q',v],t=200); P=[py,'-m','pip','install','-q','--disable-pip-version-check']
        sh([*P,'-e','.'],d,500); ex,gr=[],[]
        try:
            t=tomllib.load(open(d+'/pyproject.toml','rb')); ex=list(t.get('project',{}).get('optional-dependencies',{})); gr=list(t.get('dependency-groups',{}))
        except Exception: pass
        for e in ex:
            if re.search(r'test|dev|crypto|async|all|full|socks|brotli|zstd|check',e): sh([*P,'-e',f'.[{e}]'],d,300)
        for g in gr:
            if re.search(r'test|dev',g): sh([*P,'--group',g],d,300)
        for f in ['requirements-dev.txt','dev-requirements.txt','test-requirements.txt','requirements_dev.txt','requirements/tests.txt','requirements/test.txt','requirements-test.txt','requirements/dev.txt','tests/requirements.txt']:
            if os.path.exists(f'{d}/{f}'): sh([*P,'-r',f],d,300)
        sh([*P,'pytest>=8.2,<9','pytest-timeout','coverage','pytest-asyncio','pytest-mock','trustme','hypothesis','httpx','pretend','freezegun','flaky','setuptools<81'],d,300); open(v+'/.ok','w').write('1')
    return py
def penv(d,**k):
    e=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONHASHSEED='0',PYTHONPATH=os.pathsep.join([HERE,*( [d+'/src'] if os.path.isdir(d+'/src') else []),*([d+'/lib'] if os.path.isdir(d+'/lib') else []),d]),FG_T=str(C['T'])); e.pop('PYTEST_CURRENT_TEST',None); e.pop('MPLBACKEND',None); e.update(k); return e
def modname(d,f):
    p=f[:-3].split('/'); i=len(p)-1
    while i>0 and os.path.exists(os.path.join(d,*p[:i],'__init__.py')): i-=1
    m=p[i:]; return '.'.join(m[:-1] if m[-1]=='__init__' else m)
def pytest(py,d,targets,env,t):
    x=os.path.abspath(f"{C['WORK']}/tmp/{threading.get_ident()}.xml"); os.makedirs(os.path.dirname(x),exist_ok=True)
    if os.path.exists(x): os.remove(x)
    rc,o=sh([py,'-m','pytest','-q','-o','cache_dir='+os.path.abspath(C['WORK']+'/tmp/cache'),'-p','no:randomly','-p','no:xdist','--timeout=60','-o','addopts=','-o','asyncio_default_fixture_loop_scope=function','--continue-on-collection-errors',f'--junitxml={x}',*targets],d,t,env)
    if not os.path.exists(x) or rc in(2,3,4) or 'INTERNALERROR' in o: return None,rc,o[-400:]      # an aborted run is never evidence
    r={}
    try:
        for c in ET.parse(x).iter('testcase'):
            k=(c.get('classname') or '')+'::'+(c.get('name') or ''); s='pass'
            for ch in c:
                if ch.tag in('failure','error'): s='fail'
                elif ch.tag=='skipped' and s!='fail': s='skip'
            r[k]=s if r.get(k,s)==s else 'fail'
    except Exception: return None,rc,o[-400:]
    return r,rc,o[-400:]
def targets_of(new,old,lines):
    """functions (present before and after) that contain changed lines, or that use a changed module/class-level name"""
    def funcs(s):
        out={}
        def go(n,q):
            for c in ast.iter_child_nodes(n):
                if isinstance(c,(ast.FunctionDef,ast.AsyncFunctionDef)): out['.'.join(q+[c.name])]=c; go(c,q+[c.name,'<locals>'])
                elif isinstance(c,ast.ClassDef): go(c,q+[c.name])
                else: go(c,q)
        go(ast.parse(s),[]); return out
    F,G=funcs(new),funcs(old); T=set(); cov=set()
    for q,n in F.items():
        r=set(range(n.lineno,n.end_lineno+1))
        if r&lines: T.add(q); cov|=r
    names=set()
    for n in ast.walk(ast.parse(new)):
        if isinstance(n,(ast.Assign,ast.AnnAssign)) and any(x in lines and x not in cov for x in range(n.lineno,n.end_lineno+1)):
            for t in (n.targets if isinstance(n,ast.Assign) else [n.target]):
                for z in ast.walk(t):
                    if isinstance(z,ast.Name): names.add(z.id)
    newf={q.split('.')[-1] for q in T if q not in G}
    for q,n in F.items():
        u={z.id for z in ast.walk(n) if isinstance(z,ast.Name)}|{z.attr for z in ast.walk(n) if isinstance(z,ast.Attribute)}
        if u&(names|newf): T.add(q)
    return {q for q in T if q in G},F
def instrument(s,quals,F):
    L=s.splitlines(True)
    for q in sorted(quals,key=lambda q:-F[q].lineno):
        n=F[q]; ind=' '*n.col_offset
        if L[n.lineno-1].lstrip().startswith(('def','async')): L.insert(n.lineno-1,f'{ind}@__import__("_fgrec").rec\n')
    return ''.join(L)
def put(d,files):
    for f,s in files.items():
        with open(f'{d}/{f}','w',encoding='utf8',newline='') as h: h.write(s)
def replay(py,d,items,env,wall=100,stall=6):
    """observations of the checked-out version on every input; hangs and hard crashes are recorded, not lost"""
    if not items: return []
    k=threading.get_ident(); a=os.path.abspath(f"{C['WORK']}/tmp/{k}.in"); b=os.path.abspath(f"{C['WORK']}/tmp/{k}.out"); os.makedirs(os.path.dirname(a),exist_ok=True)
    pickle.dump(items,open(a,'wb')); open(b,'w').close(); st=0; t0=time.time(); res=[None]*len(items); hard=collections.Counter()
    while st<len(items) and time.time()-t0<wall and sum(hard.values())<8:
        P=S.Popen([py,HERE+'/_fgobs.py','run',a,b,str(st)],cwd=d,env=env,stdout=S.DEVNULL,stderr=S.DEVNULL,stdin=S.DEVNULL,start_new_session=True); sz=-1; ts=time.time(); hang=False
        while P.poll() is None:
            time.sleep(.05); z=os.path.getsize(b)
            if z!=sz: sz=z; ts=time.time()
            if time.time()-ts>(stall if sz>0 else 30) or time.time()-t0>wall+30: hang=True; break
        if hang:
            try: os.killpg(P.pid,9)
            except Exception: pass
            P.wait()
        last=-1
        for l in open(b,errors='replace'):
            if l.startswith('S '): last=int(l[2:])
            else:
                try: i,o=json.loads(l); res[i]=o; last=max(last,i)
                except Exception: pass
        if last<0: break
        if res[last] is None: res[last]={'kind':'timeout' if hang else 'crash'}; hard[items[last][:2]]+=1
        st=last+1
    return res
# ---------- 4. the relapse oracle ----------
def bad(o): return o is None or o['kind']=='incomparable'
def sep(fx,vu,fx2=None,vu2=None):
    """coarsest observation level at which fixed and vulnerable differ; levels that vary between two runs of one version are ignored"""
    if bad(fx) or bad(vu) or (fx2 is not None and bad(fx2)) or (vu2 is not None and bad(vu2)): return None
    ok=lambda c: (fx2 is None or fx.get(c)==fx2.get(c)) and (vu2 is None or vu.get(c)==vu2.get(c))
    if not ok('kind'): return None
    for c in COMPS:
        if ok(c) and fx.get(c)!=vu.get(c): return c
    return None
DOS={'RecursionError','MemoryError','OverflowError'}
def polarity(fx,vu,c):
    """S: the vulnerable version hangs, crashes, accepts or touches something that the fixed version does not.
       V: output or error type changed. X: the fix made the function accept more (side effect, not protection). W: internal state only"""
    if vu['kind'] in('timeout','crash'): return 'S'
    if fx['kind'] in('timeout','crash'): return 'X'
    if set(vu.get('effects',[]))-set(fx.get('effects',[])): return 'S'
    if vu['kind']=='exc' and vu.get('type') in DOS and fx.get('type') not in DOS: return 'S'
    if vu['kind']=='ret' and fx['kind']=='exc': return 'X' if not fx.get('raised') else ('V' if vu.get('type')=='bool/False' else 'S')
    if vu['kind']=='exc' and fx['kind']=='ret': return 'X'
    if c=='state': return 'W'
    # a yes/no answer has no security direction (is_safe and is_suspicious mean opposite things); a value that became None is a refusal
    if c=='type' and vu['kind']==fx['kind']=='ret' and str(vu.get('type')).endswith('/True') and not str(vu.get('type')).startswith('bool') and str(fx.get('type')).startswith('NoneType'): return 'S'
    return 'V'
def at(o,c): return None if o is None else o.get(c)
def relapse(we,vu,c): return (not bad(we)) and at(we,c)==at(vu,c) and (c=='kind' or we['kind']==vu['kind'])
def greedy(M,cols,rows,rng):
    """smallest set of inputs that covers every weakening in cols"""
    left=set(cols); out=[]; rows=list(rows); rng.shuffle(rows)
    while left and rows:
        b=max(rows,key=lambda r:len(M[r]&left))
        if not M[b]&left: break
        out.append(b); left-=M[b]
    return out
def literals(texts):
    out=set()
    for t in texts:
        try: tr=ast.parse(t)
        except Exception: continue
        for n in ast.walk(tr):
            if isinstance(n,ast.BinOp) and all(isinstance(z,(ast.BinOp,ast.Constant,ast.operator)) for z in ast.walk(n)):
                try:
                    if len(ast.unparse(n))<40 and not any(isinstance(z,ast.Pow) and z for z in ast.walk(n)): v=eval(ast.unparse(n)); out.add(v) if type(v) is int else None
                except Exception: pass
            if isinstance(n,ast.Constant):
                v=n.value
                if isinstance(v,bytes): v=v.decode('latin1')
                if isinstance(v,str) and 0<len(v)<400 or type(v) is int and abs(v)<2**40: out.add(v)
    return out
def analyse(rec,log=print):
    t00=time.time(); p=rec['project']; d=os.path.abspath(f"{C['WORK']}/repos/{p}"); rng=random.Random(f"{C['SEED']}{rec['fix']}"); R={k:rec.get(k) for k in ('project','repo','cve','fix','date','lines','candidates')}
    R.update(status='?',seed=C['SEED'])
    tm=R.setdefault('stage_secs',{}); last=[t00]
    def tick(n): tm[n]=round(time.time()-last[0]); last[0]=time.time()
    def done(s,**k): R.update(status=s,secs=round(time.time()-t00),**k); git(d,'checkout','-qf',rec['head']); git(d,'clean','-fdq','-e','*.egg-info'); return R
    git(d,'reset','-q','--hard'); git(d,'clean','-fdq','-e','*.egg-info'); git(d,'checkout','-qf',rec['fix'])
    news={f:gshow(d,rec['fix'],f) for f in rec['src']}; olds={f:gshow(d,rec['parent'],f) for f in rec['src']}
    if not all(okparse(x or '(') for x in [*news.values(),*olds.values()]): return done('unparsable')
    news={f:s for f,s in news.items() if dump(s)!=dump(olds[f])}; olds={f:olds[f] for f in news}
    if not news: return done('no_semantic_change')
    full,W,blk=weakenings(olds,news,rng); R['n_weakenings']=len(W)
    py=venv(p,d); sh([py,'-m','pip','install','-q','--disable-pip-version-check','-e','.'],d,300)
    TG={}; INS={}
    for f in news:
        ops,_=blocks(olds[f],news[f]); ln={x for o in ops for x in range(o[3]+1,max(o[4],o[3]+1)+1)}
        q,F=targets_of(news[f],olds[f],ln); TG[f]=q; INS[f]=instrument(news[f],q,F)
    R['target_functions']=sum(map(len,TG.values()))
    if not R['target_functions']: return done('no_common_function')
    tdir=next(([x] for x in ['tests','test','testing','t'] if os.path.isdir(f'{d}/{x}')),[])
    rd=os.path.abspath(f"{C['WORK']}/rec/{p}_{rec['fix'][:10]}"); shutil.rmtree(rd,ignore_errors=True); os.makedirs(rd)
    t1=time.time(); b1,rc,o=pytest(py,d,tdir,penv(d),C['SUITE_T']); ts=time.time()-t1
    if not b1 or sum(v=='pass' for v in b1.values())<5: return done('test_suite_unusable',why=f'rc={rc} '+(o or '')[-160:])
    put(d,INS); b2,_,_=pytest(py,d,tdir,penv(d,FG_REC=rd),C['SUITE_T']+120)
    if os.environ.get('FG_SEEDTEST'): b3,_,o3=pytest(py,d,[os.environ['FG_SEEDTEST']],penv(d,FG_REC=rd),120); R['seed_test']=b3        # one test written from the advisory is recorded like the project tests
    put(d,news)
    
    if not b2 or len(b2)<.9*len(b1): return done('test_suite_unusable',why='instrumented run aborted, timed out or lost tests')
    stable={k for k,v in b1.items() if v=='pass' and (b2 or {}).get(k)=='pass'}; R.update(stable_tests=len(stable),failing_at_baseline=sum(v=='fail' for v in b1.values()),suite_secs=round(ts))
    ids=set()
    if os.path.exists(rd+'/tests.txt'): ids={l.rstrip('\n').split('\t')[2] for l in open(rd+'/tests.txt')}-{'?'}
    if os.environ.get('FG_SEEDTEST'): ids={i for i in ids if os.path.basename(os.environ['FG_SEEDTEST']) not in i}
    R['tests_reaching_fix']=len(ids)
    def gate(files,whole=False):
        put(d,files); tg=sorted(ids) if len(ids)<=400 else sorted({i.split('::')[0] for i in ids})
        r,_,_=pytest(py,d,tdir if whole else tg,penv(d),C['SUITE_T']+60) if (whole or tg) else ({},0,''); put(d,news)
        return r
    ref=gate({}) if ids else {}
    ref={k for k,v in (ref or {}).items() if v=='pass' and k in stable}; R['usable_reaching_tests']=len(ref)
    if ids and not ref: return done('test_suite_unusable',why='selected tests did not run cleanly')
    def caught(files):
        r=gate(files) if ref else {}
        R['_last']=[] if r is None else sorted(k for k in ref if r.get(k)!='pass')
        if r is None: return len(ref) or 1
        return sum(r.get(k)!='pass' for k in ref)
    tick('env+tests')
    # carve + mutate + tri-version replay
    ctests=[]; 
    for f in git(d,'diff','--name-only',rec['parent'],rec['fix'])[1].split('\n'):
        if f.endswith('.py') and istest(f):
            s=gshow(d,rec['fix'],f) or ''; s0=gshow(d,rec['parent'],f) or ''; ctests+=list(literals([s])-literals([s0]))
    chg=[]
    for f in news: chg+=list(literals([news[f]])^literals([olds[f]]))
    key=lambda v:(type(v).__name__,len(str(v)),str(v)); toks=list(dict.fromkeys(sorted(chg,key=key)+sorted(ctests,key=key)))[:300]; json.dump(toks,open(rd+'/tok.json','w'))
    nm=set()
    for f in news: nm|=set(re.findall(r'[A-Za-z_]\w+',news[f]))-set(re.findall(r'[A-Za-z_]\w+',olds[f]))
    env=penv(d,FG_NAMES=json.dumps(sorted(nm)[:400])); items=[]
    if os.path.exists(rd+'/args.pkl'):
        sh([py,HERE+'/_fgobs.py','gen',rd+'/args.pkl',rd+'/inputs.pkl',str(C['INPUTS']),rd+'/tok.json',str(C['SEED'])],d,240,env)
        if os.path.exists(rd+'/inputs.pkl'): items=pickle.load(open(rd+'/inputs.pkl','rb'))
    R['inputs']=len(items); R['carved']=sum(i[3]=='carved' for i in items)
    PC=collections.Counter()
    def tri(its):
        """two runs of the fixed and two of the vulnerable version; returns confirmed witnesses"""
        f1=replay(py,d,its,env); put(d,full['files']); v1=replay(py,d,its,env); put(d,news)
        cd=[i for i in range(len(its)) if sep(f1[i],v1[i])]
        if len(cd)>2*C['DMAX']:                               # keep a diverse sample
            g=collections.defaultdict(list); nw=[]
            for i in cd: c=sep(f1[i],v1[i]); g[(its[i][:2],c,str(at(v1[i],c))[:60],str(at(f1[i],c))[:60],its[i][3])].append(i)
            for v in g.values(): rng.shuffle(v)
            while len(nw)<2*C['DMAX'] and any(g.values()):
                for q in list(g):
                    if g[q] and len(nw)<2*C['DMAX']: nw.append(g[q].pop())
            cd=nw
        f2=replay(py,d,[its[i] for i in cd],env); put(d,full['files']); v2=replay(py,d,[its[i] for i in cd],env); put(d,news); out=[]
        for q,i in enumerate(cd):
            c=sep(f1[i],v1[i],f2[q],v2[q])
            if not c: continue
            z=polarity(f1[i],v1[i],c); PC[z]+=1
            if z in 'SV': out.append((its[i],f1[i],v1[i],c,z))
        return len(cd),out,f1
    nd,keep,f1=tri(items); R['raw_differences']=nd; R['comparable_inputs']=sum(not bad(x) for x in f1)
    if keep:                                                  # round 2: mutate the witnesses themselves
        pickle.dump([k[0] for k in keep],open(rd+'/w1.pkl','wb')); sh([py,HERE+'/_fgobs.py','gen',rd+'/args.pkl',rd+'/in2.pkl',str(C['INPUTS']//2),rd+'/tok.json',str(C['SEED']+1),rd+'/w1.pkl'],d,240,env)
        if os.path.exists(rd+'/in2.pkl'): _,k2,_=tri(pickle.load(open(rd+'/in2.pkl','rb'))); R['round2_witnesses']=len(k2); keep+=k2
    if len(keep)>C['DMAX']:
        keep.sort(key=lambda k:(k[4]!='S',k[0][3]!='carved')); car=keep[:0]; car=[k for k in keep if k[0][3]=='carved'][:C['DMAX']//3]; ci={id(k) for k in car}; rest=[k for k in keep if id(k) not in ci]; s1=[k for k in rest if k[4]=='S']; v1=[k for k in rest if k[4]!='S']; rng.shuffle(s1); rng.shuffle(v1); rest=s1[:C['DMAX']//2]+v1+s1[C['DMAX']//2:]; keep=car+rest[:C['DMAX']-len(car)]
    tick('witness search'); R['witnesses']=len(keep); R['witness_levels']=dict(collections.Counter(k[3] for k in keep)); R['witness_classes']=dict(collections.Counter(k[4] for k in keep)); R['all_confirmed_differences']=dict(PC)
    R['fix_has_security_witness']=any(k[4]=='S' for k in keep)
    nf=caught(full['files']); R['full_removal_failing_tests']=nf; R['full_removal_caught']=nf>0; R['full_removal_failing']=R.get('_last',[])[:60]
    ks=[k[0] for k in keep]; M=[set() for _ in keep]; out=[]
    def try_(w,idx):
        put(d,w['files']); o=replay(py,d,ks,dict(env,FG_MAXTO='8'),60); put(d,news)
        hit=[j for j in range(len(ks)) if relapse(o[j],keep[j][2],keep[j][3])]
        if hit:
            put(d,w['files']); o2=replay(py,d,[ks[j] for j in hit],dict(env,FG_MAXTO='8'),60); put(d,news); hit=[j for q,j in enumerate(hit) if relapse(o2[q],keep[j][2],keep[j][3])]
        for j in hit: M[j].add(idx)
        w['S']=sum(keep[j][4]=='S' for j in hit); return len(hit)
    if keep:
        for i,w in enumerate(W): w['hits']=try_(w,i)
        rl={i for i,w in enumerate(W) if w['hits']}
        nb=[b for b in blk if b[2] not in rl][:6]              # second-order cuts: only among blocks that are harmless alone
        for x,y in list(itertools.combinations(nb,2))[:8]:
            if x[0]==y[0]:
                _,build=blocks(olds[x[0]],news[x[0]]); ch={x[0]:build({x[1],y[1]})}
            else: ch={**W[x[2]]['files'],**W[y[2]]['files']}
            if all(okparse(s) for s in ch.values()): 
                w=dict(kind='block pair',desc=W[x[2]]['desc']+' & '+W[y[2]]['desc'],files=ch); W.append(w); w['hits']=try_(w,len(W)-1)
        for i,w in enumerate(W):
            if not w.get('hits'): n=caught(w['files']) if w['kind']!='block pair' else None; out.append(dict(kind=w['kind'],desc=w['desc'],relapse_inputs=0,relapse=False,failing_tests=n,caught=None if n is None else n>0)); continue
            n=caught(w['files']); nm_=R.get('_last',[])[:60]; q=dict(failing=nm_,kind=w['kind'],desc=w['desc'],relapse_inputs=w['hits'],security_inputs=w['S'],relapse=True,failing_tests=n,caught=n>0)
            if not n and ts<240:                                # silent claims are re-checked with the complete suite
                r=gate(w['files'],True); n2=sum((r or {}).get(k)!='pass' for k in stable) if r is not None else 1; q.update(full_suite_failing=n2,caught=n2>0)
            if q['relapse'] and not q['caught']:
                j=min((j for j in range(len(ks)) if i in M[j]),key=lambda j:(keep[j][4]!='S',COMPS.index(keep[j][3]),len(ks[j][2]))); q['example']=dict(polarity=keep[j][4],function='.'.join(ks[j][:2]),level=keep[j][3],fixed=str(at(keep[j][1],keep[j][3]))[:160],vulnerable=str(at(keep[j][2],keep[j][3]))[:160],origin=ks[j][3],args=_show(py,d,env,ks[j]))
            out.append(q)
    R['weakenings']=out
    rel=[i for i,w in enumerate(out) if w['relapse']]; R['relapse_weakenings']=len(rel); R['caught_weakenings']=sum(out[i]['caught'] for i in rel)
    R['FPC']=R['caught_weakenings']/len(rel) if rel else None
    rs=[i for i in rel if out[i]['security_inputs']]; R['relapse_security']=len(rs); R['caught_security']=sum(out[i]['caught'] for i in rs); R['FPC_security']=R['caught_security']/len(rs) if rs else None
    try:
        cj=rd+'/cov.json'; cf=rd+'/.coverage'; put(d,news); tg=sorted(ids) if len(ids)<=400 else sorted({i.split('::')[0] for i in ids}); e_=penv(d,COVERAGE_FILE=cf)
        sh([py,'-m','coverage','run','--include='+','.join('*/'+x for x in news),'-m','pytest','-q','-o','addopts=','-p','no:randomly','--timeout=60',*tg],d,C['SUITE_T']+60,e_); sh([py,'-m','coverage','json','-o',cj],d,60,e_)
        cv=json.load(open(cj))['files']; pc={}
        for f_ in news:
            k=next((k for k in cv if k.endswith(f_)),None); ops,_=blocks(olds[f_],news[f_]); L_={x for o in ops for x in range(o[3]+1,o[4]+1)}
            if k: ex,ms=set(cv[k]['executed_lines']),set(cv[k]['missing_lines']); pc[f_]=dict(executed=sorted(L_&ex),missing=sorted(L_&ms))
        R['patch_coverage']=pc
    except Exception as e: R['patch_coverage_error']=repr(e)[:200]
    R['test_files_in_fix']=[x for x in git(d,'diff','--name-only',rec['parent'],rec['fix'])[1].split('\n') if istest(x)]
    R['added_tests']=re.findall(r'^\+\s*(?:async )?def (test\w*)',git(d,'diff',rec['parent'],rec['fix'],'--',*R['test_files_in_fix'])[1],re.M) if R['test_files_in_fix'] else []
    if not keep: return done('no_witness')
    pickle.dump(dict(rec=rec,news=news,olds=olds,W=[dict(w,rel=(i in {j for m in M for j in m})) for i,w in enumerate(W)],keep=keep,M=M,names=sorted(nm)[:400],full=full['files']),open(rd+'/state.pkl','wb'))
    tick('weakenings+tests')
    # 5. contracts
    sec=[j for j in range(len(ks)) if keep[j][4]=='S'] or list(range(len(ks)))    # contracts use security witnesses whenever there are any
    cols=set(rel); con=greedy(M,cols,sec,rng) or [min(sec,key=lambda j:(COMPS.index(keep[j][3]),len(ks[j][2])))]
    R['contract_size']=len(con); R['contract_class']=keep[con[0]][4]; R['contract']=[dict(function='.'.join(ks[j][:2]),level=keep[j][3],forbidden=str(at(keep[j][2],keep[j][3]))[:160],fixed=str(at(keep[j][1],keep[j][3]))[:160]) for j in con]
    # built from block removals only, judged on operator weakenings it has never seen; compared with equally many random before/after witnesses
    tr={i for i in rel if W[i]['kind'].startswith('block')}; te=[i for i in rel if i not in tr]; held=None
    if len(tr)>1 and te:
        g=greedy(M,tr,sec,rng); rv=[sum(any(i in M[j] for j in rng.sample(sec,min(len(g),len(sec)))) for i in te) for _ in range(20)]
        held=dict(contract_inputs=len(g),unseen_weakenings=len(te),relapse_guided=sum(any(i in M[j] for j in g) for i in te),random_same_size_of_20_draws=rv)
    R['heldout']=held
    # 6. later history: does the contract stay quiet while the code is legitimately rewritten?
    lg=[x for x in git(d,'log','--ancestry-path','--format=%H',f"{rec['fix']}..{rec['head']}",'--',*news)[1].split() if len(x)==40]
    pts=[lg[int(i*(len(lg)-1)/max(1,C['LATER']-1))] for i in range(C['LATER'])] if len(lg)>1 else lg; pts=list(dict.fromkeys(pts))
    pick_=con+[j for j in rng.sample(sec,min(10,len(sec))) if j not in con]; L=[]
    for h in pts:
        git(d,'checkout','-qf',h); o=replay(py,d,[ks[j] for j in pick_],penv(d),90)
        same=sum((gshow(d,h,f) or '')==news[f] for f in news); row=dict(commit=h[:10],date=git(d,'show','-s','--format=%cs',h)[1].strip()[-10:],live=0,stale=0,forbid_alarm=0,snapshot_alarm=0,patched_files_unchanged=same,files=len(news))
        for j,x in zip(pick_,o):
            _,f_,v_,c,_z=keep[j]
            if bad(x) or (x['kind']=='exc' and x.get('type') in('AttributeError','TypeError') and f_.get('type')!=x.get('type')): row['stale']+=1; continue
            row['live']+=1; row['forbid_alarm']+=relapse(x,v_,c); row['snapshot_alarm']+=any(x.get(z)!=f_.get(z) for z in ('kind','type','value','state'))
        L.append(row)
    R['later']=L; git(d,'checkout','-qf',rec['fix'])
    return done('ok')
def _show(py,d,env,it):
    code="import sys,pickle;a,k=pickle.load(open(sys.argv[1],'rb'));print((repr(a)+' '+repr(k))[:300])"
    f=os.path.abspath(f"{C['WORK']}/tmp/{threading.get_ident()}.arg"); open(f,'wb').write(it[2]); return sh([py,'-W','ignore','-c',code,f],d,20,env)[1].strip()[-320:]

def toy():
    """a small project whose answer is known: the fix has three checks, the tests exercise only one of them"""
    d=os.path.abspath(f"{C['WORK']}/repos/_toy"); shutil.rmtree(d,ignore_errors=True); shutil.rmtree(os.path.abspath(f"{C['WORK']}/env/_toy"),ignore_errors=True); os.makedirs(d+'/tests')
    old='def open_name(name):\n    if not isinstance(name, str):\n        raise TypeError("name")\n    return "opened " + name\n'
    new='def open_name(name):\n    if not isinstance(name, str):\n        raise TypeError("name")\n    if ".." in name or name.startswith("/"):\n        raise ValueError("unsafe path")\n    clean = name\n    if "\\x00" in clean:\n        raise ValueError("null byte")\n    return "opened " + clean\n'
    w=lambda p,s: open(f'{d}/{p}','w').write(s)
    w('toyproj.py',old); w('pyproject.toml','[project]\nname="toyproj"\nversion="1"\n[tool.setuptools]\npy-modules=["toyproj"]\n[build-system]\nrequires=["setuptools"]\nbuild-backend="setuptools.build_meta"\n')
    w('tests/test_toy.py','import pytest\nfrom toyproj import open_name\n@pytest.mark.parametrize("n",["a","b.txt","c/d","e f","long/name.txt","x"])\ndef test_ok(n): assert open_name(n)=="opened "+n\ndef test_type():\n    with pytest.raises(TypeError): open_name(1)\n')
    git(d,'init','-q'); git(d,'config','user.email','a@b'); git(d,'config','user.name','t'); git(d,'add','-A'); git(d,'commit','-qm','old'); a=git(d,'rev-parse','HEAD')[1].strip()
    w('toyproj.py',new); open(d+'/tests/test_toy.py','a').write('def test_fix():\n    with pytest.raises(ValueError): open_name("../etc")\n'); git(d,'add','-A'); git(d,'commit','-qm','fix'); b=git(d,'rev-parse','HEAD')[1].strip()
    return analyse(dict(project='_toy',repo='toy',cve='TOY',fix=b,parent=a,src=['toyproj.py'],lines=6,date='2026-01-01',head=b))
