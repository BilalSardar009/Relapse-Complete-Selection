import fixguard as G, json, sys
G.C.update(WORK='/home/claude/p3/work1',LATER=1)
p,fix=sys.argv[1],sys.argv[2]
A=G.advisories('/home/claude/pilot/advdb',[p]); recs,sk,rc=G.pick(p,A[p]); print(p,'fixes',len(recs),sk)
r=[x for x in recs if x['fix'].startswith(fix)]; print([ (x['cve'],x['fix'][:8]) for x in recs])
if r:
    x=G.analyse(r[0]); x.pop('_last',None); json.dump(x,open(f'/home/claude/p3/real_{p}.json','w'),indent=1)
    print({k:v for k,v in x.items() if k not in('weakenings','contract','later')}); 
    for w in x.get('weakenings',[]): print({k:(str(v)[:260]) for k,v in w.items()})
    print('contract',str(x.get('contract'))[:900]); print('later',str(x.get('later'))[:900])
