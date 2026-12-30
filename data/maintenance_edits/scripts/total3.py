import pickle,json,collections,random,sys,os
U=json.load(open('units.json'))
def rows(M):
    C=json.load(open(f'class_{M}.json')); R=[]; miss=[]; 
    if M=='gptoss-120b': C['false']+=['mistune_1bef343ade','werkzeug_cf275f42ac','pypdf_77d7b8d7cf']
    for n,u in U.items():
        f=f'res/{M}/{n}.pkl' if u['state'] else f'rest/{M}/{n}.edits.pkl'; f=f if os.path.exists(f) else (f'rest/v2/{n}.edits.pkl' if M.endswith('-v2') else f'rest/both/{n}.edits.pkl')
        if not os.path.exists(f): miss.append(n); continue
        r=pickle.load(open(f,'rb'))
        for x in r['edits']:
            if x.get('model',M)!=M: continue
            l=bool(x['hits']&r['FB']) if u['state'] and x.get('hits') else x.get('lost',False); q=f"{n}|{x['task']}|{x['seed']}"; k=next((c for c in('false','prompt','small') if n in C.get(c,[]) or q in C.get(c,[])),'clear') if l else None; R.append(dict(fix=n,project=n.rsplit('_',1)[0],task=x['task'],seed=x['seed'],status=x['status'],lost=l,kind=k))
    return R,miss
def ci(V,f):
    g=collections.defaultdict(list); [g[v['project']].append(bool(f(v))) for v in V]; r=random.Random(1); s={k:(sum(x),len(x)) for k,x in g.items()}; K=list(s); o=[]
    for _ in range(10000): c=r.choices(K,k=len(K)); o.append(sum(s[k][0] for k in c)/sum(s[k][1] for k in c))
    o.sort(); return [round(100*o[int(q*10000)],1) for q in(.025,.975)]
for M in sys.argv[1:]:
    R,miss=rows(M); V=[r for r in R if r['status'] in('ran','unchanged')]; W=[r for r in V if r['status']=='ran']; print('\n##',M,'edits',len(R),'valid',len(V),'changed',len(W),'missing',miss,dict(collections.Counter(r['status'] for r in R)))
    for t,f in(('automatic',lambda r:r['lost']),('no false alarms',lambda r:r['lost'] and r['kind']!='false'),('also no made-up constants',lambda r:r['kind'] in('clear','small')),('clear only',lambda r:r['kind']=='clear')): L=[r for r in V if f(r)]; print('  ',t.ljust(26),len(L),f'{100*len(L)/len(V):.1f}%',ci(V,f),f'of changed {100*len(L)/len(W):.1f}%','fixes',len({r["fix"] for r in L}),'seeds',[sum(r['seed']==s for r in L) for s in(0,1,2)],dict(collections.Counter(r['task'] for r in L)))
