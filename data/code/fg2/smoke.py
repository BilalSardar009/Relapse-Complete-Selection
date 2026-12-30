import fixguard as G, json, sys, os
G.C['WORK']='/home/claude/p2/work'; os.makedirs(G.C['WORK']+'/repos',exist_ok=True)
A=G.advisories('/home/claude/pilot/advdb',sys.argv[1].split(','))
for p,rows in A.items():
    recs,sk,rc=G.pick(p,rows); print(p,rc,len(recs),sk,flush=True)
    for r in recs[:int(sys.argv[2])]:
        x=G.analyse(r); json.dump(x,open(f"/home/claude/p2/{p}_{x['cve'][:40]}.json",'w'),indent=1)
        print({k:v for k,v in x.items() if k not in('weakenings','contract','fix','repo')}); 
        for w in x.get('weakenings',[]): print('   ',{k:v for k,v in w.items() if k!='example'}, w.get('example','') )
