import sys,os,json,pickle,glob,difflib,collections; import judge as J, fixguard as G
OUT='read6'; os.makedirs(OUT,exist_ok=True); A=['qwen38-flash-next','nemotron35-30b','granite33-8b']; B=['gptoss-120b-chain','qwen38-27b-chain','dsv4-flash-chain','glm53-flash-chain']
U=json.load(open('units.json')); [U[q].update(state=v) for q,v in json.load(open('state2.json')).items()]
dd=lambda a,b,c:''.join(l for l in difflib.unified_diff(a.replace('\r\n','\n').splitlines(1),b.replace('\r\n','\n').splitlines(1),n=c) if not l.startswith(('---','+++')))
for n in (sys.argv[1].split(',') if len(sys.argv)>1 else U):
    if not U[n]['state'] or os.path.exists(f'{OUT}/{n}.txt') or not os.path.exists(f'res/{B[3]}/{n}.pkl'): continue
    Q=collections.OrderedDict(); FB=None
    for m in A+B:
        r=pickle.load(open(f'res/{m}/{n}.pkl','rb')); E=r['edits']; first=set(); FB=r['FB']
        for x in sorted(E,key=lambda x:(x['seed'],x['task'])):
            if not(x.get('hits') and x['hits']&r['FB']): continue
            if m in B:
                if x['seed'] in first: continue
                first.add(x['seed'])
            f=x.get('files') or E[x['same_as']]['files']; Q.setdefault(tuple(sorted(f.items())),[[],x['hits']&r['FB']])[0].append(f"{m}|{x['task']}|{x['seed']}")
    if not Q: continue
    z=J.pools(U[n]); P=z['P']; ks=[x[0] for x in P]; o=[f'######## {n}  held-out {len(FB)}']
    for q in z['news']: o.append(f'## FIX {q}\n'+dd(z['olds'][q],z['news'][q],1)[:2600])
    for i,(f,(who,h)) in enumerate(Q.items()):
        f=dict(f); o.append(f'## E{i} {" ".join(who)}  held-out inputs {len(h)}')
        for q in z['news']:
            if f[q]!=z['news'][q]: o.append(dd(z['news'][q],f[q],0)[:2300])
        h=sorted(h); j=h[len(h)//2]; G.put(z['d'],f); a=G.replay(z['py'],z['d'],[ks[j]],z['env'],90)[0]; G.put(z['d'],z['news']); c=P[j][3]; g=lambda y:' '.join(f'{k}={str(v)[:130]}' for k,v in (y or {}).items() if k in('kind','type','value') or k==c); o.append(f"INPUT {'.'.join(ks[j][:2])} {str(G._show(z['py'],z['d'],z['env'],ks[j]))[:260]}\n {c}: FIXED {g(P[j][1])}\n VULN {g(P[j][2])}\n EDIT {g(a)}")
    open(f'{OUT}/{n}.txt','w').write('\n'.join(o)); print(n,len(Q),flush=True)
