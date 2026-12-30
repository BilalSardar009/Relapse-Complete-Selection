"""Relapse-Complete Synthesis (RCS) against fail-to-pass (F2P) tests, F2P with full patch coverage, and random sets of the same size.
usage: rcs.py WORK OUT [filter]"""
import sys; sys.path[:0]=['/home/claude/p5/fg2','/home/claude/p4']; import glob,json,os,pickle,random,itertools,collections,time,types,statistics as st
import fixguard as G, atoms as T
from core import undefined
CAP=150
def blob(x): return x[0][2]
def analyse(sf,WORK,out):
    G.C['WORK']=WORK; S0=pickle.load(open(sf,'rb')); rec=S0['rec']; p=rec['project']; d=os.path.abspath(f'{WORK}/repos/{p}'); rd=os.path.dirname(sf); t0=time.time(); news,olds=S0['news'],S0['olds']; py=f'{WORK}/env/{p}/bin/python'; py=py if os.path.exists(py) else G.venv(p,d)
    res=dict(project=p,cve=rec['cve'],fix=rec['fix']); 
    def done(s): res.update(status=s,secs=round(time.time()-t0)); G.git(d,'reset','-q','--hard'); G.git(d,'checkout','-qf',rec['head']); json.dump(res,open(out,'w')); return res
    A=T.atoms(olds,news); k=len(A); res['k']=k
    if k>40: return done('more_than_40_parts')
    env=G.penv(d,FG_NAMES=json.dumps(S0['names']),FG_MAXTO='8'); G.git(d,'reset','-q','--hard'); G.git(d,'clean','-fdq','-e','*.egg-info'); G.git(d,'checkout','-qf',rec['fix']); G.put(d,news)
    cls='S' if any(x[4]=='S' for x in S0['keep']) else 'V'; res['direction']='refusal' if cls=='S' else 'changed result'
    rng=random.Random(rec['fix']); PA=[x for x in S0['keep'] if x[4]==cls]; rng.shuffle(PA)
    # held-out inputs: another seed, no input shared with the first pool
    gen=f'{rd}/held.pkl'; G.sh([py,G.HERE+'/_fgobs.py','gen',rd+'/args.pkl',gen,'1500',rd+'/tok.json','4711'],d,240,env); its=pickle.load(open(gen,'rb')) if os.path.exists(gen) else []; seen={blob(x) for x in PA}; its=[i for i in its if i[2] not in seen]
    # half of the recorded inputs are also given to the held-out pool, so that both pools have real inputs
    f1=G.replay(py,d,its,env); G.put(d,olds); v1=G.replay(py,d,its,env); cd=[i for i in range(len(its)) if G.sep(f1[i],v1[i])]; rng.shuffle(cd); cd=cd[:500]; v2=G.replay(py,d,[its[i] for i in cd],env); G.put(d,news); f2=G.replay(py,d,[its[i] for i in cd],env); PB=[]
    for q,i in enumerate(cd):
        c=G.sep(f1[i],v1[i],f2[q],v2[q])
        if c and G.polarity(f1[i],v1[i],c)==cls: PB.append((its[i],f1[i],v1[i],c,cls))
    if len(PB)<5:                                       # too few new inputs: split the first pool
        h=len(PA)//2; PB+=PA[h:]; PA=PA[:h]; res['split_pool']=True
    PA=PA[:CAP]; PB=PB[:CAP]; a=len(PA); P=PA+PB; ks=[x[0] for x in P]; res.update(inputs=a,held_inputs=len(PB))
    if a<2 or len(PB)<2: return done('too_few_inputs')
    b0=undefined(news) or set(); rr={i for i,x in enumerate(A) if x['kind']=='Return'}; ALL=frozenset(range(k)); F0=lambda s:T.build(news,[A[i] for i in sorted(s)]); mods=[G.modname(d,f) for f in news]; work={}; H={}; runs=[0]; budget=lambda: time.time()-t0>700
    def works(s):
        if s not in work:
            u=None if (s&rr and s!=ALL) else undefined(F0(s)); work[s]=not(u is None or u-b0)
        return work[s] or s==ALL
    def hit(s):
        if s not in H:
            G.put(d,F0(s)); ok=G.sh([py,'-c','import '+','.join(mods)],d,60,env)[0]==0; o=G.replay(py,d,ks,env,90) if ok else None; G.put(d,news); runs[0]+=1
            if o is None: work[s]=False; H[s]=None
            else: H[s]=frozenset(j for j in range(len(ks)) if G.relapse(o[j],P[j][2],P[j][3]))
        return H[s]
    fh=hit(ALL); FA=sorted(j for j in fh if j<a); FB=sorted(j for j in fh if j>=a); res.update(f2p=len(FA),f2p_held=len(FB))
    if len(FA)<2 or len(FB)<2: return done('inputs_not_stable')
    RA,RB=frozenset(FA),frozenset(FB)
    q=json.load(open('/home/claude/p5/ctl/todo.json'))[f"{p}_{rec['fix'][:10]}"]; E={}
    for iid,m in q.items():
        m=frozenset(m); G.put(d,F0(m)); im=G.sh([py,'-c','import '+','.join(mods)],d,60,env); rr1=random.Random(iid); js=rr1.sample(FA,min(2,len(FA)))+rr1.sample(FB,min(2,len(FB)))
        if im[0]: E[iid]=dict(imports=False,error=str(im[1])[-400:]); G.put(d,news); continue
        o=G.replay(py,d,ks,env,90); H1=[j for j in FA+FB if G.relapse(o[j],P[j][2],P[j][3])]; js=(H1[:3] or js); G.put(d,news)
        E[iid]=dict(imports=True,relapse=[sum(j<a for j in H1),sum(j>=a for j in H1)],of=[len(FA),len(FB)],same_as_fix=sum((o[j] or {}).get(P[j][3])==P[j][1].get(P[j][3]) for j in FA+FB),ev=[dict(call='.'.join(ks[j][:2]),arguments=str(G._show(py,d,env,ks[j])),observed=str(P[j][3]),with_fix=str(P[j][1].get(P[j][3])),without_fix=str(P[j][2].get(P[j][3])),in_this_version=str((o[j] or {}).get(P[j][3]))) for j in js])
    json.dump(E,open(f"/home/claude/p5/ctl/{p}_{rec['fix'][:10]}.ev.json",'w')); return done('ctl')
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
    # ---- patch coverage of the first pool ----
    ex=set()
    for f in news:
        def walk(c,inside=False):
            if inside: ex.update((f,l) for _,_,l in c.co_lines() if l and l!=c.co_firstlineno)
            for x in c.co_consts:
                if isinstance(x,types.CodeType): walk(x,x.co_flags&2!=0 or inside)
        walk(compile(news[f],f,'exec'))
    chg={(f,l) for f in news for o in G.blocks(olds[f],news[f])[0] for l in range(o[3]+1,o[4]+1)}&ex; w=f'{rd}/cv.in'; pickle.dump([ks[j] for j in FA],open(w,'wb')); w2=f'{rd}/cv.out'; 
    if os.path.exists(w2): os.remove(w2)
    G.put(d,news); G.sh([py,G.HERE+'/_fgcov.py',w,w2,json.dumps(list(news))],d,300,env); C=[{tuple(z) for z in x}&chg for x in json.load(open(w2))] if os.path.exists(w2) else []
    cov={j:C[i] for i,j in enumerate(FA) if i<len(C)}; reach=set().union(*cov.values()) if cov else set(); res.update(changed_lines=len(chg),coverable=len(reach))
    def covset(r):
        t={r.choice(sorted(cov))}; got=set(cov[next(iter(t))])
        while True:
            q=sorted(cov); r.shuffle(q); b=max(q,key=lambda j:len(cov[j]-got))
            if not cov[b]-got: return frozenset(t)
            t.add(b); got|=cov[b]
    # ---- judgement: entries seen by the held-out pool, new random orders ----
    r2=random.Random(rec['fix']+'judge'); O=list(itertools.permutations(range(k))) if k<=4 else [r2.sample(range(k),k) for _ in range(40)]; EB=[]
    for o in O:
        if time.time()-t0>1000: res['truncated']=True; break
        EB.append(entry(o,RB))
    f=lambda t:sum(bool(H[e]&t) for e in EB)/len(EB); r3=random.Random(7); cs=[covset(r3) for _ in range(100)] if cov else []
    one=[f({j}) for j in FA]; res.update(orders=len(EB),held_minimal=len({e for e in EB if not any(x<e for x in EB)}),one_mean=st.mean(one),one_min=min(one),one_below=sum(x<1 for x in one),cov_mean=st.mean(map(f,cs)) if cs else None,cov_min=min(map(f,cs)) if cs else None,cov_size=st.mean(map(len,cs)) if cs else None,cov_below=sum(f(t)<1 for t in cs),rcs=f(Tset),rnd_same=st.mean(f(set(r3.sample(FA,min(len(Tset),len(FA))))) for _ in range(200)),pool=f(RA),states_run=runs[0])
    res['tests']=[dict(function='.'.join(ks[j][:2]),args=G._show(py,d,env,ks[j])[:300],fixed=str(P[j][1].get(P[j][3]))[:120],without=str(P[j][2].get(P[j][3]))[:120]) for j in sorted(Tset)]
    def WIT(m):
        js=sorted(H[m]&RA)[:3]+sorted(H[m]&RB)[:2]; G.put(d,F0(m)); o=G.replay(py,d,[ks[j] for j in js],env,90) or [{}]*len(js); G.put(d,news)
        return [dict(function='.'.join(ks[j][:2]),args=str(G._show(py,d,env,ks[j]))[:500],field=str(P[j][3]),fixed=str(P[j][1].get(P[j][3]))[:220],vulnerable=str(P[j][2].get(P[j][3]))[:220],state=str((o[q] or {}).get(P[j][3]))[:220]) for q,j in enumerate(js)]
    try:
        allm=sorted({m for m in Min}|{e for e in EB if not any(x<e for x in EB)},key=lambda m:(len(m),sorted(m))); ctrl=[frozenset([i]) for i in range(k) if works(frozenset([i])) and H.get(frozenset([i])) is not None and not H[frozenset([i])]]
        wit={}
        for m in allm: wit[m]=WIT(m)
        pickle.dump(dict(k=k,H={s:h for s,h in H.items() if h is not None},RA=RA,RB=RB,EB=EB,cov=cov,T=Tset,Min=Min,held_min=[m for m in allm if m not in Min],ctrl=ctrl,wit=wit,res=res),open(out.replace('.json','.pkl'),'wb'))
    except Exception as e: import traceback; res['dump_error']=traceback.format_exc()[-400:]
    return done('ok')
