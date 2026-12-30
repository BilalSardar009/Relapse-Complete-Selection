"""recorder without a suite requirement. usage: rec2.py OUT chain/of  (reads plan.json) ; optional seeds in seeds/<project>_<fix10>.py"""
import sys; sys.path[:0]=['/home/claude/p5/fg2','/home/claude/p4','/home/claude/p5']; import os,json,glob,pickle,random,re,time,collections,shutil,traceback
import fixguard as G, rcs; assert G.HERE.endswith('fg2')
os.environ.update(AIOHTTP_NO_EXTENSIONS='1',YARL_NO_EXTENSIONS='1')
def record(r,log):
    p=r['project']; W=r['W']; d=f'{W}/repos/{p}'; G.C.update(WORK=W,INPUTS=1500,DMAX=300,T=0.5); rng=random.Random(r['fix']); t0=time.time()
    for q in('tmp','rec','env'): os.makedirs(f'{W}/{q}',exist_ok=True)
    G.git(d,'reset','-q','--hard'); G.git(d,'clean','-fdq','-e','*.egg-info'); G.git(d,'checkout','-qf',r['fix'])
    news={f:G.gshow(d,r['fix'],f) for f in r['src']}; olds={f:G.gshow(d,r['parent'],f) for f in r['src']}; news={f:s for f,s in news.items() if s and olds[f] and G.okparse(s) and G.okparse(olds[f]) and G.dump(s)!=G.dump(olds[f])}; olds={f:olds[f] for f in news}
    if not news: return 'no_semantic_change'
    py=G.venv(p,d); G.sh([py,'-m','pip','install','-q','--disable-pip-version-check','-e','.'],d,300)
    INS={}; nt=0
    for f in news:
        ops,_=G.blocks(olds[f],news[f]); q,F=G.targets_of(news[f],olds[f],{x for o in ops for x in range(o[3]+1,max(o[4],o[3]+1)+1)}); INS[f]=G.instrument(news[f],q,F); nt+=len(q)
    log['targets']=nt
    if not nt: return 'no_common_function'
    rd=f"{W}/rec/{p}_{r['fix'][:10]}"; shutil.rmtree(rd,ignore_errors=True); os.makedirs(rd)
    mods={os.path.basename(f)[:-3] if not f.endswith('__init__.py') else os.path.basename(os.path.dirname(f)) for f in news}; fn={x for f in news for x in re.findall(r'def (\w{5,})',news[f])}
    ch=[f for f in G.git(d,'diff','--name-only','--diff-filter=AM',r['parent'],r['fix'])[1].split('\n') if f.endswith('.py') and G.istest(f) and os.path.basename(f)!='conftest.py']
    allt=[os.path.relpath(x,d) for x in glob.glob(d+'/**/*test*.py',recursive=True) if '/node_modules/' not in x and os.path.basename(x)!='conftest.py']
    sc=lambda f:sum(len(re.findall(r'\b'+re.escape(m)+r'\b',txt)) for txt in [open(f'{d}/{f}',errors='replace').read()] for m in mods)
    near=sorted((f for f in allt if f not in ch),key=lambda f:-sc(f)); near=[f for f in near if sc(f)][:12]; tg=ch+near; log['test_files']=len(tg)
    G.put(d,INS); env=G.penv(d,FG_REC=rd); st=collections.Counter()
    for f in tg:
        if time.time()-t0>420: break
        b,_,_=G.pytest(py,d,[f],env,100)
        if b: st.update(b.values())
    log['tests']=dict(st); sd=f"/home/claude/p5/seeds/{p}_{r['fix'][:10]}.py"
    if os.path.exists(sd):
        b,_,o=G.pytest(py,d,[sd],env,100); log['seed']=dict(collections.Counter((b or {'none':'did not run '+(o or '')[-200:]}).values()))
    G.put(d,news)
    if not os.path.exists(rd+'/args.pkl'): return 'no_call_recorded'
    lit=lambda D:[x for s in D.values() for x in G.literals([s])]; toks=[]
    for f in news: toks+=sorted(G.literals([news[f]])^G.literals([olds[f]]),key=lambda v:(type(v).__name__,len(str(v)),str(v)))
    for f in ch: toks+=sorted(G.literals([G.gshow(d,r['fix'],f) or ''])-G.literals([G.gshow(d,r['parent'],f) or '']),key=lambda v:(type(v).__name__,len(str(v)),str(v)))
    if os.path.exists(sd): toks+=sorted(G.literals([open(sd).read()]),key=str)
    toks=list(dict.fromkeys(toks))[:300]; json.dump(toks,open(rd+'/tok.json','w')); nm=set()
    for f in news: nm|=set(re.findall(r'[A-Za-z_]\w+',news[f]))-set(re.findall(r'[A-Za-z_]\w+',olds[f]))
    nm=sorted(nm)[:400]; env=G.penv(d,FG_NAMES=json.dumps(nm)); PC=collections.Counter(); log['differences']=0
    def gen(out,n,seed,*w):
        G.sh([py,G.HERE+'/_fgobs.py','gen',rd+'/args.pkl',out,str(n),rd+'/tok.json',str(seed),*w],d,240,env); return pickle.load(open(out,'rb')) if os.path.exists(out) else []
    def tri(its):
        f1=G.replay(py,d,its,env); G.put(d,olds); v1=G.replay(py,d,its,env); G.put(d,news); cd=[i for i in range(len(its)) if G.sep(f1[i],v1[i])]; log['differences']+=len(cd); log['comparable']=log.get('comparable',0)+sum(not G.bad(x) for x in f1)
        if len(cd)>600:
            g=collections.defaultdict(list); nw=[]
            for i in cd: c=G.sep(f1[i],v1[i]); g[(its[i][:2],c,str(G.at(v1[i],c))[:60],str(G.at(f1[i],c))[:60],its[i][3])].append(i)
            for v in g.values(): rng.shuffle(v)
            while len(nw)<600 and any(g.values()):
                for q in list(g):
                    if g[q] and len(nw)<600: nw.append(g[q].pop())
            cd=nw
        J=[its[i] for i in cd]; f2=G.replay(py,d,J,env); G.put(d,olds); v2=G.replay(py,d,J,env); G.put(d,news); o=[]
        for q,i in enumerate(cd):
            c=G.sep(f1[i],v1[i],f2[q],v2[q])
            if c:
                z=G.polarity(f1[i],v1[i],c); PC[z]+=1
                if z in 'SV': o.append((its[i],f1[i],v1[i],c,z))
        return o
    keep=tri(gen(rd+'/inputs.pkl',1500,7))
    if keep:
        pickle.dump([k[0] for k in keep],open(rd+'/w1.pkl','wb')); k2=gen(rd+'/in2.pkl',750,8,rd+'/w1.pkl'); keep+=tri(k2) if k2 else []
    log['classes']=dict(PC)
    if len(keep)>300:
        rng.shuffle(keep); keep.sort(key=lambda k:(k[4]!='S',k[0][3]!='carved')); c=[k for k in keep if k[0][3]=='carved'][:100]; ci={id(k) for k in c}; rest=[k for k in keep if id(k) not in ci]; keep=c+rest[:300-len(c)]
    if not keep: return 'no_input_shows_the_flaw'
    pickle.dump(dict(rec=r,news=news,olds=olds,keep=keep,names=nm),open(rd+'/state.pkl','wb')); return 'ok'
