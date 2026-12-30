"""For every merged fix: at later points in time, which atoms of the fix are still in the code, and are they lost together or one by one?
An atom counts as present when its normalised statement text still occurs in the same file (or, if the file moved, anywhere in the package)."""
import fixguard as G, atoms as T, os, glob, collections, json, re, datetime as dt, subprocess as S
G.C.update(WORK='/home/claude/p2/work',SINCE='2015-01-01'); P=sorted(os.path.basename(d) for d in glob.glob('/home/claude/p2/work/repos/*'))
A=G.advisories('/home/claude/pilot/advdb',P); norm=lambda s: re.sub(r'\s+','',re.sub(r'#.*','',s)).replace('"',"'"); out=[]
for p in P:
    if p not in A: continue
    try: recs,_,_=G.pick(p,A[p])
    except Exception: continue
    d=f'/home/claude/p2/work/repos/{p}'; head=G.git(d,'rev-parse','origin/HEAD')[1].strip()
    for r in recs:
        try:
            news={f:G.gshow(d,r['fix'],f) for f in r['src']}; olds={f:G.gshow(d,r['parent'],f) for f in r['src']}; news={f:s for f,s in news.items() if s and olds[f] and G.dump(s)!=G.dump(olds[f])}; a=T.atoms({f:olds[f] for f in news},news)
        except Exception: continue
        tx=[]
        for x in a:
            t=norm(''.join(news[x['file']].splitlines(True)[x['lo']:x['hi']]))
            if len(t)>=8 and norm(news[x['file']]).count(t)==1 and t not in norm(olds[x['file']]): tx.append((x['file'],t))
        if len(tx)<1: continue
        t0=int(G.git(d,'show','-s','--format=%ct',r['fix'])[1]); 
        if S.run(['git','-C',d,'merge-base','--is-ancestor',r['fix'],head]).returncode: continue
        row=dict(project=p,cve=r['cve'],fix=r['fix'][:10],date=r['date'],k=len(tx),pts=[])
        for m in(1,3,6,12,18,24,36,48,60):
            c=G.git(d,'rev-list','-1',f'--before={t0+int(m*30.44*86400)}','--ancestry-path',f"{r['fix']}..{head}")[1].strip()
            if t0+m*30.44*86400>dt.datetime.now().timestamp(): break
            if not c: row['pts'].append((m,[1]*len(tx))); continue
            cur={}
            for f in {f for f,_ in tx}: cur[f]=norm(G.gshow(d,c,f) or '')
            pres=[int(t in cur[f]) for f,t in tx]
            miss=[i for i,q in enumerate(pres) if not q]
            if miss:
                fl=[x for x in G.git(d,'ls-tree','-r','--name-only',c)[1].split('\n') if x.endswith('.py') and 'test' not in x][:400]
                for i in miss:
                    b=os.path.basename(tx[i][0])
                    if any(tx[i][1] in norm(G.gshow(d,c,x) or '') for x in fl if os.path.basename(x)==b and x!=tx[i][0]): pres[i]=1
            row['pts'].append((m,pres))
        out.append(row)
json.dump(out,open('/home/claude/p4/hist.json','w')); print(len(out),'fixes',len({r['project'] for r in out}),'projects',sum(r['k'] for r in out),'atoms')
for m in(1,3,6,12,18,24,36,48,60):
    R=[(r['k'],p) for r in out for mm,p in r['pts'] if mm==m]; n=sum(k for k,_ in R); g=sum(sum(p) for _,p in R)
    M=[(k,p) for k,p in R if k>=2]; full=sum(sum(p)==0 for k,p in M); part=sum(0<sum(p)<k for k,p in M)
    if n: print(f'{m:3} months: fixes {len(R)}, atoms present {g}/{n} = {g/n:.2f} | fixes with 2+ atoms {len(M)}: intact {len(M)-full-part}, partly changed {part}, all changed {full}')
