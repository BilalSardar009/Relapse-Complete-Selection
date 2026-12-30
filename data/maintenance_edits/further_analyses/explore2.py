import pickle,json,os,random,statistics as st,collections
from explore import load,ALL,MS; from cmpw2 import FOLD
from rcsw import minimal; import sys; sys.path.insert(0,'/home/claude/p5'); from comb import greedy
from scipy.stats import spearmanr
D=load(); P={}
for n,E in D.items():
    x=pickle.load(open(next(f'ress/{FOLD[e["M"]]}/{n}.pkl' for e in E),'rb')); w=pickle.load(open(f'rcsw/{n}.pkl','rb')); RA=x['RA']; P[n]=dict(RA=sorted(RA),V=[f[3]&RA for f in w['F'] if f[3] and f[3]&RA],Pt=[x['H'][m]&RA for m in x['Min']],S=[x['H'][frozenset([i])]&RA for i in range(x['k']) if x['H'].get(frozenset([i])) and x['H'][frozenset([i])]&RA],cov=x['cov'],EB=x['EB'],H=x['H'],states=[h&RA for h in x['H'].values() if h&RA])
def keep(Ms): return {n:[e for e in E if e['M'] in Ms and e['kind'] in('clear','small','prompt')] for n,E in D.items()}
def corr(Ms,B=3000):
    K=keep(Ms); T=[]
    for n,E in K.items():
        p=P[n]
        if not E or not p['V']: continue
        T.append((n.rsplit('_',1)[0],st.mean(len(v)/len(p['RA']) for v in p['V']),st.mean(len(e['hits']&set(p['RA']))/len(p['RA']) for e in E),st.mean(len(p['H'][e]&set(p['RA']))/len(p['RA']) for e in p['EB'])))
    f=lambda L:(spearmanr([t[1] for t in L],[t[2] for t in L]).statistic,spearmanr([t[3] for t in L],[t[2] for t in L]).statistic); g=collections.defaultdict(list); [g[t[0]].append(t) for t in T]; r=random.Random(1); q=list(g); O=[f([t for z in r.choices(q,k=len(q)) for t in g[z]]) for _ in range(B)]; ci=lambda i:[round(sorted(o[i] for o in O if o[i]==o[i])[int(z*B*.99)],2) for z in(.025,.975)]
    return len(T),'weaker share',round(f(T)[0],2),ci(0),'REC1',round(f(T)[1],2),ci(1)
V2=[m+'-v2' for m in MS]; T3=['qwen38-27b-v2','dsv4-flash-v2','glm53-flash-v2']
if __name__=='__main__':
  for t,M in(('both runs',ALL),('main run',V2),('main run, 3 models',T3),('main, gpt-oss',V2[:1]),('first run',MS)): print(t,corr(M))
# selections
def order(p,r,how):
    RA=p['RA']; allv=p['V']+p['Pt']; mn=minimal(p['Pt']+p['V']); cnt={j:sum(j in v for v in allv) for j in RA}; T=[]; left=list(mn)
    if how=='keep': 
        T=greedy(p['Pt'],RA,r); left=[s for s in mn if not s&set(T)]
    while left:
        c={j:sum(j in s for s in left) for j in RA}; m=max(c.values()); C=[j for j in RA if c[j]==m]
        if how in('tie','fold'): q=(min if how=='x' else max)(cnt[j] for j in C); C=[j for j in C if cnt[j]==q]
        b=r.choice(C); T.append(b); left=[s for s in left if b not in s]
    return T
def extend(p,r,T,q):
    T=list(T); RA=p['RA']; allv=p['V']+p['Pt']; k=[0]*len(allv)
    for t in T:
        for i,v in enumerate(allv): k[i]+=t in v
    while len(T)<min(q,len(RA)):                       # cover every version once more, the least covered first
        w={j:sum(2.0**-k[i] for i,v in enumerate(allv) if j in v) for j in RA if j not in T}; m=max(w.values()); b=r.choice([j for j in w if w[j]>=m-1e-9]); T.append(b)
        for i,v in enumerate(allv): k[i]+=b in v
    return T
def comb(p,r):
    rm=greedy(p['S'],p['RA'],r) or [r.choice(p['RA'])]; cv=[]; got=set(); cov=p['cov']
    while cov:
        z=sorted(cov); r.shuffle(z); b=max(z,key=lambda j:len(cov[j]-got))
        if not cov[b]-got: break
        cv.append(b); got|=cov[b]
    return list(dict.fromkeys(rm+cv))
def fill(p,r,T,q): rest=[j for j in p['RA'] if j not in T]; r.shuffle(rest); return (list(T)+rest)[:q]
def ev(Ms,q):
    A=collections.defaultdict(list); K=keep(Ms)
    for n,E in K.items():
        for M in Ms:
            e=[x for x in E if x['M']==M]
            if not e: continue
            p=P[n]; s=collections.defaultdict(list)
            for z in range(60):
                r=random.Random(z); T0=order(p,r,''); T1=order(p,r,'tie'); T2=order(p,r,'keep'); C=comb(p,r); k=q or len(T0); sel=dict(rcsw=fill(p,r,T0,k),rcsw_tie=fill(p,r,T1,k),keep=T2 if not q else fill(p,r,T2,k),ext=extend(p,r,T0,k),ext_tie=extend(p,r,T1,k),comb=fill(p,r,C,k),rand=fill(p,r,[],k))
                for a,b in sel.items(): s[a].append(st.mean(bool(x['hits']&set(b)) for x in e))
            for a in s: A[a].append(st.mean(s[a]))
    return len(A['rand']),{a:round(st.mean(v),3) for a,v in A.items()}
if __name__=='__main__':
  for t,M in(('main run 3 models',T3),('main gpt-oss',V2[:1]),('first 3 models',MS[1:]),('first gpt-oss',MS[:1])):
      for q in(0,5,10,20,40): print(t,'q',q or 'own',*ev(M,q))
