"""adaptive stopping: with i ways back known, stop after c_i=ceil(ln((i+1)(i+2)/delta)/eps) clean orders. Claim: P(stop with silent-entry probability > eps) <= delta, without knowing M"""
import random,math,itertools
def run(k,M,tests,eps,delta,r):
    K=[];T=set();clean=0;n=0
    rel=lambda S:any(m<=S for m in M); caught=lambda S:any(any(M[j]<=S for j in t) for t in T)
    while True:
        i=len(K); c=math.ceil(math.log((i+1)*(i+2)/delta)/eps)
        if clean>=c: break
        o=list(range(k)); r.shuffle(o); S=set(); n+=1
        for x in o:
            S.add(x)
            if rel(S): break
        if caught(S): clean+=1; continue
        for x in list(S):
            if rel(S-{x}): S=S-{x}
        K.append(frozenset(S)); clean=0; T=set(); need=set(K)
        while need:
            b=max(tests,key=lambda t:sum(any(M[j]<=q for j in t) for q in need)); T.add(b); need={q for q in need if not any(M[j]<=q for j in b)}
    return T,n,len(K)
def silent(k,M,T,r,N=3000):
    s=0
    for _ in range(N):
        o=list(range(k)); r.shuffle(o); S=set()
        for x in o:
            S.add(x)
            if any(m<=S for m in M): break
        s+=not any(any(M[j]<=S for j in t) for t in T)
    return s/N
r=random.Random(5); eps,delta=.1,.1; bad=tot=0; worst=0; orders=[]; over=0
for sysn in range(150):
    k=r.randint(3,9); M=[]
    while len(M)<r.randint(2,6):
        c=frozenset(r.sample(range(k),r.randint(1,min(3,k-1))))
        if not any(m<=c or c<=m for m in M): M.append(c)
        elif r.random()<.05: break
    if len(M)<2: continue
    tests=[frozenset([j]) for j in range(len(M))]+[frozenset(r.sample(range(len(M)),2)) for _ in range(2)]; b=0
    for _ in range(40):
        T,n,kn=run(k,M,tests,eps,delta,r); orders.append(n); over+=kn>len(M); p=0 if all(any(j in t for t in T) for j in range(len(M))) else silent(k,M,T,r,1500); b+=p>eps; tot+=1
    bad+=b; worst=max(worst,b/40)
print('runs',tot,'stopped with silent > eps:',bad,round(bad/tot,4),'worst system',worst,'claim <=',delta,'| known > M',over,'| orders median',sorted(orders)[len(orders)//2])
print('c_i for eps=delta=.05,.1:',[[math.ceil(math.log((i+1)*(i+2)/d)/d) for i in range(5)] for d in(.05,.1)])
