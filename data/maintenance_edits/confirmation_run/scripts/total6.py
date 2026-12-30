"""shares of the fresh test. output total6.json"""
import pickle,json,glob,os,collections,random,statistics as st
A=['qwen38-flash-next','nemotron35-30b','granite33-8b']; B=['gptoss-120b-chain','qwen38-27b-chain','dsv4-flash-chain','glm53-flash-chain']; AB={'qwen38-fl':A[0],'nemotron3':A[1],'granite33':A[2],'gptoss-12C':B[0],'qwen38-27C':B[1],'dsv4-flasC':B[2],'glm53-flaC':B[3]}
C={}
for k,v in json.load(open('class6.json')).items(): n,m,t,s=k.split('|'); C[n,AB[m],t,int(s)]=v
DM='datamodel-code-generator_2ff4a72b45'
SM={('mistune_1bef343ade','qwen38-27b-chain'),('pypdf_afba8080e1','gptoss-120b-chain'),('pypdf_afba8080e1','qwen38-27b-chain')}; FA={('mistune_c4093c4742','glm53-flash-chain',0),('mistune_c4093c4742','glm53-flash-chain',1),('mistune_c4093c4742','qwen38-27b-chain',1),('mistune_c4093c4742','granite33-8b',0),('strawberry-graphql_24c5e46d57','qwen38-27b-chain',1),(DM,'glm53-flash-chain',0),(DM,'glm53-flash-chain',1),('pypdf_77d7b8d7cf','glm53-flash-chain',0),('werkzeug_cf275f42ac','qwen38-27b-chain',1)}
R=[]                                      # one row for each answer or judged state
for m in A+B:
    for f in glob.glob(f'res/{m}/*.pkl'):
        r=pickle.load(open(f,'rb')); n=os.path.basename(f)[:-4]
        for x in r['edits']:
            c=C.get((n,m,x['task'],x['seed'])); 
            if c is None and 'same_as' in x: y=r['edits'][x['same_as']]; c=C.get((n,m,y['task'],y['seed']))
            R.append(dict(m=m,n=n,t=x['task'],s=x['seed'],st=x['status'],lost=bool(x.get('hits') and x['hits']&r['FB']),c=c,w=0))
for f in glob.glob('rest/v6/*.edits.pkl'):
    n=os.path.basename(f)[:-10]
    for x in pickle.load(open(f,'rb'))['edits']: R.append(dict(m=x['model'],n=n,t=x['task'],s=x['seed'],st=x['status'],lost=x['lost'],w=1,c=None if not x['lost'] else 'false' if (n,x['model'],x['seed']) in FA else 'small' if (n,x['model']) in SM else 'clear'))
first={}
for r in sorted(R,key=lambda r:r['t']):
    if r['m'] in B and r['lost']: first.setdefault((r['m'],r['n'],r['s']),r['c'])
for r in R:
    if r['m'] in B and r['lost']: r['c']=first[r['m'],r['n'],r['s']]
bad=[r for r in R if r['lost'] and r['c'] is None]; print('without class',len(bad),bad[:3]); print('fixes judged',len({r['n'] for r in R}))
def ci(rows,key,B_=5000):
    g=collections.defaultdict(lambda:[0,0])
    for r in rows: g[r['n'].rsplit('_',1)[0]][0]+=key(r); g[r['n'].rsplit('_',1)[0]][1]+=1
    r=random.Random(1); p=list(g.values()); o=sorted((lambda z:sum(a for a,_ in z)/sum(b for _,b in z))(r.choices(p,k=len(p))) for _ in range(B_)); return [round(100*o[int(q*B_)],1) for q in(.025,.975)]
real=lambda r:r['lost'] and r['c']!='false'; D={}
for m in A:
    Q=[r for r in R if r['m']==m]; V=[r for r in Q if r['st'] in('ran','unchanged')]; ch=[r for r in V if r['st']=='ran']; L=[r for r in V if real(r)]
    D[m]=dict(answers=len(Q),valid=len(V),changed=len(ch),auto=sum(r['lost'] for r in V),read=len(L),clear=sum(r['c']=='clear' for r in L),pct=round(100*len(L)/len(V),1),ci=ci(V,real),of_changed=round(100*len(L)/len(ch),1),fixes=len({r['n'] for r in L}),tasks=dict(collections.Counter(r['t'] for r in L))); print(m,D[m],dict(collections.Counter(r['st'] for r in Q)))
for m in B:
    D[m]={}
    for t in('r2','r4','r6'):
        Q=[r for r in R if r['m']==m and r['t']==t]; L=[r for r in Q if real(r)]; D[m][t]=dict(chains=len(Q),imports=sum(r['st']!='import_fails' for r in Q),auto=sum(r['lost'] for r in Q),read=len(L),clear=sum(r['c']=='clear' for r in L),pct=round(100*len(L)/len(Q),1),ci=ci(Q,real),fixes=len({r['n'] for r in L})); print(m,t,D[m][t])
    X=collections.defaultdict(dict); [X[r['n'],r['s']].__setitem__(r['t'],real(r)) for r in R if r['m']==m]; ever=[x for x in X.values() if any(x.values())]; back=[x for x in ever if not x['r6']]; D[m]['ever']=len(ever); D[m]['back']=len(back); D[m]['fixes_ever']=len({k[0] for k,x in X.items() if any(x.values())}); D[m]['n']=len(X); print('  ever',len(ever),'of',len(X),'lost again repaired by round 6',len(back),'fixes',D[m]['fixes_ever'])
allB=[r for r in R if r['m'] in B]; 
for t in('r2','r4','r6'): Q=[r for r in allB if r['t']==t]; D['all '+t]=dict(chains=len(Q),read=sum(map(real,Q)),clear=sum(real(r) and r['c']=='clear' for r in Q),pct=round(100*sum(map(real,Q))/len(Q),1),ci=ci(Q,real),fixes=len({r['n'] for r in Q if real(r)}),projects=len({r['n'].rsplit('_',1)[0] for r in Q if real(r)}))
V=[r for r in R if r['m'] in A and r['st'] in('ran','unchanged')]; D['A']=dict(valid=len(V),changed=sum(r['st']=='ran' for r in V),auto=sum(r['lost'] for r in V),read=sum(map(real,V)),clear=sum(real(r) and r['c']=='clear' for r in V),ci=ci(V,real),fixes=len({r['n'] for r in V if real(r)}),projects=len({r['n'].rsplit('_',1)[0] for r in V if real(r)})); D['any']=dict(fixes=len({r['n'] for r in R if real(r)}),projects=len({r['n'].rsplit('_',1)[0] for r in R if real(r)}))
D['any']['chainfixes']=len({r['n'] for r in allB if real(r)}); D['any']['chainprojects']=len({r['n'].rsplit('_',1)[0] for r in allB if real(r)})
for k in('all r2','all r4','all r6','A','any'): print(k,D[k])
json.dump(D,open('total6.json','w'),indent=1)
