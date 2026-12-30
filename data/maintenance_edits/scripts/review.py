"""prints each different lost edit with the fix and two inputs, in own copies of the projects. usage: review.py MODEL OUT names|all"""
import sys,os,json,pickle,shutil,subprocess as S,difflib; import judge as J, fixguard as G
M,O=sys.argv[1:3]; os.makedirs(O,exist_ok=True); U=json.load(open('units.json')); [U[q].update(state=v) for q,v in json.load(open('state2.json')).items()]
for n in (sys.argv[3].split(',') if sys.argv[3]!='all' else U):
    f=f'res/{M}/{n}.pkl'
    if not U[n]['state'] or not os.path.exists(f) or os.path.exists(f'{O}/{n}.txt'): continue
    r=pickle.load(open(f,'rb')); L=[x for x in r['edits'] if x.get('hits') and x['hits']&r['FB'] and 'same_as' not in x]
    if not L: continue
    W=U[n]['state'].split('/rec/')[0]; p=n.rsplit('_',1)[0]; A=f'/home/claude/p10/alt/{n}'
    if not os.path.exists(A): os.makedirs(A+'/rec'); os.makedirs(A+'/repos'); os.makedirs(A+'/tmp'); shutil.copytree(os.path.dirname(U[n]['state']),f'{A}/rec/{n}'); os.symlink(W+'/env',A+'/env'); S.run(['git','clone','-q','--shared',f'{W}/repos/{p}',f'{A}/repos/{p}'],capture_output=True)
    z=J.pools(dict(U[n],state=f'{A}/rec/{n}/state.pkl')); P=z['P']; ks=[x[0] for x in P]; o=[]
    dd=lambda a,b,c:''.join(difflib.unified_diff(a.splitlines(1),b.splitlines(1),n=c))
    for q in z['news']: o.append(f'#### FIX {q}\n'+dd(z['olds'][q],z['news'][q],2)[:3500])
    for x in L:
        for q in z['news']:
            if x['files'][q]!=z['news'][q]: o.append(f"#### EDIT {x['task']} {x['seed']} {q}\n"+dd(z['news'][q].replace('\r\n','\n'),x['files'][q].replace('\r\n','\n'),1)[:5000])
        h=sorted(j for j in x['hits'] if j in r['FB'] and j<len(P)) or sorted(j for j in x['hits'] if j<len(P)); h=[h[0],h[len(h)//2]] if len(h)>1 else h; G.put(z['d'],x['files']); a=G.replay(z['py'],z['d'],[ks[j] for j in h],z['env'],90); G.put(z['d'],z['news'])
        for i,j in enumerate(h): c=P[j][3]; g=lambda y:{k:str(v)[:220] for k,v in (y or {}).items() if k in('kind','type','value','effects') or k==c}; o.append(f"INPUT {'.'.join(ks[j][:2])} {str(G._show(z['py'],z['d'],z['env'],ks[j]))[:420]}\n level {c}\n fixed {g(P[j][1])}\n vuln  {g(P[j][2])}\n edit  {g(a[i])} RELAPSE {G.relapse(a[i],P[j][2],c)}")
    open(f'{O}/{n}.txt','w').write('\n'.join(o)); print(n,len(L),flush=True)
