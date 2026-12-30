import csv,json,pickle,random,itertools,collections,statistics as st,os
from comb import greedy
RD=lambda d:{r['item'].strip():r['rating'].strip() for r in csv.DictReader(open(f'/home/claude/blind2/{d}/ratings.csv'))}
A,B=RD('a'),RD('b'); K={r['item']:r for r in csv.DictReader(open('rating_key.csv'))}; T=json.load(open('rate.json')); it={i['id']:i for i in T['items']}; F={f['id']:f for f in T['fixes']}
assert set(A)==set(B)==set(K)
def kappa(a,b):
    n=len(a); po=sum(x==y for x,y in zip(a,b))/n; c=set(a)|set(b); pe=sum(a.count(z)*b.count(z) for z in c)/n/n; return round(po,3),round((po-pe)/(1-pe),3)
ids=sorted(K); h=lambda x:x in('yes','other'); print('5 classes',kappa([A[i] for i in ids],[B[i] for i in ids]),'harm yes/no',kappa([h(A[i]) for i in ids],[h(B[i]) for i in ids]),'strict yes',kappa([A[i]=='yes' for i in ids],[B[i]=='yes' for i in ids]))
way=[i for i in ids if it[i]['kind']=='way']; ctl=[i for i in ids if it[i]['kind']!='way']
for n,S in(('ways',way),('no relapse seen',ctl)): print(n,len(S),'both harm',sum(h(A[i]) and h(B[i]) for i in S),'both strict yes',sum(A[i]==B[i]=='yes' for i in S),'neither',sum(not h(A[i]) and not h(B[i]) for i in S),'split',sum(h(A[i])!=h(B[i]) for i in S)); print(collections.Counter((A[i],B[i]) for i in S))
def boot(G,n=10000):
    r=random.Random(1); P=collections.defaultdict(list)
    for p,v in G: P[p].append(v)
    q=list(P); o=[]
    for _ in range(n): z=[y for p in r.choices(q,k=len(q)) for y in P[p]]; o.append(sum(z)/len(z))
    o.sort(); return [round(o[int(.025*n)],2),round(o[int(.975*n)],2)]
def run(rule,name,least=2):
    OK=collections.defaultdict(list)
    for i in way:
        if rule(i): OK[it[i]['fix']].append(frozenset(q-1 for q in it[i]['parts']))
    n2=[f for f in OK if len(OK[f])>=least]; res=[]
    for f in n2:
        p=f"fullrec/{F[f]['project']}_{F[f]['fix']}.pkl"
        if not os.path.exists(p): continue
        x=pickle.load(open(p,'rb')); H,RA,cov,k=x['H'],x['RA'],x['cov'],x['k']; W=OK[f]; r=random.Random(F[f]['fix']+'c'); O=list(itertools.permutations(range(k))) if k<=6 else [r.sample(range(k),k) for _ in range(300)]; E=[]
        for o in O:
            s=set()
            for a in o:
                s.add(a)
                if any(w<=s for w in W): break
            s=frozenset(s); E.append(frozenset().union(*[H[u] for u in H if u<=s]))       # tests known to fail in the entry
        g=lambda t:sum(bool(e&set(t)) for e in E)/len(E); S1=[H[frozenset([i])]&RA for i in range(k) if H.get(frozenset([i]))]; S1=[s for s in S1 if s]; R=collections.defaultdict(list)
        for q in range(60):
            r=random.Random(q); rm=greedy(S1,sorted(RA),r) or [r.choice(sorted(RA))]; cv=[]
            if cov:
                got=set()
                while True:
                    z=sorted(cov); r.shuffle(z); b=max(z,key=lambda j:len(cov[j]-got))
                    if not cov[b]-got: break
                    cv.append(b); got|=cov[b]
            R['one'].append(g([r.choice(sorted(RA))])); R['cov'].append(g(cv or rm[:1])); R['single'].append(g(rm)); R['both'].append(g(set(cv)|set(rm))); R['rand'].append(g(r.sample(sorted(RA),min(len(x['T']),len(RA)))))
        R['one']=[g([j]) for j in RA]; res.append((F[f]['project'],{**{a:st.mean(v) for a,v in R.items()},'rcs':g(x['T']),'pool':g(RA)}))
    print(f"\n{name}: confirmed ways {sum(map(len,OK.values()))}, fixes with >={least}: {len(n2)}, with a record {len(res)}, projects {len({p for p,_ in res})}")
    for a in('one','rand','cov','single','both','rcs','pool'): G=[(p,v[a]) for p,v in res]; print(' ',a,round(st.mean(v for _,v in G),3),boot(G),'below 1:',sum(v<.9995 for _,v in G))
    G=[(p,v['rcs']-v['cov']) for p,v in res]; print('  rcs-cov',round(st.mean(v for _,v in G),3),boot(G)); G=[(p,v['rcs']-v['single']) for p,v in res]; print('  rcs-single',round(st.mean(v for _,v in G),3),boot(G)); return OK

