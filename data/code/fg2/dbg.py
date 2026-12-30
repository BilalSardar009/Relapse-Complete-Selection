import fixguard as G, sys, pickle, os, json, collections, random
G.C['WORK']='/home/claude/p2/work'
p,cve=sys.argv[1:3]
A=G.advisories('/home/claude/pilot/advdb',[p]); recs,_,_=G.pick(p,A[p]); r=[x for x in recs if x['cve']==cve][0]
d=os.path.abspath(f"{G.C['WORK']}/repos/{p}"); G.git(d,'checkout','-qf',r['fix'])
print(G.git(d,'diff',r['parent'],r['fix'],'--',*r['src'])[1][:1800])
rd=f"{G.C['WORK']}/rec/{p}_{r['fix'][:10]}"; items=pickle.load(open(rd+'/inputs.pkl','rb'))
news={f:G.gshow(d,r['fix'],f) for f in r['src']}; olds={f:G.gshow(d,r['parent'],f) for f in r['src']}
py=f"{G.C['WORK']}/env/{p}/bin/python"; env=G.penv(d)
sub=random.Random(1).sample(items,200)
a=G.replay(py,d,sub,env); G.put(d,olds); b=G.replay(py,d,sub,env); G.put(d,news)
print(collections.Counter(x[:2] for x in items))
print('fixed',collections.Counter((o or {}).get('kind') for o in a),'vuln',collections.Counter((o or {}).get('kind') for o in b))
print(a[:2],'\n',b[:2]); print(collections.Counter(G.sep(x,y) for x,y in zip(a,b)), len(set(pickle.dumps(i) for i in sub)))
