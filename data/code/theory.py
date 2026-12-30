from core import *
import numpy as np, random
from math import lgamma,exp,comb,log
def B(a,b): return lgamma(a)+lgamma(b)-lgamma(a+b)
H=json.load(open('/home/claude/p4/hist.json'))
def fit(month):
    D=[(r['k'],r['k']-sum(p)) for r in H for m,p in r['pts'] if m==month]
    def nll(a,b): return -sum(log(comb(k,j))+B(a+j,b+k-j)-B(a,b) for k,j in D)
    g=[10**x for x in np.linspace(-2,1.5,60)]; best=min((nll(a,b),a,b) for a in g for b in g)
    p=sum(j for k,j in D)/sum(k for k,_ in D); ind=-sum(log(comb(k,j))+(j*log(p) if j else 0)+((k-j)*log(1-p) if k-j else 0) for k,j in D)
    return best,ind,len(D),p
def ret_rule(R,ST):
    """a new helper that returned a value must still return it"""
    st=ST[R['fix']]; A=T.atoms(st['olds'],st['news']); return {i for i,a in enumerate(A) if a['kind']=='Return'}
def weights(k,V,a,b): return {s:exp(B(a+len(s),b+k-len(s))-B(a,b)) for s in V if s}
def cov(sig,tau,w):
    d=sum(w[s] for s in w if sig[s]); return sum(w[s] for s in w if sig[s] and tau[s])/d if d else None
def certify(sig,tau,w,policy='gain',rng=None,eps=0):
    """anytime bounds from monotonicity; tests are run only where a relapse is possible. returns runs(replay),runs(tests),trace"""
    V=[s for s in w]; F={s:frozenset(s) for s in V}; S0={};T0={}; tr=[]; nr=nt=0
    up={s:[u for u in V if F[s]<=F[u]] for s in V}; dn={s:[u for u in V if F[u]<=F[s]] for s in V}
    def setv(D,s,v):
        for u in (up[s] if v else dn[s]): D.setdefault(u,v)
    def bounds():
        a=b=us=uc=0
        for s in V:
            x,y=S0.get(s),T0.get(s)
            if x==0: continue
            if x==1 and y==1: a+=w[s]
            elif x==1 and y==0: b+=w[s]
            else:
                if y!=1: us+=w[s]
                if y!=0: uc+=w[s]
        L=a/(a+b+us) if a+b+us else 0; U=(a+uc)/(a+b+uc) if a+b+uc else (1 if not b else 0); return L,U
    while True:
        L,U=bounds(); tr.append((nr,nt,L,U))
        if U-L<=eps+1e-12: break
        cand=[]
        for s in V:
            if s not in S0: cand.append(('s',s))
            elif S0[s]==1 and s not in T0: cand.append(('t',s))
        if not cand: break
        if policy=='random': c=rng.choice(cand)
        else:
            def g(c):
                D=S0 if c[0]=='s' else T0; s=c[1]; x=sum(w[u] for u in up[s] if u not in D and S0.get(u)!=0); y=sum(w[u] for u in dn[s] if u not in D and S0.get(u)!=0); return min(x,y)+.01*max(x,y)
            c=max(cand,key=lambda c:(g(c),c[0]=='s',c[1]))
        if c[0]=='s': nr+=1; setv(S0,c[1],sig[c[1]])
        else: nt+=1; setv(T0,c[1],tau[c[1]])
    return nr,nt,tr
if __name__=='__main__':
    for m in(3,6,12,24): (n,a,b),ind,N,p=fit(m); print(f'{m} months: N={N} mean loss {p:.2f} beta-binomial a={a:.2f} b={b:.2f} nll {n:.1f} vs independent {ind:.1f}')
    (_,a,b),_,_,_=fit(12); ST=states(); tot=collections.Counter(); rows=[]
    for R in load():
        rr=ret_rule(R,ST); V=[s for s in R['sig'] if s and not (set(s)&rr and R['k']>1)]; sig={s:R['sig'][s] for s in V}; tau={s:R['tau'][s] for s in V}
        n1,v1,_=viol(sig); n2,v2,b2=viol(tau); tot.update(ns=n1,vs=v1,nt=n2,vt=v2)
        w=weights(R['k'],V,a,b); c=cov(sig,tau,w); mins=[s for s in V if sig[s] and not any(sig[u] for u in V if set(u)<set(s))]; miss=[s for s in mins if not tau[s]]
        full=tuple(range(R['k'])); one=[s for s in V if len(s)==1]; m1=sum(tau[s] for s in one)/len(one) if one else None; ro=[s for s in one if sig[s]]; r1=(sum(tau[s] for s in ro),len(ro))
        nr,nt,tr=certify(sig,tau,w); rnd=[certify(sig,tau,w,'random',random.Random(i)) for i in range(20)]; L,U=tr[-1][2:]
        assert c is None or abs(c-L)<1e-6 or v1 or v2,(c,L,U)
        rows.append(dict(c=c,L=L,U=U,k=R['k'],V=len(V),nr=nr,nt=nt,rnd=np.mean([x[1] for x in rnd]),m1=m1,full=R['tau'].get(full)))
        print(f"{R['project']:19}{R['cve'][:16]:17}k={R['k']} valid={len(V):3} c={c:.3f} [{L:.3f},{U:.3f}] full={R['tau'].get(full)} single-part score={m1 if m1 is None else round(m1,2)} single relapse {r1} min={len(mins)} missed={miss} | runs: replays {nr}, test suites {nt} (random {rows[-1]['rnd']:.1f}, exhaustive {len(V)}) viol {v1}/{n1} {v2}/{n2}")
    print(dict(tot)); print('test-suite runs',sum(r['nt'] for r in rows),'of',sum(r['V'] for r in rows),'random',round(sum(r['rnd'] for r in rows),1),'replays',sum(r['nr'] for r in rows))
