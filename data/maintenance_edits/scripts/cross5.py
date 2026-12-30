"""RCS on whole tests: the pool holds the shipped security tests, variants of them and tests written from the advisory (tests_llm/<name>.py). usage: rcst.py OUT a/n [names]"""
import sys; sys.path[:0]=['/home/claude/p5/fg2','/home/claude/p4','/home/claude/p5']; import fixguard; import glob,json,os,pickle,random,itertools,collections,time,types,ast,re,shutil,subprocess as SP,traceback,statistics as st
import tv3, fixguard as G, atoms as T, rec3
from core import undefined
MODELS=[('closed','/home/claude/p8/answers')]+[(m,f'/home/claude/p10/tst/{m}_0/answers') for m in('gptoss-120b','qwen38-27b','dsv4-flash','glm53-flash')]
def analyse(r,W,py,out):
    t0=time.time(); p=r['project']; d=f'{W}/repos/{p}'; G.C['WORK']=W; res=dict(project=p,cve=r['cve'],fix=r['fix'],mode='whole tests')
    def done(s): res.update(status=s,secs=round(time.time()-t0)); G.git(d,'reset','-q','--hard'); json.dump(res,open(out,'w')); return res
    G.git(d,'reset','-q','--hard'); G.git(d,'clean','-fdq','-e','*.egg-info'); G.git(d,'checkout','-qf',r['fix'])
    news={f:G.gshow(d,r['fix'],f) for f in r['src']}; olds={f:G.gshow(d,r['parent'],f) for f in r['src']}; news={f:s for f,s in news.items() if s and olds[f] and G.okparse(s) and G.okparse(olds[f]) and G.dump(s)!=G.dump(olds[f])}; olds={f:olds[f] for f in news}
    A=T.atoms(olds,news); k=len(A); res['k']=k
    if not 2<=k<=40: return done('parts_out_of_range')
    env=G.penv(d,PYTHONPYCACHEPREFIX=f'/tmp/none{os.getpid()}'); sel={}
    for f in G.git(d,'diff','--name-only','--diff-filter=AM',r['parent'],r['fix'])[1].split('\n'):
        if not(f.endswith('.py') and G.istest(f)) or os.path.basename(f)=='conftest.py': continue
        try: a=tv3.tests_of(ast.parse(G.gshow(d,r['fix'],f))); b=tv3.tests_of(ast.parse(G.gshow(d,r['parent'],f) or ''))
        except SyntaxError: continue
        c={q for q,x in a.items() if q not in b or ast.dump(b[q])!=ast.dump(x)}
        if c: sel[f]=c
    rec=r; rng=random.Random(r['fix']); G.put(d,news); W1,VF,META=tv3.assertion_judge(r,d,py,env,news,olds,sel,res,rng,150)
    ext=f"/home/claude/p5/tests_llm/{p}_{r['fix'][:10]}.py"; res['advisory_tests']=0
    if os.path.exists(ext):
        q=re.match(r'# needs: (.*)',open(ext).read())
        if q: SP.run(['uv','pip','install','-q','-p',py,*q[1].split()],capture_output=True)
        g='test_fgvar_adv.py'; g=os.path.join(os.path.dirname(sorted(sel)[0]) if sel else next((x for x in('tests','test') if os.path.isdir(f'{d}/{x}')),'.'),g); X={g:open(ext).read()}; rv=lambda:tv3.run_variants(py,d,env,X); a1=rv(); a2=rv(); G.put(d,olds); b1=rv(); b2=rv(); G.put(d,news)
        ok={i:b1[i][1] for i in (b1 or {}) if (a1 or {}).get(i,('',))[0]=='pass'==(a2 or {}).get(i,('',))[0] and b1[i][0]=='fail'==(b2 or {}).get(i,('',))[0]}; res['advisory_tests']=len(ok); res['advisory_not_f2p']=[(i.split('::')[-1],(a1 or {}).get(i),(b1 or {}).get(i)) for i in {**(a1 or {}),**(b1 or {})} if i not in ok][:6]
        if ok: VF={**VF,**X}; W1={**W1,**ok}
    res['old_pool']=len(W1)
    if len(W1)<2: return done('judge_pool_too_small')
    # selection pools: the tests of each model; judge: only the older pool. all pools are run together, the states are shared
    W0=dict(W1); VF0=dict(VF); NM={}; FM={}; IM={}; g3=lambda q,i:q.get(i,('',''))[0]
    first=next(iter(sorted(sel)),None); base=os.path.dirname(first) if first else next((x for x in('tests','test') if os.path.isdir(f'{d}/{x}')),'.')
    for mi,(M,AD) in enumerate(MODELS):
        q=res.setdefault('models',{}).setdefault(M,{}); nf=f"{AD}/{p}_{r['fix'][:10]}.py"
        if not os.path.exists(nf): q['status']='no_answer'; continue
        src=open(nf).read(); src=re.sub(r'^```\w*\n|\n```\s*$','',src.strip())+'\n'
        try: ast.parse(src)
        except SyntaxError: q['status']='answer_is_not_python'; continue
        src=re.sub(r'(def )test_?(?=\w*\()',rf'\1test_fgnew{mi}_',src); g2=os.path.join(base,f'test_fgvar_new{mi}.py'); X={g2:src}
        rv=lambda:tv3.run_variants(py,d,env,X); G.put(d,news); a1=rv() or {}; a2=rv() or {}; G.put(d,olds); b1=rv() or {}; b2=rv() or {}; G.put(d,news); A0=set(a1)|set(b1)
        N1={i:b1[i][1] for i in b1 if g3(a1,i)==g3(a2,i)=='pass' and g3(b1,i)==g3(b2,i)=='fail'}
        q.update(new_tests=len(A0),new_pass_fixed=sum(g3(a1,i)==g3(a2,i)=='pass' for i in A0),new_f2p=len(N1),new_f2p_interface=sum(v=='INTERFACE' for v in N1.values()),new_not_f2p=[(i.split('::')[-1],a1.get(i),b1.get(i)) for i in sorted(A0) if i not in N1])
        if not N1: q['status']='no_new_f2p_test'; continue
        NM[M]=N1; FM[M]=X
    if not NM: return done('no_new_f2p_test')
    for M in NM: VF={**VF,**FM[M]}; W1={**W1,**NM[M]}
    O2=sorted(W0); NEW=[i for M in NM for i in sorted(NM[M])]; ids=NEW+O2; h=len(NEW); ks=ids; a=h; res.update(inputs=h,held_inputs=len(O2)); pos={x:j for j,x in enumerate(ids)}; IM={M:frozenset(pos[i] for i in NM[M]) for M in NM}; SEP=[False]
    def RUN():
        x=tv3.run_variants(py,d,env,VF) if not SEP[0] else (lambda L:None if any(y is None for y in L) else {k_:v for y in L for k_,v in y.items()})([tv3.run_variants(py,d,env,V) for V in [VF0]+[FM[M] for M in NM]])
        return None if not x else [pos[i] for i in ids if x.get(i,('',''))[0]=='fail' and x[i][1]==W1[i]]
    b0=undefined(news) or set(); rr={i for i,x in enumerate(A) if x['kind']=='Return'}; ALL=frozenset(range(k)); F0=lambda s:olds if s==ALL else T.build(news,[A[i] for i in sorted(s)]); mods=[G.modname(d,f) for f in news]; work={}; H={}; runs=[0]; tm=[time.time()]; budget=lambda: time.time()-tm[0]>900
    def works(s):
        if s not in work:
            u=None if (s&rr and s!=ALL) else undefined(F0(s)); work[s]=not(u is None or u-b0)
        return work[s] or s==ALL
    def hit(s):
        if s not in H:
            G.put(d,F0(s)); ok=G.sh([py,'-c','import '+','.join(mods)],d,60,env)[0]==0; o=RUN() if ok else None; G.put(d,news); runs[0]+=1
            if o is None: work[s]=False; H[s]=None
            else: H[s]=frozenset(o)
        return H[s]
    if hit(ALL) is None or len(hit(ALL)&frozenset(range(a)))<a: SEP[0]=True; H.clear(); work.pop(ALL,None)
    res['separate_runs']=SEP[0]
    if hit(ALL) is None: G.put(d,olds); res['why']=[G.sh([py,'-c','import '+','.join(mods)],d,60,env)[1][-300:],str(tv3.run_variants(py,d,env,VF))[:200]]; return done('vulnerable_version_not_runnable')
    fh=hit(ALL); FA=sorted(j for j in fh if j<a); FB=sorted(j for j in fh if j>=a); res.update(f2p=len(FA),f2p_held=len(FB))
    if len(FA)<1 or len(FB)<2: return done('inputs_not_stable')
    RALL,RB=frozenset(FA),frozenset(FB)
    def sigma(s,R):
        if s in H and H[s] is not None: return bool(H[s]&R)
        for u,h in H.items():
            if h is None: continue
            if h&R and u<=s: return True
            if not h&R and s<=u: return False
        h=hit(s); return None if h is None else bool(h&R)
    def entry(o,R):
        q=set(); ch=[]
        for i in o:
            q.add(i); s=frozenset(q)
            if works(s): ch.append(s)
        lo,hi=-1,len(ch)-1
        while hi-lo>1:
            m=(lo+hi)//2; v=sigma(ch[m],R)
            if v is None: ch.pop(m); hi-=1
            elif v: hi=m
            else: lo=m
        while hit(ch[hi]) is None or not H[ch[hi]]&R: hi+=1            # the entry itself is always executed
        return ch[hi]
    ex=set()
    for f in news:
        def walk(c,inside=False):
            if inside: ex.update((f,l) for _,_,l in c.co_lines() if l and l!=c.co_firstlineno)
            for x in c.co_consts:
                if isinstance(x,types.CodeType): walk(x,x.co_flags&2!=0 or inside)
        walk(compile(news[f],f,'exec'))
    chg={(f,l) for f in news for o in G.blocks(olds[f],news[f])[0] for l in range(o[3]+1,o[4]+1)}&ex; cov={}; reach=set()
    try:
        rc=f'{d}/.fgcov'; cj=f'{d}/.fgcov.json'; open(rc,'w').write('[run]\ndynamic_context = test_function\ndata_file = '+d+'/.fgdata\n[json]\nshow_contexts = True\n'); G.put(d,news)
        by=collections.defaultdict(set)
        for VC in ([VF] if not SEP[0] else [FM[M] for M in NM]):
            for g,s in VC.items(): open(f'{d}/{g}','w').write(s)
            G.sh([py,'-m','coverage','run','--rcfile',rc,'--include='+','.join('*/'+x for x in news),'-m','pytest','-q','-o','addopts=','--timeout=20',*VC],d,300,env); G.sh([py,'-m','coverage','json','--rcfile',rc,'-o',cj],d,60,env)
            for g in VC: os.remove(f'{d}/{g}')
            J=json.load(open(cj))['files']
            for f in news:
                q=next((x for x in J if x.endswith(f)),None)
                for l,c in (J[q].get('contexts',{}) if q else {}).items():
                    for x in c: by[x.split('.')[-1].split('|')[0]].add((f,int(l)))
        cov={j:by.get(ids[j].split('::')[-1].split('[')[0],set())&chg for j in RALL}; reach=set().union(*cov.values()) if cov else set()
    except Exception as e: res['coverage_error']=repr(e)[:150]
    res.update(changed_lines=len(chg),coverable=len(reach))
    if not reach: cov={}
    covA=cov; res0=res; tj=time.time()
    r2=random.Random(rec['fix']+'judge'); O=list(itertools.permutations(range(k))) if k<=4 else [r2.sample(range(k),k) for _ in range(40)]; EB=[]
    for o in O:
        if time.time()-tj>1300: res['truncated']=True; break
        EB.append(entry(o,RB))
    for M in NM:
        RA=IM[M]&RALL; res=res0['models'][M]
        if not RA: res['status']='inputs_not_stable'; continue
        FA=sorted(RA); cov={j:covA[j] for j in FA if j in covA}; tm[0]=time.time(); res['f2p']=len(FA)
        if not (set().union(*cov.values()) if cov else set()): cov={}
        # ---- RCS: uses the first pool only ----
        r1=random.Random(rec['fix']+'rcs'); Tset=set(); Min=[]; known=set()
        def shrink(s):
            s=frozenset(s); ch=True
            while ch:
                ch=False
                for i in sorted(s):
                    u=s-{i}
                    if u and works(u) and sigma(u,RA) and hit(u) and H[u]&RA: s=u; ch=True; break
            return s
        def learn(e):
            m=shrink(e)
            if m not in known: known.add(m); Min.append(m)
            return m
        def choose():
            left=set(known); t=set()
            while left:
                b=max(sorted(RA),key=lambda j:sum(j in H[m] for m in left)); g={m for m in left if b in H[m]}
                if not g: break
                t.add(b); left-=g
            return t
        for i in range(k):
            s=frozenset([i])
            if not budget() and works(s) and sigma(s,RA) and hit(s) and H[s]&RA and not H[s]&Tset: learn(s); Tset=choose()
        clean=tot=0
        while clean<20 and tot<200 and not budget():
            e=entry(r1.sample(range(k),k),RA); tot+=1
            if H[e]&Tset: clean+=1
            else: learn(e); Tset=choose(); clean=0
        res.update(rcs_size=len(Tset),minimal=[sorted(i+1 for i in m) for m in Min],rcs_orders=tot,rcs_clean=clean,rcs_runs=runs[0])
        def covset(r):
            t={r.choice(sorted(cov))}; got=set(cov[next(iter(t))])
            while True:
                q=sorted(cov); r.shuffle(q); b=max(q,key=lambda j:len(cov[j]-got))
                if not cov[b]-got: return frozenset(t)
                t.add(b); got|=cov[b]
        f=lambda t:sum(bool(H[e]&t) for e in EB)/len(EB); r3=random.Random(7); cs=[covset(r3) for _ in range(100)] if cov else []
        one=[f({j}) for j in FA]; res.update(orders=len(EB),held_minimal=len({e for e in EB if not any(x<e for x in EB)}),one_mean=st.mean(one),one_min=min(one),one_below=sum(x<1 for x in one),cov_mean=st.mean(map(f,cs)) if cs else None,cov_min=min(map(f,cs)) if cs else None,cov_size=st.mean(map(len,cs)) if cs else None,cov_below=sum(f(t)<1 for t in cs),rcs=f(Tset),rnd_same=st.mean(f(set(r3.sample(FA,min(len(Tset),len(FA))))) for _ in range(200)),pool=f(RA),states_run=runs[0])
        res['tests']=[ids[j] for j in sorted(Tset)]
        res['status']='ok'
        pickle.dump(dict(k=k,H={s:h for s,h in H.items() if h is not None},RA=RA,RB=RB,EB=EB,cov=cov,T=Tset,Min=Min,res=res),open(out.replace('.json','.'+M+'.pkl'),'wb'))
    res=res0
    return done('ok')
