import explore2 as X, statistics as st, random, collections, pickle, os
from cmpw2 import ci
from comb import greedy
from rcsw import minimal
P=X.P; V2=X.V2; AE=collections.defaultdict(lambda:collections.defaultdict(list))
for M in V2:
    for n in P:
        f=f'ress/v2/{n}.edits.pkl'
        for y in (pickle.load(open(f,'rb'))['edits'] if os.path.exists(f) else []):
            if y.get('model')==M and y.get('hits') and y['hits']&set(P[n]['RA']): AE[M][n].append(frozenset(y['hits']&set(P[n]['RA'])))
DEV={'authlib_867e3f87b0','restrictedpython_3b47440070','pyjwt_801cd12852','pyjwt_e6f4840100'}
def go(Ms,skip=()):
    F=[]
    for M in Ms:
        for n,E in X.keep([M]).items():
            if not E or n in skip: continue
            p=P[n]; ex=[h for o in V2 if o!=M for h in AE[o][n]]; s=collections.defaultdict(list)
            for z in range(100):
                r=random.Random(z); a=greedy(minimal(p['Pt']+p['V']),p['RA'],r); b=greedy(minimal(p['Pt']+p['V']+ex),p['RA'],r); k=len(b); S={'RCS-W':a,'RCS-W+edits':b,'RCS-W filled':X.fill(p,r,a,k),'comb filled':X.fill(p,r,X.comb(p,r),k),'random':X.fill(p,r,[],k),'edits only':greedy(minimal(ex),p['RA'],r) if ex else []}
                for q,t in S.items(): s[q].append(st.mean(bool(x['hits']&set(t)) for x in E))
                s['n'].append(k)
            F.append(dict(project=n.rsplit('_',1)[0],has=bool(ex),**{q:st.mean(v) for q,v in s.items()}))
    return F
for t,Ms,sk in(('all four',V2,()),('without dev fixes',V2,DEV),('three test models',X.T3,())):
    F=go(Ms,sk); print(t,len(F),'pairs, with edits of others',sum(f['has'] for f in F),{q:round(st.mean(f[q] for f in F),3) for q in F[0] if q not in('project','has')},'| +edits vs filled',ci(F,'RCS-W+edits','RCS-W filled'),'| vs comb',ci(F,'RCS-W+edits','comb filled'))
