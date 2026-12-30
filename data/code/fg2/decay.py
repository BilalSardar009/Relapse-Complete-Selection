import fixguard as G, pickle, glob, json, os, sys, tempfile, subprocess as S, collections
G.C.update(WORK='/home/claude/p2/work'); import _fgobs
def merge(cur,base,new):
    t=tempfile.mkdtemp(); 
    for n,s in(('c',cur),('b',base),('n',new)): open(f'{t}/{n}','w').write(s)
    p=S.run(['git','merge-file','-p',f'{t}/c',f'{t}/b',f'{t}/n'],capture_output=True,text=True); return p.stdout if p.returncode==0 else None
out=[]
for f in sorted(glob.glob('/home/claude/p2/work/rec/*/state.pkl')):
    st=pickle.load(open(f,'rb')); rec=st['rec']; p=rec['project']; rf=f"/home/claude/p3/res/{p}_{rec['fix'][:10]}.json"
    if not os.path.exists(rf): continue
    x=json.load(open(rf)); 
    if x['status']!='ok': continue
    d=[q for q in glob.glob('/home/claude/p2/work/repos/*') if os.path.basename(q)==p][0]; py=f'/home/claude/p2/work/env/{p}/bin/python'; env=G.penv(d)
    cuts={(w['kind'],w['desc']):w for w in x['weakenings'] if w.get('relapse') and w.get('security_inputs')}
    if not cuts: continue
    head=G.git(d,'rev-parse','origin/HEAD')[1].strip(); G.git(d,'checkout','-qf',head); G.git(d,'clean','-fdq')
    tdirs=[t for t in('tests','test') if os.path.isdir(f'{d}/{t}')] or ['.']
    A,rc,o=G.pytest(py,d,tdirs,env,400); B,_,_=G.pytest(py,d,tdirs,env,400)
    row=dict(project=p,cve=rec['cve'],head=head[:8],cuts=[])
    if not A or not B: row['err']=str(rc)+o[-150:]; out.append(row); print(row,flush=True); continue
    ok={k for k in A if A[k]=='pass' and B.get(k)=='pass'}; row.update(tests=len(A),stable=len(ok))
    ks=[k[0] for k in st['keep']]; sec=[j for j in range(len(ks)) if st['keep'][j][4]=='S']
    base=G.replay(py,d,[ks[j] for j in sec],env,60); fine=[q for q,j in enumerate(sec) if not G.bad(base[q]) and not G.relapse(base[q],st['keep'][j][2],st['keep'][j][3])]
    for w in st['W']:
        k=(w['kind'],w['desc'])
        if k not in cuts: continue
        files={}; stat=None
        for fn,new in w['files'].items():
            if new==st['news'][fn]: continue
            if not os.path.exists(f'{d}/{fn}'): stat='file gone'; break
            cur=open(f'{d}/{fn}').read(); m=merge(cur,st['news'][fn],new)
            if m is None or m==cur: stat='code changed'; break
            files[fn]=m
        c=dict(kind=k[0],desc=k[1],caught_at_fix=cuts[k]['caught'],stat=stat)
        if not stat:
            G.put(d,files); r=G.replay(py,d,[ks[sec[q]] for q in fine],env,60); c['still_relapses']=sum(G.relapse(r[i],st['keep'][sec[q]][2],st['keep'][sec[q]][3]) for i,q in enumerate(fine))
            T,_,_=G.pytest(py,d,tdirs,env,400); G.git(d,'checkout','-qf',head); c['failing_now']=None if T is None else sum(T.get(t)!='pass' for t in ok); c['caught_now']=None if T is None else c['failing_now']>0
        row['cuts'].append(c)
    out.append(row); json.dump(out,open('/home/claude/p3/decay.json','w'),indent=1)
    print(p,rec['cve'][:20],'head',row['head'],'stable',len(ok),[(c['kind'][:18],'fix:'+str(c['caught_at_fix'])[0],'now:'+str(c.get('caught_now'))[0],c.get('still_relapses'),c['stat']) for c in row['cuts']],flush=True)
print('DONE')