if __name__=='__main__':
    O=sys.argv[1]; a,n=map(int,sys.argv[2].split('/')); os.makedirs(O,exist_ok=True); only=sys.argv[3].split(',') if len(sys.argv)>3 else None; vv=G.venv
    for r in json.load(open(os.environ.get('PLAN','plan.json'))):
        nm=f"{r['project']}_{r['fix'][:10]}"; f=f'{O}/{nm}.json'; prev=[json.load(open(q)) for q in(f'rcs_r2/{nm}.json',f'rcs_r3/{nm}.json') if os.path.exists(q) and os.path.getsize(q)]
        if only and nm not in only: continue
        if not only and (sum(map(ord,r['project']))%n!=a or os.path.exists(f) or not prev or any(x['status']=='ok' for x in prev)): continue
        w=f'/home/claude/p10/tw/{nm}'; shutil.rmtree(w,ignore_errors=True)
        for z in('repos','env','rec','tmp'): os.makedirs(f'{w}/{z}')
        SP.run(['git','-c','advice.detachedHead=false','clone','-q','--shared',f"{r['W']}/repos/{r['project']}",f"{w}/repos/{r['project']}"],capture_output=True); t0=time.time()
        try: py=rec3.env(dict(r,W=w),w); G.venv=lambda p,d:py; x=analyse(r,w,py,f)
        except Exception as e: x=dict(project=r['project'],cve=r['cve'],fix=r['fix'],status='error '+repr(e)[:150],trace=traceback.format_exc()[-700:])
        x['total_secs']=round(time.time()-t0); json.dump(x,open(f,'w')); shutil.rmtree(w,ignore_errors=True); g=lambda k:None if x.get(k) is None else round(x[k],2)
        print(nm,x['status'],x['total_secs'],{M:(v.get('status'),v.get('new_f2p'),round(v.get('one_mean',0),3),v.get('cov_mean') and round(v['cov_mean'],3),round(v.get('rcs',0),3),v.get('rcs_size')) for M,v in x.get('models',{}).items()},x.get('trace','')[-400:],flush=True)