# (1) held-out judge as in the main table, only fixes with at least two ways back that both raters confirm
P={r['fix']:r for r in csv.DictReader(open('final_per_fix.csv'))}
def sub(rule,name):
    c=collections.Counter(it[i]['fix'] for i in way if rule(i)); G=[P[F[f]['fix']] for f in c if c[f]>=2]; print(f"\n(1) {name}: {len(G)} fixes, {len({g['project'] for g in G})} projects, sources {collections.Counter(g['source'] for g in G)}")
    for a,k in(('one','one_mean'),('rand','random_same_size'),('cov','coverage_mean'),('single','one_part_removal'),('rcs','rcs'),('pool','whole_pool')): print('  ',a,round(st.mean(float(g[k]) for g in G),3),boot([(g['project'],float(g[k])) for g in G]),'below 1:',sum(float(g[k])<.9995 for g in G))
    C={o['name']:o for o in json.load(open('comb.json'))}; Q=[C[f"{g['project']}_{g['fix']}"] for g in G if f"{g['project']}_{g['fix']}" in C]; print('   rerun',len(Q),{a:round(st.mean(q[a] for q in Q),3) for a in('single','cov','both','both_size','both_cut','removal_cut_then_random','rcs','n')})
sub(lambda i:h(A[i]) and h(B[i]),'both raters see harm'); sub(lambda i:A[i]==B[i]=='yes','both raters see the harm named in the advisory')
# (2) truth = every state that both raters call harmful, including states in which the tool saw nothing
allh=[i for i in ids if h(A[i]) and h(B[i])]
def truth(ids_,name):
    OKK=collections.defaultdict(list)
    for i in ids_: OKK[it[i]['fix']].append(frozenset(q-1 for q in it[i]['parts']))
    for f in OKK: OKK[f]=[m for m in OKK[f] if not any(q<m for q in OKK[f])]
    res=[]
    for f in OKK:
        p=f"fullrec/{F[f]['project']}_{F[f]['fix']}.pkl"
        if len(OKK[f])<2 or not os.path.exists(p): continue
        x=pickle.load(open(p,'rb')); H,RA,cov,k,W=x['H'],x['RA'],x['cov'],x['k'],OKK[f]; r=random.Random(F[f]['fix']+'c'); E=[]
        for o in (list(itertools.permutations(range(k))) if k<=6 else [r.sample(range(k),k) for _ in range(300)]):
            s=set()
            for a in o:
                s.add(a)
                if any(w<=s for w in W): break
            s=frozenset(s); E.append(frozenset().union(*[H[u] for u in H if u<=s]))
        g=lambda t:sum(bool(e&set(t)) for e in E)/len(E); S1=[H[frozenset([i])]&RA for i in range(k) if H.get(frozenset([i]))]; S1=[s for s in S1 if s]; R=collections.defaultdict(list)
        for q in range(60):
            r=random.Random(q); rm=greedy(S1,sorted(RA),r) or [r.choice(sorted(RA))]; cv=[]
            if cov:
                got=set()
                while True:
                    z=sorted(cov); r.shuffle(z); b=max(z,key=lambda j:len(cov[j]-got))
                    if not cov[b]-got: break
                    cv.append(b); got|=cov[b]
            R['cov'].append(g(cv or rm[:1])); R['single'].append(g(rm)); R['both'].append(g(set(cv)|set(rm))); R['rand'].append(g(r.sample(sorted(RA),min(len(x['T']),len(RA)))))
        R['one']=[g([j]) for j in RA]; res.append((F[f]['project'],{**{a:st.mean(v) for a,v in R.items()},'rcs':g(x['T']),'pool':g(RA)}))
    print(f"\n(2) {name}: {len(res)} fixes, {len({p for p,_ in res})} projects")
    for a in('one','rand','cov','single','both','rcs','pool'): G=[(p,v[a]) for p,v in res]; print('  ',a,round(st.mean(v for _,v in G),3),boot(G),'below 1:',sum(v<.9995 for _,v in G))
truth(allh,'all states both raters call harmful, with those the tool had missed')
print('missed by the tool',[(i,F[it[i]['fix']]['project'],F[it[i]['fix']]['cve'],A[i]) for i in ctl if h(A[i]) and h(B[i])])