if __name__=='__main__':
    O=sys.argv[1]; a,n=map(int,sys.argv[2].split('/')); os.makedirs(O,exist_ok=True); P=json.load(open('plan.json')); only=sys.argv[3].split(',') if len(sys.argv)>3 else None; ps=sorted({r['project'] for r in P},key=lambda p:[r['project'] for r in P].index(p))
    for i,p in enumerate(ps):
        if i%n!=a: continue
        for r in [r for r in P if r['project']==p]:
            nm=f"{p}_{r['fix'][:10]}"; f=f'{O}/{nm}.json'
            if (only and nm not in only) or os.path.exists(f): continue
            if os.statvfs('/').f_bavail*4096<4e9: print('low disk, stopped'); sys.exit()
            log={}; t=time.time()
            try:
                s=record(r,log); x=rcs.analyse(f"{r['W']}/rec/{nm}/state.pkl",r['W'],f) if s=='ok' else dict(project=p,cve=r['cve'],fix=r['fix'],status='record_'+s)
            except Exception as e: x=dict(project=p,cve=r['cve'],fix=r['fix'],status='error '+repr(e)[:150],trace=traceback.format_exc()[-500:])
            x.update(record=log,total_secs=round(time.time()-t)); json.dump(x,open(f,'w')); g=lambda q:None if x.get(q) is None else round(x[q],2)
            print(nm,x['cve'][:16],x['status'],x['total_secs'],'k',r['k'],log.get('tests'),log.get('classes'),x.get('direction'),'f2p',x.get('f2p'),'ways',x.get('minimal'),'| one',g('one_mean'),x.get('one_below'),'| cov',g('cov_mean'),g('cov_min'),'| RCS',g('rcs'),x.get('rcs_size'),'| pool',g('pool'),flush=True)
