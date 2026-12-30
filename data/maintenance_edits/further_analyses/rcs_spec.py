"""Relapse-Complete Synthesis (RCS) against fail-to-pass (F2P) tests, F2P with full patch coverage, and random sets of the same size.
usage: rcs.py WORK OUT [filter]"""
import sys; sys.path[:0]=['/home/claude/p10','/home/claude/p5/fg2','/home/claude/p4']; import glob,json,os,pickle,random,itertools,collections,time,types,statistics as st
import math, fixguard as G, atoms as T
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
    b0=undefined(news) or set(); rr={i for i,x in enumerate(A) if x['kind']=='Return'}; ALL=frozenset(range(k)); F0=lambda s:T.build(news,[A[i] for i in sorted(s)]); mods=[G.modname(d,f) for f in news]; work={}; H={}; runs=[0]; budget=lambda: time.time()-t0>15000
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
    def _ran(F):
        G.put(d,F); ok=G.sh([py,'-c','import '+','.join(mods)],d,60,env)
        if ok[0]: G.put(d,news); return None,ok[1][-200:]
        rl=lambda o,J:[j for q,j in enumerate(J) if G.relapse(o[q],P[j][2],P[j][3])]; h=rl(G.replay(py,d,ks,env,90),range(len(ks))); h=rl(G.replay(py,d,[ks[j] for j in h],env,90),h) if h else h; G.put(d,news); return frozenset(h),None
    pass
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
    nm=p+'_'+rec['fix'][:10]; src=next((q for q in (f'/home/claude/p10/ress/{d_}/{nm}.pkl' for d_ in('all','v2','glm53-flash','both','gptoss-120b')) if os.path.exists(q)),f'/home/claude/p5/fullrec/{nm}.pkl')
    old=pickle.load(open(src,'rb')); res['same_pool']=old['RA']==RA and old['RB']==RB
    if res['same_pool']: H.update({s_:h for s_,h in old['H'].items() if s_ not in H})
    wk=pickle.load(open(f'/home/claude/p10/rcsw/{nm}.pkl','rb')); WK=sorted({frozenset(q[3]&RA) for q in wk['F'] if q[3] and q[3]&RA},key=lambda q:(len(q),sorted(q))); WK=[q for q in WK if not any(z<q for z in WK)] if wk['RA']==RA else None
    if WK is None: return done('other_pool')
    singles=[frozenset([i]) for i in range(k) if works(frozenset([i])) and hit(frozenset([i])) and H[frozenset([i])]&RA]
    def run(weak):
        known=list(singles); clean=tot=0; r1=random.Random(rec['fix']+'spec')
        def choose():
            left=[H[m]&RA for m in known]+list(weak); t=set()
            while left:
                b=max(sorted(RA),key=lambda j:sum(j in q for q in left)); t.add(b); left=[q for q in left if b not in q]
            return t
        T=choose(); c=lambda i:math.ceil(10*math.log((i+1)*(i+2)/.1)); misses=0
        while clean<c(len(known)) and not budget():
            e=entry(r1.sample(range(k),k),RA); tot+=1
            if H[e]&T: clean+=1
            else:
                m=shrink(e); assert m not in known; known.append(m); T=choose(); clean=0; misses+=1
        return dict(T=sorted(T),ways=[sorted(m) for m in known],orders=tot,misses=misses,finished=clean>=c(len(known)),runs=runs[0])
    A1=run([]); A2=run(WK); res.update(rcs=A1,rcsw=A2)
    pickle.dump(dict(RA=RA,RB=RB,H={s_:h for s_,h in H.items() if h is not None},EB=old['EB'] if res['same_pool'] else None,rcs=A1,rcsw=A2),open(out.replace('.json','.pkl'),'wb'))
    return done('ok')
if __name__=='__main__':
    import traceback; O=sys.argv[1]; os.makedirs(O,exist_ok=True); U=json.load(open('/home/claude/p10/units.json'))
    for n in sys.argv[2].split(','):
        o=f'{O}/{n}.json'
        if os.path.exists(o): continue
        sf=U[n]['state']
        try: x=analyse(sf,sf.split('/rec/')[0],o)
        except Exception as e: x=dict(status='error',trace=traceback.format_exc()[-600:])
        print(n,x['status'],x.get('secs'),'k',x.get('k'),{q:(len(x[q]['T']),x[q]['orders'],x[q]['misses'],x[q]['finished']) for q in('rcs','rcsw') if q in x},x.get('same_pool'),x.get('trace',''),flush=True)
