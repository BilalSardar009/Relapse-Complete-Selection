"""all results, one row per fix. Sources: A earlier pilot (recorded inputs), B relaxed recorder, C whole tests: shipped tests and variants, D whole tests with a set written from the advisory"""
import json,glob,os,csv,collections,statistics as st,random
DEV={'801cd12852','e6f4840100','3b47440070','867e3f87b0'}; DIR=[('rcs_llm','D'),('rcs_known','A'),('rcs_new','A'),('rcs_fresh','A'),('rcs_fresh2','A'),('rcs_r2','B'),('rcs_r3','B'),('rcs_t','C')]
X={}; tried=collections.defaultdict(dict)
for d,s in DIR:
    for f in glob.glob(f'{d}/*.json'):
        if not os.path.getsize(f): continue
        x=json.load(open(f)); k=(x['project'],x.get('fix','')[:10] or os.path.basename(f)); tried[k][s]=x['status']
        if x['status']=='ok' and k not in X: x['source']=s; X[k]=x
O=list(X.values()); M=[x for x in O if len(x['minimal'])>1]; print('fixes tried',len(tried),'usable',len(O),'projects',len({x['project'] for x in O}),'several ways',len(M),'projects',len({x['project'] for x in M}),collections.Counter(x['source'] for x in O),collections.Counter(x['source'] for x in M))
eps=.0005
def boot(G,f,n=4000):
    r=random.Random(1); P=collections.defaultdict(list)
    for x in G: P[x['project']].append(f(x))
    k=list(P); v=[]
    for _ in range(n): z=[y for p in r.choices(k,k=len(k)) for y in P[p]]; v.append(sum(z)/len(z))
    v.sort(); return round(v[int(.025*n)],2),round(v[int(.975*n)],2)
def show(t,G):
    if not G: return
    C=[x for x in G if x['cov_mean'] is not None]; f=lambda k,H=G:round(st.mean(x[k] for x in H),3)
    print(f"\n{t}: {len(G)} fixes, {len({x['project'] for x in G})} projects\n  one F2P {f('one_mean')} {boot(G,lambda x:x['one_mean'])} incomplete for every test {sum(x['one_below']==x['f2p'] for x in G)}, for some {sum(x['one_below']>0 for x in G)}\n  random same size {f('rnd_same')} {boot(G,lambda x:x['rnd_same'])}\n  coverage {f('cov_mean',C)} {boot(C,lambda x:x['cov_mean'])} n={len(C)} incomplete sets in {sum(x['cov_below']>0 for x in C)}, always incomplete {sum(x['cov_below']==100 for x in C)}, size {f('cov_size',C)}\n  RCS {f('rcs')} {boot(G,lambda x:x['rcs'])} incomplete {sum(x['rcs']<1-eps for x in G)}, size {f('rcs_size')} | whole pool {f('pool')} below 1 in {sum(x['pool']<1-eps for x in G)}")
    d=[x['rcs']-x['cov_mean'] for x in C]; print('  RCS against coverage: better',sum(z>eps for z in d),'equal',sum(abs(z)<=eps for z in d),'worse',sum(z<-eps for z in d),'mean difference',round(st.mean(d),3),boot(C,lambda x:x['rcs']-x['cov_mean']),'| states run median',st.median(x['rcs_runs'] for x in G),'max',max(x['rcs_runs'] for x in G))
    print('  worse cases',[(x['project'],x['cve'][:15],round(x['rcs'],2),round(x['cov_mean'],2)) for x,z in zip(C,d) if z<-eps])
show('all',O); show('one way back',[x for x in O if len(x['minimal'])==1]); show('SEVERAL WAYS BACK',M); show('several, without the 4 development fixes',[x for x in M if x['fix'][:10] not in DEV]); show('several, automatic (A+B+C)',[x for x in M if x['source']!='D']); show('several, written from the advisory (D)',[x for x in M if x['source']=='D']); show('several, pool complete',[x for x in M if x['pool']>=1-eps])
for x in sorted(M,key=lambda x:(x['source'],x['project'])): print(x['source'],x['project'],x['cve'].split('+')[0],'k',x['k'],'ways',len(x['minimal']),'one',round(x['one_mean'],2),f"{x['one_below']}/{x['f2p']}",'random',round(x['rnd_same'],2),'cov',x['cov_mean'] and round(x['cov_mean'],2),'RCS',round(x['rcs'],2),'n',x['rcs_size'],'pool',round(x['pool'],2))
print(collections.Counter(max(v.values(),key=lambda s:s=='ok')[:40] for v in tried.values()).most_common(12))
w=csv.writer(open('final_per_fix.csv','w')); w.writerow('source project cve fix parts ways_back f2p_tests heldout_tests orders one_mean one_worst one_below_1 random_same_size coverage_mean coverage_worst coverage_sets_below_1_of_100 coverage_size rcs rcs_size states_run whole_pool development'.split())
for x in O: w.writerow([x['source'],x['project'],x['cve'],x['fix'][:10],x['k'],json.dumps(x['minimal']),x['f2p'],x['f2p_held'],x['orders'],x['one_mean'],x['one_min'],x['one_below'],x['rnd_same'],x['cov_mean'],x['cov_min'],x['cov_below'],x['cov_size'],x['rcs'],x['rcs_size'],x['rcs_runs'],x['pool'],x['fix'][:10] in DEV])
w=csv.writer(open('final_tried.csv','w')); w.writerow(['project','fix','status by source']); [w.writerow([*k,json.dumps(v)]) for k,v in sorted(tried.items())]
