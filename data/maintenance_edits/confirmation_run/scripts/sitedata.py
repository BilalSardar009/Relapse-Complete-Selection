"""exports the data of the project page from the raw results"""
import json,csv,pickle,glob,os,collections,contextlib,io,statistics as st,difflib
with contextlib.redirect_stdout(io.StringIO()):
    g={}; exec(open('total6.py').read().replace("json.dump(D,open('total6.json','w'),indent=1)",''),g)
import review7 as V, cmp6 as C6
R6=g['R']; real=g['real']; A=g['A']; B=g['B']; D=json.load(open('figdata.json')); U=json.load(open('units.json')); DEV=C6.DEV
cve={}
for f in ('/home/claude/p5/final_per_fix.csv',):
    for r in csv.DictReader(open(f)): cve[f"{r['project']}_{r['fix']}"]=r['cve']; cve[f"{r['project']}_{r['fix'][:10]}"]=r['cve']
out={}
P=[r for r in csv.DictReader(open('/home/claude/p5/final_per_fix.csv')) if len(json.loads(r['ways_back']))>1]; q=lambda r,k:round(float(r[k]),3)
out['fixes']=sorted([dict(p=r['project'],c=r['cve'],k=int(r['parts']),w=len(json.loads(r['ways_back'])),v=[q(r,'one_mean'),q(r,'random_same_size'),q(r,'coverage_mean'),q(r,'one_part_removal'),q(r,'rcs')],n=int(float(r['rcs_size']))) for r in P],key=lambda x:x['v'][0]); print(len(out['fixes']),[round(st.mean(f['v'][i] for f in out['fixes']),3) for i in range(5)])
ch=[]
for m in B:
    X=collections.defaultdict(dict)
    for r in R6:
        if r['m']==m: X[r['n'],r['s']][r['t']]=int(real(r))
    L=[''.join(str(d[t]) for t in('r2','r4','r6')) for k,d in sorted(X.items())]; ch.append(L); print(m,len(L),[sum(x[i]=='1' for x in L) for i in range(3)])
out['chains']=[[int(x,2) for x in L] for L in ch]
S=['gptoss-120b-v2','qwen38-27b-v2','dsv4-flash-v2','glm53-flash-v2']+A+B; F=D['finger']; fx=[n for n in F[S[0]] if any(F[k][n][0] for k in S)]; hit=lambda n:sum(F[k][n][0]>0 for k in S); fx.sort(key=lambda n:(-hit(n),[-(F[k][n][0]>0) for k in S]))
NMr={v:k for k,v in C6.NM.items()}; M4=S[:4]; cp={(o['model'],o['fix']):o for o in json.load(open('cmp6_pairs.json'))}
def diff(a,b): 
    t=[]
    for q in a:
        if b.get(q,a[q])!=a[q]:
            x=[l[:110] for l in difflib.unified_diff(V.norm(a[q]),V.norm(b[q]),n=1,lineterm='')][2:]; t+=['@@ '+q]+[l for l in x if not l.startswith('@@')]
    return t
h3={}; 
with contextlib.redirect_stdout(io.StringIO()): exec(open('total3.py').read().split('for M in sys.argv[1:]:')[0],h3)
rows={}; 
E=[]
for n in fx:
    e=dict(f=n.rsplit('_',1)[0],c=cve.get(n) or cve.get(n[:n.rfind('_')+11]) or '',h=[list(F[k][n]) for k in S],d=None); c=[]
    st_=U[n]['state'] or json.load(open('state2.json')).get(n); st_=json.load(open('state2.json')).get(n,st_)
    if st_:
        S0=pickle.load(open(st_,'rb')); news=S0['news']
        for m in A+B+M4:
            f=f'res/{m}/{n}.pkl'
            if not os.path.exists(f): continue
            r=pickle.load(open(f,'rb'))
            for x in r['edits']:
                if not(x.get('hits') and x['hits']&r['FB']) or 'files' not in x: continue
                if m in M4:
                    rr=[y for y in rows.setdefault(m,h3['rows'](m)[0]) if y['fix']==n and y['task']==x['task'] and y['seed']==x['seed']]; ok=bool(rr) and rr[0]['kind']=='clear'
                else: rr=[y for y in R6 if y['m']==m and y['n']==n and y['t']==x['task'] and y['s']==x['seed']]; ok=real(rr[0]) and rr[0]['c']=='clear'
                if not ok: continue
                try: t=diff(news,x['files'])
                except SyntaxError: continue
                c.append((len(t)>26,m in M4,len(t),dict(m=m,t=x['task'],s=x['seed'],lines=t[:34],more=max(0,len(t)-34),got=len(x['hits']&r['FB']),of=len(r['FB']),pair={k:round(cp[m,n][k],2) for k in('one','coverage','one_part','comb','mut','rcsw','learn') if k in cp[m,n]} if (m,n) in cp else None)))
    if c: c.sort(key=lambda z:(z[3]['pair'] is None,z[0],z[2])); e['d']=c[0][3]
    E.append(e)
out['finger']=dict(settings=S,fixes=E); print('fixes',len(E),'with diff',sum(e['d'] is not None for e in E),'with bars',sum(bool(e['d'] and e['d']['pair']) for e in E),'no cve',[e['f'] for e in E if not e['c']])
Q=[o for o in cp.values() if o['fix'] not in DEV]; K=['one','coverage','one_part','comb','mut','rcsw','learn']; Q.sort(key=lambda o:(-sum(o[k]>=.5 for k in K),-sum(o[k] for k in K))); out['map']=[dict(p=o['project'],c=cve.get(o['fix'],''),m=o['model'],v=[round(o[k],2) for k in K]) for o in Q]; print(len(Q))
json.dump(out,open('/home/claude/repo/site_data.json','w'),separators=(',',':')); open('/home/claude/repo/docs/assets/data.js','w').write('window.RCS='+json.dumps(out,separators=(',',':'))+';\n'); print(os.path.getsize('/home/claude/repo/docs/assets/data.js'))
for e in E[:6]: print(e['f'],e['c'],e['d'] and (e['d']['m'],e['d']['t'],e['d']['got'],e['d']['of'],e['d']['pair'],e['d']['lines'][:14]))
