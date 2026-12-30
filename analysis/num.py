import csv,json,collections,statistics as st,random,glob,os
os.chdir('/home/claude/p5'); F=list(csv.DictReader(open('final_per_fix.csv'))); f=float
K={r['item']:r for r in csv.DictReader(open('rating_key.csv'))}; A={r['item']:r for r in csv.DictReader(open('/home/claude/blind/ratings.csv'))}; C=collections.Counter()
for i in K:
    if K[i]['what the tool found']=='way back' and A[i]['rating']=='yes': C[K[i]['fix']]+=1
def boot(G,k,n=10000):
    r=random.Random(1); P=collections.defaultdict(list)
    for x in G: P[x['project']].append(k(x))
    q=list(P); v=[]
    for _ in range(n): z=[y for p in r.choices(q,k=len(q)) for y in P[p]]; v.append(sum(z)/len(z))
    v.sort(); return f"[{v[int(.025*n)]:.3f},{v[int(.975*n)]:.3f}]"
W=lambda r:json.loads(r['ways_back']); M=[r for r in F if len(W(r))>1]
S={'one':'one_mean','rand':'random_same_size','cov':'coverage_mean','single':'one_part_removal','rcs':'rcs','pool':'whole_pool'}
def show(t,G):
    print(f"\n## {t} n={len(G)} projects={len({r['project'] for r in G})} ways={sum(len(W(r)) for r in G)}")
    for a,k in S.items(): print(' ',a,f"{st.mean(f(r[k]) for r in G):.4f}",boot(G,lambda r:f(r[k])),'median',round(st.median(f(r[k]) for r in G),3),'<1:',sum(f(r[k])<.9995 for r in G),'min',round(min(f(r[k]) for r in G),2))
    for a,k in (('cov','coverage_mean'),('single','one_part_removal'),('rand','random_same_size'),('one','one_mean')):
        d=[f(r['rcs'])-f(r[k]) for r in G]; print('  rcs-',a,f"{st.mean(d):.4f}",boot(G,lambda r:f(r['rcs'])-f(r[k])),'b/e/w',sum(z>5e-4 for z in d),sum(abs(z)<=5e-4 for z in d),sum(z<-5e-4 for z in d))
    b=[max(f(r['coverage_mean']),f(r['one_part_removal'])) for r in G]; print('  best of cov/single',round(st.mean(b),4),'rcs better',sum(f(r['rcs'])>x+5e-4 for r,x in zip(G,b)),'worse',sum(f(r['rcs'])<x-5e-4 for r,x in zip(G,b)))
    print('  sizes cov',round(st.mean(f(r['coverage_size']) for r in G),2),'single',round(st.mean(f(r['one_part_removal_size']) for r in G),2),'rcs',round(st.mean(f(r['rcs_size']) for r in G),2),'states med',st.median(int(r['states_run']) for r in G),'max',max(int(r['states_run']) for r in G),'parts med',st.median(int(r['parts']) for r in G),max(int(r['parts']) for r in G))
show('ALL',F); show('ONE WAY',[r for r in F if len(W(r))==1]); show('SEVERAL',M); show('SEV no D',[r for r in M if r['source']!='D']); show('SEV D',[r for r in M if r['source']=='D']); show('SEV no dev',[r for r in M if r['development']!='True'])
show('CONFIRMED>=2',[r for r in M if C[r['fix']]>=2]); show('CONF no D',[r for r in M if C[r['fix']]>=2 and r['source']!='D'])
show('multi part way',[r for r in F if any(len(m)>1 for m in W(r))])
print(collections.Counter(r['source'] for r in F),collections.Counter(r['source'] for r in M)); print('nonD share',sum(r['source']!='D' for r in M),'/',sum(r['source']!='D' for r in F)); print('every single test incomplete',sum(int(r['one_below_1'])==int(r['f2p_tests']) for r in M)); print('several-way fix one test min',min((f(r['one_mean']),r['cve']) for r in M))
s=[]
for d in('rcs_llm','rcs_known','rcs_new','rcs_fresh','rcs_fresh2','rcs_r2','rcs_r3','rcs_t'):
    for p in glob.glob(d+'/*.json'):
        if os.path.getsize(p):
            x=json.load(open(p))
            if x['status']=='ok' and x.get('seconds'): s.append(x['seconds'])
print('seconds',len(s),st.median(s) if s else None,sorted(s)[-3:] if s else None)
T=list(csv.DictReader(open('final_tried.csv'))); c=collections.Counter()
for r in T:
    v=json.loads(r['status by source']); c['ok' if 'ok' in v.values() else list(v.values())[-1][:45]]+=1
print(len(T),c)
