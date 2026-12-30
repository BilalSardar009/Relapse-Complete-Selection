"""python3 analyse.py : selection from the new answers, judge = older pool"""
import sys,os,json,glob,random,collections,statistics as st,csv
sys.path.insert(0,'/home/claude/p5'); os.chdir('/home/claude/p5'); from comb import one
B=sys.argv[1] if len(sys.argv)>1 else '/home/claude/p8'; R=[]; N=[]
old={f"{r['project']}_{r['fix'][:10]}":r for r in csv.DictReader(open('final_per_fix.csv'))}
for f in sorted(glob.glob(B+'/res/*.json')):
    n=os.path.basename(f)[:-5]; g=f'{B}/res_sep/{n}.json'; f=g if os.path.exists(g) else f; d=json.load(open(f)); N.append(d)
    if d['status']!='ok': print('NOT USED',n,d['status']); continue
    o=one(f[:-5]+'.pkl'); r=dict(name=n,project=d['project'],cve=d['cve'],k=d['k'],written=d['new_tests'],passed=d['new_pass_fixed'],f2p=d['f2p'],judge=d['f2p_held'],ways=len(d['minimal']),one=d['one_mean'],cov=o['cov'],cov_n=d['cov_size'],removal=o['single'],both=o['both'],both_n=o['both_size'],rand=o['rand'],rcs=o['rcs'],rcs_n=o['n'],full=o['pool'],old_ways=len(json.loads(old[n]['ways_back'])),old_one=float(old[n]['one_mean']),old_rcs=float(old[n]['rcs'])); R.append(r)
def boot(G,n=10000):
    r=random.Random(1); q=collections.defaultdict(list); [q[p].append(v) for p,v in G]; p=list(q); o=sorted(st.mean([y for z in r.choices(p,k=len(p)) for y in q[z]]) for _ in range(n)); return round(o[int(.025*n)],2),round(o[int(.975*n)],2)
def tab(S,t):
    print(f"\n{t}: {len(S)} fixes, {len({r['project'] for r in S})} projects")
    for a in('one','rand','cov','removal','both','rcs','full'): print('  ',a.ljust(8),round(st.mean(r[a] for r in S),3),boot([(r['project'],r[a]) for r in S]),'below 1:',sum(r[a]<.9995 for r in S))
    print('   tests: cov',round(st.mean(r['cov_n'] or 0 for r in S),1),'both',round(st.mean(r['both_n'] for r in S),1),'rcs',round(st.mean(r['rcs_n'] for r in S),1),'full',round(st.mean(r['f2p'] for r in S),1))
    for a,b in(('rcs','cov'),('rcs','removal'),('rcs','full'),('rcs','one')): D=[(r['project'],r[a]-r[b]) for r in S]; print('  ',a,'-',b,round(st.mean(v for _,v in D),3),boot(D),'better',sum(v>.0005 for _,v in D),'worse',sum(v<-.0005 for _,v in D))
for r in R: print({k:(round(v,2) if isinstance(v,float) else v) for k,v in r.items()})
print('\nwritten',sum(d.get('new_tests') or 0 for d in N),'pass on fix',sum(d.get('new_pass_fixed') or 0 for d in N),'fail to pass',sum(d.get('new_f2p') or 0 for d in N))
tab(R,'all usable'); tab([r for r in R if r['ways']>1],'several ways back')
json.dump(R,open(B+'/result.json','w'),indent=0)
