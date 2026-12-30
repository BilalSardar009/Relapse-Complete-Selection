import sys,os,json,glob,random,collections,statistics as st
sys.path.insert(0,'/home/claude/p5'); os.chdir('/home/claude/p5'); from comb import one
B='/home/claude/p9'; X=[json.load(open(f)) for f in sorted(glob.glob(B+'/out/*.json'))]; print(len(X),'fixes',len({x['project'] for x in X}),'projects'); [print(k,v) for k,v in sorted(collections.Counter((x['group'],x['status']) for x in X).items())]; R=[]
for x in X:
    if x['status']!='ok': continue
    n=f"{x['project']}_{x['fix'][:10]}"; o=one(f'{B}/out/{n}.pkl'); R.append(dict(group=x['group'],project=x['project'],cve=x['cve'],fix=x['fix'][:10],date=x['date'],k=x['k'],minimal=x['minimal'],ways=len(x['minimal']),multi=any(len(m)>1 for m in x['minimal']),f2p=x['f2p'],one=x['one_mean'],rand=o['rand'],cov=o['cov'],cov_ok=x['cov_mean'] is not None,cov_n=x['cov_size'],removal=o['single'],both=o['both'],both_n=o['both_size'],rcs=o['rcs'],rcs_n=o['n'],pool=o['pool'],states=x['rcs_runs']))
def boot(G,n=10000):
    r=random.Random(1); q=collections.defaultdict(list); [q[p].append(v) for p,v in G]; p=list(q); o=sorted(st.mean([y for z in r.choices(p,k=len(p)) for y in q[z]]) for _ in range(n)); return round(o[int(.025*n)],3),round(o[int(.975*n)],3)
def tab(S,t):
    print(f"\n{t}: {len(S)} fixes, {len({r['project'] for r in S})} projects")
    if not S: return
    for a in('one','rand','cov','removal','both','rcs','pool'): print('  ',a.ljust(8),round(st.mean(r[a] for r in S),3),boot([(r['project'],r[a]) for r in S]),'below 1:',sum(r[a]<.9995 for r in S))
    print('   tests: cov',round(st.mean(r['cov_n'] or 0 for r in S),1),'both',round(st.mean(r['both_n'] for r in S),1),'rcs',round(st.mean(r['rcs_n'] for r in S),1),'no coverage value',sum(not r['cov_ok'] for r in S))
    for a,b in(('rcs','one'),('rcs','cov'),('rcs','removal'),('rcs','both')): D=[(r['project'],r[a]-r[b]) for r in S]; print('  ',a,'-',b,round(st.mean(v for _,v in D),3),boot(D),'better',sum(v>.0005 for _,v in D),'worse',sum(v<-.0005 for _,v in D))
for r in R: print({k:(round(v,3) if isinstance(v,float) else v) for k,v in r.items()})
tab(R,'all'); tab([r for r in R if r['ways']>1],'several ways back'); tab([r for r in R if r['multi']],'a way of several parts'); tab([r for r in R if r['group']=='U'],'U'); tab([r for r in R if r['group']=='N'],'N'); json.dump(R,open(B+'/result.json','w'),indent=0)
