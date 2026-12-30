"""all numbers of the comparison on the lost edits of the main run, one place. output final.json"""
import explore2 as X, statistics as st, random, collections, pickle, os, json
from cmpw2 import ci
from comb import greedy
from rcsw import minimal
from rev2 import cls,spec,DEV
P,V2,T3=X.P,X.V2,X.T3
AE=collections.defaultdict(lambda:collections.defaultdict(list))
for M in V2:
    for n in P:
        f=f'ress/v2/{n}.edits.pkl'
        for y in (pickle.load(open(f,'rb'))['edits'] if os.path.exists(f) else []):
            if y.get('model')==M and y.get('hits') and y['hits']&set(P[n]['RA']): AE[M][n].append(frozenset(y['hits']&set(P[n]['RA'])))
def pairs(Ms,first=False,Z=100):
    F=[]
    for M in Ms:
        for n,E in X.keep([M]).items():
            if not E: continue
            p=P[n]; RA=p['RA']; c=cls(n); sp=spec(n); ex=[h for o in V2 if o!=M for h in AE[o][n]] if not first else []; s=collections.defaultdict(list); N=collections.defaultdict(list)
            for z in range(Z):
                r=random.Random(z); a=X.order(p,r,''); k=len(a); rm=greedy(p['S'],RA,r) or [r.choice(RA)]; cb=X.comb(p,r); cv=cb[len(rm):]; cov=[]; got=set()
                while p['cov']:
                    q=sorted(p['cov']); r.shuffle(q); b=max(q,key=lambda j:len(p['cov'][j]-got))
                    if not p['cov'][b]-got: break
                    cov.append(b); got|=p['cov'][b]
                S={'one':[r.choice(RA)],'coverage':cov or rm[:1],'one_part':rm,'rcs':greedy(p['Pt'],RA,r),'random':X.fill(p,r,[],k),'comb':X.fill(p,r,cb,k),'rcsw':a,'pool':RA}
                w=greedy(minimal(p['V']),RA,r) or [r.choice(RA)]; S['weak only']=X.fill(p,r,w,k)
                if c is not None: S['mut']=X.fill(p,r,greedy(minimal(c),RA,r) or [r.choice(RA)],k)
                if not first: b=greedy(minimal(p['Pt']+p['V']+ex),RA,r); q=len(b); S.update(learn=b,rcsw_l=X.fill(p,r,a,q),comb_l=X.fill(p,r,cb,q))
                if sp and sp['rcsw']: S['desc']=sp['rcsw']['T']; S['comb_d']=X.fill(p,r,cb,len(S['desc']))
                for q,t in S.items(): t=set(t); s[q].append(st.mean(bool(x['hits']&t) for x in E)); N[q].append(len(t))
            o=dict(model=M,fix=n,project=n.rsplit('_',1)[0],edits=len(E),n={q:st.mean(v) for q,v in N.items()},always={q:min(v)>.9999 for q,v in s.items()},**{q:st.mean(v) for q,v in s.items()}); o['one']=st.mean(len(x['hits']&set(RA))/len(RA) for x in E); o['always']['one']=all(set(RA)<=x['hits'] for x in E); F.append(o)
    return F
def show(t,F,D):
    r=dict(pairs=len(F),edits=sum(f['edits'] for f in F),fixes=len({f['fix'] for f in F}),projects=len({f['project'] for f in F})); print('\n##',t,r)
    for q in ('one','coverage','one_part','rcs','random','comb','mut','weak only','rcsw','desc','comb_d','rcsw_l','comb_l','learn','pool'):
        G=[f for f in F if q in f]
        if G: r[q]=[st.mean(f[q] for f in G),sum(f['always'][q] for f in G),st.mean(f['n'][q] for f in G),len(G)]; print('  ',q.ljust(10),round(r[q][0],3),'always',r[q][1],'tests',round(r[q][2],2),'pairs',len(G))
    for a,b in(('rcsw','comb'),('rcsw','mut'),('mut','comb'),('rcsw','weak only'),('rcs','coverage'),('rcsw','rcs'),('learn','rcsw_l'),('learn','comb_l'),('desc','comb_d')):
        G=[f for f in F if a in f and b in f]
        if G: r[a+'-'+b]=ci(G,a,b); print('  ',a,'-',b,*r[a+'-'+b],'better',sum(f[a]-f[b]>.0005 for f in G),'worse',sum(f[a]-f[b]<-.0005 for f in G))
    D[t]=r
if __name__=='__main__':
    D={}; A=pairs(V2); show('test3',[f for f in A if f['model'] in T3],D); show('test3 nodev',[f for f in A if f['model'] in T3 and f['fix'] not in DEV],D); show('gptoss',[f for f in A if f['model']==V2[0]],D); show('all4',A,D); show('all4 nodev',[f for f in A if f['fix'] not in DEV],D)
    for m in T3: show(m,[f for f in A if f['model']==m],D)
    B=pairs(X.MS[1:],True); show('first3',B,D); show('first3 nodev',[f for f in B if f['fix'] not in DEV],D)
    json.dump(D,open('final.json','w'),indent=1)