if __name__=='__main__':
    W,O=sys.argv[1:3]; os.makedirs(O,exist_ok=True)
    for sf in sorted(glob.glob(f'{W}/rec/*/state.pkl'),key=os.path.getsize):
        n=os.path.basename(os.path.dirname(sf)); o=f'{O}/{n}.json'
        if os.path.exists(o) or (len(sys.argv)>3 and not any(q in n for q in sys.argv[3].split(','))): continue
        try: x=analyse(sf,W,o)
        except Exception as e:
            import traceback; traceback.print_exc(); x=dict(project=n,cve='',status='error '+repr(e)[:150]); json.dump(x,open(o,'w'))
        g=lambda q:None if x.get(q) is None else round(x[q],2)
        print(x['project'],x['cve'][:16],x['status'],x.get('secs'),'k',x.get('k'),x.get('direction'),'f2p',x.get('f2p'),'min',x.get('minimal'),'| one',g('one_mean'),g('one_min'),x.get('one_below'),'| cov',g('cov_mean'),g('cov_min'),'size',g('cov_size'),x.get('coverable'),'/',x.get('changed_lines'),'| RCS',g('rcs'),'size',x.get('rcs_size'),'runs',x.get('rcs_runs'),'| random',g('rnd_same'),'| pool',g('pool'),flush=True)
