import sys; sys.path[:0]=['/home/claude/p5/fg2','/home/claude/p4','/home/claude/p5']; import os,json,glob,random,shutil,subprocess as S,time,traceback,re,csv,signal
os.chdir('/home/claude/p5'); import fixguard as G, atoms as T, rec2, rec3, rcs_full
B='/home/claude/p9'; G.C.update(SINCE='2020-01-01',MAX_LINES=250,MAX_FILES=8)
def seen():
    s=set()
    for d in glob.glob('/home/claude/p[1-7]/repos/*')+glob.glob('/home/claude/p[1-7]/*/repos/*')+glob.glob('/home/claude/pilot/repos/*')+glob.glob('/home/claude/p5/w*/rec/*'): s.add(re.sub(r'_[0-9a-f]{10}$','',os.path.basename(d)))
    for f in glob.glob('*.log')+glob.glob('/home/claude/p[1-7]/**/*.log',recursive=True): s|=set(re.findall(r'^## (\S+) ',open(f,errors='ignore').read(),re.M))
    return s|set(open('opened.txt').read().strip().split(','))|set(open('unseen.txt').read().strip().split(','))|{r['project'] for r in csv.DictReader(open('final_tried.csv'))}
def kof(d,r):
    n={f:G.gshow(d,r['fix'],f) for f in r['src']}; o={f:G.gshow(d,r['parent'],f) for f in r['src']}; n={f:s for f,s in n.items() if s and o[f] and G.okparse(s) and G.okparse(o[f]) and G.dump(s)!=G.dump(o[f])}; return len(T.atoms({f:o[f] for f in n},n)) if n else 0
def fix(r,src,grp):
    nm=f"{r['project']}_{r['fix'][:10]}"; f=f'{B}/out/{nm}.json'
    if os.path.exists(f): return
    w=f'{B}/w/{nm}'; shutil.rmtree(w,ignore_errors=True); [os.makedirs(f'{w}/{z}') for z in('repos','env','rec','tmp')]
    S.run(['git','-c','advice.detachedHead=false','clone','-q','--shared',src,f"{w}/repos/{r['project']}"]); r2=dict(r,W=w); log={}; t0=time.time(); sh=G.sh
    def al(*a): raise TimeoutError('limit of 1500 s')
    signal.signal(signal.SIGALRM,al); signal.alarm(1500)
    try:
        G.C['WORK']=w; py=rec3.env(r2,w); G.venv=lambda p,d:py; rec2.G.venv=G.venv; G.sh=lambda c,*k,**kw:(0,'') if 'pip' in c[:3] else sh(c,*k,**kw)
        try: s=rec2.record(r2,log)
        finally: G.sh=sh
        x=rcs_full.analyse(f'{w}/rec/{nm}/state.pkl',w,f) if s=='ok' else dict(status='record_'+s)
    except TimeoutError: x=dict(status='time_limit')
    except Exception as e: x=dict(status='error '+type(e).__name__,trace=traceback.format_exc()[-600:])
    finally: signal.alarm(0); G.sh=sh
    x.update(project=r['project'],cve=r['cve'],fix=r['fix'],date=r['date'],k_list=r['k'],group=grp,record=log,total_secs=round(time.time()-t0)); json.dump(x,open(f,'w')); shutil.rmtree(w,ignore_errors=True); g=lambda k:None if x.get(k) is None else round(x[k],2)
    print(grp,nm,x['cve'][:16],x['status'],x['total_secs'],'k',r['k'],'f2p',x.get('f2p'),'ways',x.get('minimal'),'| one',g('one_mean'),'| cov',g('cov_mean'),'| RCS',g('rcs'),x.get('rcs_size'),'| pool',g('pool'),flush=True)
if __name__=='__main__':
    m=sys.argv[1]
    if m=='plan':
        done={r['fix'] for r in csv.DictReader(open('final_tried.csv'))}; P={}
        for f in('cand.json','plan.json','plan_x.json'):
            for r in json.load(open(f)): P.setdefault(r['fix'][:10],r)
        U=[r for h,r in P.items() if h not in done and 2<=(r.get('k') or 0)<=40 and r['project']!='yt-dlp']; random.Random(20261226).shuffle(U); json.dump(U,open(B+'/U.json','w'))
        s=seen(); A=sorted(p for p in os.listdir('/home/claude/pilot/advdb/vulns') if p not in s and os.path.isdir('/home/claude/pilot/advdb/vulns/'+p)); random.Random(20261226).shuffle(A); json.dump(A,open(B+'/N_order.json','w')); print('U',len(U),'projects',len({r['project'] for r in U}),'N order',len(A),A[:8])
    if m=='U':
        for r in json.load(open(B+'/U.json')): fix(r,f"{r['W']}/repos/{r['project']}",'U')
    if m=='N':
        L=B+'/N_done.json'; D=json.load(open(L)) if os.path.exists(L) else {}; n=sum(bool(v.get('eligible')) for v in D.values())
        for p in json.load(open(B+'/N_order.json')):
            if n>=60: break
            if p in D and D[p].get('finished'): continue
            W=f'{B}/rn'; shutil.rmtree(W,ignore_errors=True); os.makedirs(W+'/repos'); G.C['WORK']=W; E=[]; why=''
            try:
                A=G.advisories('/home/claude/pilot/advdb',[p])
                if p not in A: why='no_fix_commit'
                else:
                    import collections; rc=collections.Counter(r for v in A[p].values() for r,_,_ in v).most_common(1)[0][0]
                    try: q=S.run(['git','clone','-q',f'https://github.com/{rc}',f'{W}/repos/{p}'],capture_output=True,timeout=240,env={**os.environ,'GIT_TERMINAL_PROMPT':'0'}).returncode
                    except S.TimeoutExpired: q=1
                    if q: why='clone_failed'
                    else:
                        recs,sk,_=G.pick(p,A[p]); why=json.dumps(sk)
                        for r in recs:
                            r['k']=kof(f'{W}/repos/{p}',r)
                            if 2<=r['k']<=40: E.append(r)
            except Exception as e: why='error '+repr(e)[:100]
            random.Random(p).shuffle(E); D[p]=dict(eligible=len(E),why=why,used=[r['fix'][:10] for r in E[:3]]); print('#',p,len(E),why[:120],flush=True)
            for r in E[:3]: fix(r,f'{W}/repos/{p}','N')
            n+=bool(E); D[p]['finished']=1; json.dump(D,open(L,'w'))
        print('N finished',n)
