import pickle,json,difflib,subprocess as S,sys,ast
P={r['project']+'_'+r['fix'][:10]:r for r in json.load(open('plan_cd.json'))}; D=sys.argv[1]
for n in sys.argv[2:]:
    x=pickle.load(open(f'{D}/{n}.edits.pkl','rb')); r=P[n]; d=r['W']+'/repos/'+r['project']; show=lambda c,q:S.run(['git','-C',d,'show',f'{c}:{q}'],capture_output=True,text=True).stdout; first=1; seen=set()
    for e in x['edits']:
        if not e['lost'] or 'files' not in e: continue
        k=tuple(sorted(e['files'].items()))
        if k in seen: print('SAME EDIT',e['model'],e['task'],e['seed']); continue
        seen.add(k)
        if first: first=0; print('######',n); [print('FIX',q,''.join(difflib.unified_diff(show(r['parent'],q).splitlines(1),show(r['fix'],q).splitlines(1),n=1))[:2600]) for q in e['files']]
        print('EDIT',e['model'],e['task'],e['seed'],'lost by',sorted(x['ids'][j].split('::')[-1] for j in e['hits']&x['RB'])[:6]); [print(''.join(difflib.unified_diff(show(r['fix'],q).splitlines(1),s.splitlines(1),n=1))[:2600]) for q,s in e['files'].items() if s!=show(r['fix'],q)]
