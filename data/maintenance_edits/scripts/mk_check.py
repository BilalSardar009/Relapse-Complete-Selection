"""rating page for the edits of the main run that lost a fix, with one unchanged-behaviour control for each fix. The kind and the model of an item are only in the key file."""
import sys,json,glob,os,pickle,random,difflib,yaml,shutil,ast,subprocess as S,collections; import judge as J, fixguard as G
MS=['gptoss-120b-v2','qwen38-27b-v2','dsv4-flash-v2','glm53-flash-v2']; U=json.load(open('units.json')); [U[q].update(state=v) for q,v in json.load(open('state2.json')).items()]; PL={f"{r['project']}_{r['fix'][:10]}":r for r in json.load(open('/home/claude/p10/plan_cd.json'))}
def adv(p,c):
    for q in glob.glob('/home/claude/pilot/advdb/vulns/*/'):
        if os.path.basename(q[:-1]).lower().replace('_','-')!=p.lower().replace('_','-'): continue
        for f in glob.glob(q+'*.yaml'):
            t=open(f).read()
            if c in t:
                y=yaml.safe_load(t)
                if c in [y.get('id')]+(y.get('aliases') or []): return (y.get('details') or '').strip()
    return ''
def ud(a,b,f,n): return [l.rstrip('\n') for l in difflib.unified_diff(a.replace('\r\n','\n').splitlines(1),b.replace('\r\n','\n').splitlines(1),f,f,n=n)][2:]
dump=lambda s:ast.dump(ast.parse(s)); rng=random.Random(20261229); N=[]
for n in sorted(U):
    L=[]; C=[]; sf=U[n].get('state')
    if sf and os.path.exists(f'res/{MS[0]}/{n}.pkl'):
        for m in MS:
            r=pickle.load(open(f'res/{m}/{n}.pkl','rb'))
            for e in r['edits']:
                if e['status']!='ran' or 'files' not in e or 'same_as' in e: continue
                h=e.get('hits') or frozenset(); (L if h&r['FB'] else C).append((m,e,r))
        W='rec'
    elif os.path.exists(f'rest/v2/{n}.edits.pkl'):
        x=pickle.load(open(f'rest/v2/{n}.edits.pkl','rb'))
        for e in x['edits']:
            if 'files' in e and e['status']=='ran': (L if e['lost'] else C).append((e['model'],e,x))
        W='rest'
    else: continue
    if L: N.append((n,W,L,C))
fixes=[]; items=[]; key=[]
rng.shuffle(N)
for n,W,L,C in N:
    fid=f'F{len(fixes)+1:02d}'; p=n.rsplit('_',1)[0]
    if W=='rec':
        A=f'alt/{n}'; sf=U[n]['state']; w0=sf.split('/rec/')[0]
        if not os.path.exists(A): os.makedirs(A+'/rec'); os.makedirs(A+'/repos'); os.makedirs(A+'/tmp'); shutil.copytree(os.path.dirname(sf),f'{A}/rec/{n}'); os.symlink(w0+'/env',A+'/env'); S.run(['git','clone','-q','--shared',f'{w0}/repos/{p}',f'{A}/repos/{p}'],capture_output=True)
        z=J.pools(dict(U[n],state=f'/home/claude/p10/{A}/rec/{n}/state.pkl')); news,olds,cve=z['news'],z['olds'],z['rec']['cve']
    else:
        r=PL[n]; d=r['W']+'/repos/'+p; sh=lambda c,q:S.run(['git','-C',d,'show',f'{c}:{q}'],capture_output=True,text=True).stdout; z=None; cve=r['cve']; fs=set().union(*(set(e['files']) for _,e,_ in L)); news={q:sh(r['fix'],q) for q in fs}; olds={q:sh(r['parent'],q) for q in fs}
    c=cve.split('+')[0]; fixes.append(dict(id=fid,project=p,cve=cve,fix=n.rsplit('_',1)[1],adv=adv(p,c),diff=[(q,ud(olds[q],news[q],q,4)) for q in news if olds[q]!=news[q]]))
    g=collections.OrderedDict()
    for m,e,r in L: g.setdefault(tuple(dump(e['files'][q]) for q in sorted(news)),[]).append((m,e,r))
    same=tuple(dump(news[q]) for q in sorted(news)); cc=[t for t in C if tuple(dump(t[1]['files'][q]) for q in sorted(news))!=same]; its=[('lost',v) for v in g.values()]+([('control',[rng.choice(cc)])] if cc else []); rng.shuffle(its)
    for j,(k,v) in enumerate(its):
        m,e,r=v[0]; ev=[]
        if z:
            P=z['P']; pool=sorted(j for j in ((e.get('hits') or frozenset())&r['FB'] if k=='lost' else r['FB']) if j<len(P)); hs=sorted(rng.sample(pool,min(2,len(pool)))); ks=[P[j][0] for j in hs]; G.put(z['d'],e['files']); a=G.replay(z['py'],z['d'],ks,z['env'],90) or [{}]*len(hs); G.put(z['d'],z['news'])
            for q,j_ in enumerate(hs): f=P[j_][3]; ev.append(dict(call='.'.join(ks[q][:2]),arguments=str(G._show(z['py'],z['d'],z['env'],ks[q]))[:600],observed=str(f),with_fix=str(P[j_][1].get(f))[:300],without_fix=str(P[j_][2].get(f))[:300],in_this_version=str((a[q] or {}).get(f))[:300]))
        items.append(dict(id=f'{fid}-{j+1}',fix=fid,diff=[(q,ud(news[q],e['files'][q],q,5)) for q in news if news[q]!=e['files'][q]],ev=ev)); key.append(dict(id=f'{fid}-{j+1}',name=n,kind=k,edits=[f"{m}|{e['task']}|{e['seed']}" for m,e,_ in v]))
    print(n,W,len(its),bool(fixes[-1]['adv']),flush=True)
json.dump(dict(first=len(fixes)//2,fixes=fixes,items=items),open('check_items.json','w')); json.dump(key,open('check_key.json','w'),indent=0); print(len(fixes),len(items),collections.Counter(k['kind'] for k in key))
