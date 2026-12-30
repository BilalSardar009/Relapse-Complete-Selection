import fixguard as G, json, sys, os, concurrent.futures as F, traceback
G.C['WORK']='/home/claude/p2/work'; OUT='/home/claude/p2/res'; os.makedirs(OUT,exist_ok=True); n=int(sys.argv[2])
A=G.advisories('/home/claude/pilot/advdb',sys.argv[1].split(','))
def go(p):
    recs,sk,rc=G.pick(p,A[p]); print('#',p,len(recs),sk,flush=True); json.dump([len(A[p]),len(recs),sk],open(f'{OUT}/_sel_{p}.json','w'))
    for r in __import__('random').Random('7'+p).sample(recs,min(n,len(recs))):
        fn=f"{OUT}/{p}_{r['fix'][:10]}.json"
        if os.path.exists(fn): continue
        try: x=G.analyse(r)
        except Exception as e: x=dict(project=p,cve=r['cve'],status='error',why=traceback.format_exc()[-900:])
        json.dump(x,open(fn,'w'),indent=1); print(p,x['cve'][:32],x['status'],x.get('why','')[-300:],'wit',x.get('witness_classes'),'full',x.get('full_removal_caught'),'rel',x.get('relapse_weakenings'),x.get('caught_weakenings'),'S',x.get('relapse_security'),x.get('caught_security'),'held',{k:v for k,v in (x.get('heldout') or {}).items() if k[0]!='r'} and [x['heldout']['relapse_guided'],sum(x['heldout']['random_same_size_of_20_draws'])/20,x['heldout']['unseen_weakenings']],'later',[(l['live'],l['forbid_alarm'],l['snapshot_alarm']) for l in x.get('later',[])],x.get('stage_secs'),x.get('secs'),flush=True)
with F.ThreadPoolExecutor(2) as ex: list(ex.map(go,[p for p in sys.argv[1].split(',') if p in A]))
print('ALLDONE')
