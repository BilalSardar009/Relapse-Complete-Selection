"""descriptive additions of 30 Dec: losses per task, partial return, fixes hit, transfer condition on the new data"""
import json,pickle,glob,os,collections,random,statistics as st,sys,io,contextlib
sys.argv=['x']
src=open('total6.py').read().replace("json.dump(D,open('total6.json','w'),indent=1)",''); g={}
with contextlib.redirect_stdout(io.StringIO()): exec(src,g)
R6=g['R']; real=g['real']; A=g['A']; B=g['B']
s3=open('total3.py').read().split('for M in sys.argv[1:]:')[0]; h={}; exec(s3,h)
M4=['gptoss-120b-v2','qwen38-27b-v2','dsv4-flash-v2','glm53-flash-v2']; out={}; per=collections.defaultdict(lambda:[0,0,0]); FX=collections.defaultdict(set); ALL=[]
for M in M4:
    R,_=h['rows'](M)
    for r in R:
        if r['status'] in('ran','unchanged'): l=r['lost'] and r['kind']!='false'; ALL.append((r['project'],r['task'],l,r['status']=='ran')); 
        if r['lost'] and r['kind']!='false': FX['main'].add(r['fix'])
for r in R6:
    if r['m'] in A and r['st'] in('ran','unchanged'): ALL.append((r['n'].rsplit('_',1)[0],r['t'],real(r),r['st']=='ran'))
    if real(r): FX['new' if r['m'] in A else 'chains'].add(r['n'])
for p,t,l,c in ALL: per[t][0]+=l; per[t][1]+=1; per[t][2]+=c
print({t:(v,round(100*v[0]/v[1],2)) for t,v in per.items()},len(ALL),sum(a[2] for a in ALL))
def ci(f,B_=5000):
    G=collections.defaultdict(list); [G[a[0]].append(a) for a in ALL]; K=list(G); r=random.Random(1); o=[]
    for _ in range(B_):
        L=[a for k in r.choices(K,k=len(K)) for a in G[k]]; o.append(f(L))
    o.sort(); return o[int(.025*B_)],o[int(.975*B_)]
rate=lambda L,T:100*sum(a[2] for a in L if a[1] in T)/max(1,sum(a[1] in T for a in L))
for t in per: print(t,[round(x,2) for x in ci(lambda L:rate(L,[t]),1500)])
S=('simplify','speed'); O=('modernise','rewrite'); print('simplify+speed',rate(ALL,S),'other',rate(ALL,O),'diff ci',[round(x,2) for x in ci(lambda L:rate(L,S)-rate(L,O),2000)])
print({k:len(v) for k,v in FX.items()},'any',len(set().union(*FX.values())),'single edits',len(FX['main']|FX['new']),'projects any',len({n.rsplit('_',1)[0] for n in set().union(*FX.values())}))
# partial return: share of held-out inputs that get through again
Q=collections.defaultdict(list)
for M in M4+A+B:
    for f in glob.glob(f'res/{M}/*.pkl'):
        n=os.path.basename(f)[:-4]; r=pickle.load(open(f,'rb')); 
        for x in r['edits']:
            if 'same_as' in x or not x.get('hits'): continue
            hh=x['hits']&r['FB']
            if not hh: continue
            if M in M4:
                k=[q for q in h['rows'].__globals__['json'].load(open(f'class_{M}.json')).items()]; C=dict(k); key=f"{n}|{x['task']}|{x['seed']}"; bad=n in C.get('false',[]) or key in C.get('false',[])
            else:
                rr=[y for y in R6 if y['m']==M and y['n']==n and y['t']==x['task'] and y['s']==x['seed']]; bad=not real(rr[0])
            if not bad: Q['main' if M in M4 else 'new' if M in A else 'chains'].append((len(hh)/len(r['FB']),n))
for k,v in Q.items(): z=[a for a,_ in v]; print(k,'different lost edits/states with recorded inputs',len(z),'partial',sum(a<1 for a in z),'median share',round(st.median(z),2),'below half',sum(a<.5 for a in z))
z=[a for v in Q.values() for a,_ in v]; print('all',len(z),sum(a<1 for a in z))
import cmp6 as C6
for t,Ms in(('new',A),('chains',B)):
    c=[0]*5; names=[]
    for (m,n),L in sorted(C6.E.items()):
        if m not in Ms or not C6.P[n]: continue
        p=C6.P[n]; RA=set(p['RA']); dev=n in C6.DEV
        ex=[x for a,x in p['ae']]
        for hh,k in L:
            if dev: continue
            w=any(d<=hh for d in p['V']+p['Pt']); u=any(d<=hh for d in p['Pt']); l=w or any(d<=hh for d in ex); mu=p['mut'] is not None and any(d<=hh for d in p['mut']); c[0]+=1; c[1]+=w; c[2]+=u; c[3]+=l; c[4]+=mu; names+=[(m,n)]*(not w)
    print(t,'edits',c[0],'condition RCS-W',c[1],'ways back only',c[2],'learned',c[3],'mutation',c[4]); print('   fails',collections.Counter(n for _,n in names))
A_=json.load(open('proj6_A.json')); print('project tests missed',[(o['model'],o['fix'],o['k'],o['miss'],o['missclear'],o['rcsw'],o['comb']) for o in A_ if o['miss']])
from scipy.stats import spearmanr
T=[]
for n,p in C6.P.items():                 # same as corr() in cmp6.py, new models and chains, without the development fixes
    L=[hh for m in A+B for hh,c in C6.E.get((m,n),[])]
    if not L or not p or not p['V'] or n in C6.DEV: continue
    RA=set(p['RA']); T.append((n,st.mean(len(v)/len(RA) for v in p['V']),st.mean(len(hh&RA)/len(RA) for hh in L),st.mean(len(p['H'][e]&RA)/len(RA) for e in p['EB'])))
print(len(T),spearmanr([t[1] for t in T],[t[2] for t in T]).statistic,spearmanr([t[3] for t in T],[t[2] for t in T]).statistic)
json.dump(dict(task=per,task_ci={t:ci(lambda L:rate(L,[t]),5000) for t in per},gap=[rate(ALL,S)-rate(ALL,O),ci(lambda L:rate(L,S)-rate(L,O),5000)],fixes={k:len(v) for k,v in FX.items()},any=len(set().union(*FX.values())),any_single=len(FX['main']|FX['new']),any_projects=len({n.rsplit('_',1)[0] for n in set().union(*FX.values())}),partial=dict(states=len(z),partial=sum(a<1 for a in z),by={k:[len(v),sum(a<1 for a,_ in v)] for k,v in Q.items()}),points=T),open('extra7.json','w'),indent=1)
