import pickle,json,subprocess as S,sys,glob,os; from review7 import dd
P={r['project']+'_'+r['fix'][:10]:r for r in json.load(open('plan_cd.json'))}
for f in sorted(glob.glob('rest/v6/*.edits.pkl')):
    n=os.path.basename(f)[:-10]; x=pickle.load(open(f,'rb')); L=[e for e in x['edits'] if e['lost']]
    if not L or (len(sys.argv)>1 and n not in sys.argv[1]): continue
    r=P[n]; d=r['W']+'/repos/'+r['project']; show=lambda c,q:S.run(['git','-C',d,'show',f'{c}:{q}'],capture_output=True,text=True).stdout; first={}; seen={}
    for e in sorted(L,key=lambda e:(e['model'],e['seed'],e['task'])):
        if 'chain' in e['model']:
            if (e['model'],e['seed']) in first: continue
            first[e['model'],e['seed']]=1
        F=e.get('files') or next(y['files'] for y in x['edits'] if 'files' in y and y.get('hits')==e['hits']); k=tuple(sorted(F.items())); w=f"{e['model']}|{e['task']}|{e['seed']}"
        if k in seen: print('SAME',w,'as',seen[k]); continue
        if not seen: print('########',n,r['cve']); [print('FIX',q,'\n'+dd(show(r['parent'],q),show(r['fix'],q),0)[:1300]) for q in F]
        seen[k]=w; print('==',w,f"{len(e['hits']&x['RB'])}/{len(x['RB'])}",[x['ids'][j].split('::')[-1][:60] for j in sorted(e['hits']&x['RB'])][:4]); [print(dd(show(r['fix'],q),s,0)[:1300]) for q,s in F.items() if s!=show(r['fix'],q)]
