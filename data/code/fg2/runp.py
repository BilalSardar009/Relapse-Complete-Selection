import fixguard as G, json, sys, os, random, concurrent.futures as F, traceback
G.C.update(WORK='/home/claude/p2/work',LATER=1); OUT='/home/claude/p3/res'; os.makedirs(OUT,exist_ok=True)
P=sys.argv[1].split(','); n=int(sys.argv[2]); A=G.advisories('/home/claude/pilot/advdb',P)
prev={}
import glob
for f in glob.glob('/home/claude/p2/res/*.json'):
    if '_sel_' in f: continue
    x=json.load(open(f)); prev[x['fix']]=x
def go(p):
    recs,sk,rc=G.pick(p,A[p]); recs=random.Random(f'7{p}').sample(recs,len(recs))
    recs=[r for r in recs if r['fix'] not in prev or prev[r['fix']].get('fix_has_security_witness')]     # do not repeat fixes already known to give no security relapse
    for r in recs[:n]:
        fn=f"{OUT}/{p}_{r['fix'][:10]}.json"
        if os.path.exists(fn): continue
        try: x=G.analyse(r)
        except Exception: x=dict(project=p,cve=r['cve'],fix=r['fix'],status='error',why=traceback.format_exc()[-600:])
        x.pop('_last',None); json.dump(x,open(fn,'w'),indent=1); print(p,x['cve'][:30],x['status'],x.get('why','')[-150:],'S',x.get('relapse_security'),x.get('caught_security'),'full',x.get('full_removal_caught'),x.get('secs'),flush=True)
with F.ThreadPoolExecutor(2) as ex: list(ex.map(go,[p for p in P if p in A]))
print('ALLDONE')
