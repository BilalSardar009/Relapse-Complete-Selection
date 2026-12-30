import json,glob,statistics as st
X=[json.load(open(f)) for f in sorted(glob.glob('/home/claude/p6/real/*.json'))]; ok=[x for x in X if x['status']=='ok']; print(len(X),len(ok),[(x['name'],x['status'],str(x.get('why'))[:60]) for x in X if x['status']!='ok'])
ks=list(ok[0]['methods']); W=[x for x in ok if x['real_witnesses']]
def mini(F): F=set(F); return [a for a in F if not any(b<a for b in F)]
for x in ok:
    Fm=mini([frozenset(a[3]) for a in x['A'] if a[0] in 'WR' and a[3]]); B=set(x['real']); x['transfer']=any(m<=B for m in Fm); x['nmin']=len(Fm)
    print(x['name'],x['cve'],'pool',x['pool'],'relapsing',x['relapse'],'min',len(Fm),'B',len(B),'transfer',x['transfer'],{k[:28]:(round(v['caught'],2),round(v['size'],1)) for k,v in x['methods'].items() if k in('one test','coverage','removal','coverage + removal, same size','mutation','RCS for weakened checks')})
for t,G in(('all usable',ok),('second attack in pool',W)):
    print(t,len(G)); 
    for k in ks: print('  ',k,'caught',round(st.mean(x['methods'][k]['caught'] for x in G),3),'always',sum(x['methods'][k]['caught']>.999 for x in G),'never',sum(x['methods'][k]['caught']==0 for x in G),'size',round(st.mean(x['methods'][k]['size'] for x in G),2),'generated',round(st.mean(x['generated'][k] for x in G),3),'gen complete',sum(x['generated'][k]>.9999 for x in G))
print('bypass closed by second fix',[(x['name'],x['bypass']['closed_by_second_fix'],x['bypass']['tried']) for x in ok if x['bypass'].get('closed_by_second_fix')])
print('versions run',sum(sum(x['versions_run'].values()) for x in ok),'relapsing W+R',sum(x['relapse'].get('W',0)+x['relapse'].get('R',0) for x in ok),'W',sum(x['relapse'].get('W',0) for x in ok),'C',sum(x['relapse'].get('C',0) for x in ok),'projects',len({x['package'] for x in ok}))
