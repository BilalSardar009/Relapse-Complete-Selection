"""ablation on the lost edits of the main run: weaker versions only, ways back only, both; standard mutation; the version as described"""
import pickle,json,os,random,statistics as st,collections,sys
import explore2 as X
from cmpw2 import ci
from rcsw import minimal
from comb import greedy
P=X.P; T3,V2=X.T3,X.V2
def cls(n):
    f=f'rcsc/{n}.pkl'
    if not os.path.exists(f): return None
    w=pickle.load(open(f,'rb')); RA=set(P[n]['RA']); return [q[3]&RA for q in w['F'] if q[3] and q[3]&RA]
def spec(n):
    f=f'ress/spec/{n}.pkl'; return pickle.load(open(f,'rb')) if os.path.exists(f) else None
DEV={'authlib_867e3f87b0','restrictedpython_3b47440070','pyjwt_801cd12852','pyjwt_e6f4840100'}
def run(Ms,skip=()):
    F=[]
    for n,E in X.keep(Ms).items():
        if n in skip: continue
        for M in Ms:
            e=[x for x in E if x['M']==M]
            if not e: continue
            p=P[n]; c=cls(n); sp=spec(n); RA=p['RA']; s=collections.defaultdict(list); z2=collections.defaultdict(list); hit=lambda b:st.mean(bool(x['hits']&set(b)) for x in e)
            for z in range(50):
                r=random.Random(z); S={'RCS-W':X.order(p,r,''),'ways':greedy(p['Pt'],RA,r),'weaker only':greedy(minimal(p['V']),RA,r) or [r.choice(RA)]}; k=len(S['RCS-W']); S['ways, filled']=X.fill(p,r,S['ways'],k); S['weaker only, filled']=X.fill(p,r,S['weaker only'],k); S['comb, filled']=X.fill(p,r,X.comb(p,r),k); S['random']=X.fill(p,r,[],k)
                if c is not None: S['mutation']=greedy(minimal(c),RA,r) or [r.choice(RA)]; S['mutation, same size']=X.fill(p,r,S['mutation'],k); S['mutation+ways']=greedy(minimal(c+p['Pt']),RA,r); U=minimal(c+p['V']+p['Pt']); S['all versions']=greedy(U,RA,r); kk=len(S['all versions']); S['RCS-W, size all']=X.fill(p,r,S['RCS-W'],kk); S['mutation, size all']=X.fill(p,r,S['mutation'],kk); S['comb, size all']=X.fill(p,r,X.comb(p,r),kk)
                if sp and sp['rcsw']: S['RCS-W as described']=sp['rcsw']['T']; S['RCS as described']=sp['rcs']['T']; S['comb, size as described']=X.fill(p,r,X.comb(p,r),len(sp['rcsw']['T']))
                for a,b in S.items(): s[a].append(hit(b)); z2[a].append(len(b))
            F.append(dict(project=n.rsplit('_',1)[0],fix=n,**{a:st.mean(v) for a,v in s.items()},**{'n '+a:st.mean(v) for a,v in z2.items()}))
    return F
if __name__=='__main__':
    for t,M,sk in(('main, 3 models',T3,()),('main, 3 models, no dev fixes',T3,DEV),('main gpt-oss',V2[:1],()),('main all 4, no dev',V2,DEV),('first 3 models',X.MS[1:],())):
        F=run(M,sk); K=[k for k in F[0] if k not in('project','fix') and not k.startswith('n ')]; print('\n##',t,len(F))
        for k in K:
            G=[f for f in F if k in f]
            if G: print('  ',k.ljust(26),len(G),round(st.mean(f[k] for f in G),3),'tests',round(st.mean(f['n '+k] for f in G),1))
        G=[f for f in F if 'mutation' in f]
        if G: print('   RCS-W - mutation same size',ci(G,'RCS-W','mutation, same size',3000),'| mutation+ways vs RCS-W',ci(G,'RCS-W','mutation+ways',3000))
        if G: print('   all versions - comb',ci(G,'all versions','comb, size all',3000),'| all - RCS-W same size',ci(G,'all versions','RCS-W, size all',3000))
        G=[f for f in F if 'RCS-W as described' in f]
        if G: print('   described - comb',ci(G,'RCS-W as described','comb, size as described',3000))
        print('   RCS-W - weaker only filled',ci(F,'RCS-W','weaker only, filled',3000))
