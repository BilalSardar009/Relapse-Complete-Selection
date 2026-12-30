"""data for the figures: single tests, fingerprint of affected fixes, size of the hole over rounds, detection map"""
import io,contextlib,json,pickle,glob,os,collections,random,statistics as st,sys
with contextlib.redirect_stdout(io.StringIO()):
    g={}; exec(open('total6.py').read().replace("json.dump(D,open('total6.json','w'),indent=1)",''),g); h={}; exec(open('total3.py').read().split('for M in sys.argv[1:]:')[0],h)
R6=g['R']; real=g['real']; A=g['A']; B=g['B']; M4=['gptoss-120b-v2','qwen38-27b-v2','dsv4-flash-v2','glm53-flash-v2']; out={}
# 1 every single test
T=[]
for f in sorted(glob.glob('/home/claude/p5/fullrec/*.pkl')):
    x=pickle.load(open(f,'rb')); E=[x['H'][e] for e in x['EB']]; r=lambda S:sum(bool(h_&S) for h_ in E)/len(E)
    T.append(dict(fix=os.path.basename(f)[:-4],tests=sorted(r({t}) for t in x['RA']),rcs=r(set(x['T'])),pool=r(set(x['RA'])),ways=len(x['Min'])))
out['tests']=T; print('tests',sum(len(t['tests']) for t in T),'fixes',len(T),'best single test below 1 in',sum(max(t['tests'])<1 for t in T),'tests with 1:',sum(sum(v==1 for v in t['tests']) for t in T),'rcs mean',st.mean(t['rcs'] for t in T),'one mean',st.mean(st.mean(t['tests']) for t in T),'best mean',st.mean(max(t['tests']) for t in T))
# 2 fingerprint
F=collections.defaultdict(dict); allf=set()
for M in M4:
    R,_=h['rows'](M)
    for n in {r['fix'] for r in R}:
        allf.add(n); V=[r for r in R if r['fix']==n and r['status'] in('ran','unchanged')]; F[M][n]=(sum(r['lost'] and r['kind']!='false' for r in V),len(V))
for M in A:
    for n in allf: V=[r for r in R6 if r['m']==M and r['n']==n and r['st'] in('ran','unchanged')]; F[M][n]=(sum(map(real,V)),len(V))
for M in B:
    for n in allf:
        X=collections.defaultdict(bool)
        for r in R6:
            if r['m']==M and r['n']==n: X[r['s']]|=real(r)
        F[M][n]=(sum(X.values()),len(X))
out['finger']={M:F[M] for M in M4+A+B}; aff=[n for n in allf if any(F[M][n][0] for M in F)]; print('affected',len(aff),'of',len(allf))
cnt=collections.Counter(sum(F[M][n][0]>0 for M in F) for n in allf); print('number of the 11 conditions that hit a fix',sorted(cnt.items()))
rnd=random.Random(1); L=sorted(allf); sim=[]
for _ in range(20000):
    s=set()
    for M in F: s|=set(rnd.sample(L,sum(F[M][n][0]>0 for n in L)))
    sim.append(len(s))
sim.sort(); print('expected affected fixes if models lost fixes independently',st.mean(sim),sim[500],sim[-500],'p',sum(v<=len(aff) for v in sim)/20000); out['indep']=[st.mean(sim),sim[500],sim[-500]]
# 3 hole
P=[]
for M in B:
    for f in glob.glob(f'res/{M}/*.pkl'):
        r=pickle.load(open(f,'rb')); n=os.path.basename(f)[:-4]; X=collections.defaultdict(dict)
        for x in r['edits']:
            y=[q for q in R6 if q['m']==M and q['n']==n and q['t']==x['task'] and q['s']==x['seed']][0]; z=x if x.get('hits') is not None or 'same_as' not in x else r['edits'][x['same_as']]
            X[x['seed']][x['task']]=len((z.get('hits') or set())&r['FB'])/len(r['FB']) if real(y) else 0
        for s,d in X.items():
            if any(d.values()): P.append((M,n,s,[d.get(t,0) for t in('r2','r4','r6')]))
out['hole']=P; print('chains with recorded inputs that ever lost',len(P)); 
for i in range(3): v=[p[3][i] for p in P]; print(i,'lost',sum(a>0 for a in v),'median among lost',st.median([a for a in v if a>0]),'mean of all',st.mean(v))
ch=[(p[3][i],p[3][i+1]) for p in P for i in(0,1) if p[3][i]>0]; print('from a lost state to the next: wider',sum(b>a+1e-9 for a,b in ch),'same',sum(abs(a-b)<1e-9 for a,b in ch),'smaller',sum(0<b<a-1e-9 for a,b in ch),'closed',sum(b==0 for a,b in ch),len(ch))
json.dump(out,open('figdata.json','w'))
