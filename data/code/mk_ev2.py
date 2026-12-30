"""evidence for the raters, only from recorded runs: witnesses of the full records, and ctl/*.ev.json for the states replayed later"""
import json,pickle,os,re,collections,random
R=json.load(open('rate.json')); F={f['id']:f for f in R['fixes']}; O={}; drop=0; C=collections.Counter()
adr=lambda s:re.sub(r' (?:object )?at 0x[0-9a-fA-F]+','',str(s)); cut=lambda s,n:(s[:n]+' [cut]') if len(s)>n else s
def win(a,b,c,n=150):
    a,b,c=map(adr,(a,b,c)); p=len(os.path.commonprefix([a,b])); s=0 if p<n-50 else p-40
    return [('[cut] ' if s else '')+cut(x[s:],n) for x in(a,b,c)]
for i in R['items']:
    f=F[i['fix']]; n=f"{f['project']}_{f['fix']}"; m=frozenset(q-1 for q in i['parts']); p=f'fullrec/{n}.pkl'; q=f'ctl/{n}.ev.json'; w=pickle.load(open(p,'rb'))['wit'].get(m) if os.path.exists(p) else None; ev=[]; s='none'
    if w:
        s='record'; rows=[dict(test=z['source'],result='fail') if 'test' in z else dict(call=z['function'],arguments=z['args'],observed=z['field'],with_fix=z['fixed'],without_fix=z['vulnerable'],in_this_version=z['state']) for z in w[:4]]
    else:
        e=(json.load(open(q)) if os.path.exists(q) else {}).get(i['id']); rows=[]
        if e: s='replay'; rows=e.get('ev',[])
        if e and not e['imports']: s='no import'; ev=[dict(note='The changed module could not be imported in this version. Python reported: '+e['error'].strip().split('\n')[-1])]
    for z in rows:
        if 'test' in z: assert z['result'] in('pass','fail'),z; ev.append(dict(test=cut(z['test'],900),in_this_version='the test fails, as it does without the fix' if z['result']=='fail' else 'the test passes, as it does with the fix')); continue
        a,b,c=win(z['with_fix'],z['without_fix'],z['in_this_version'])
        if a==b: drop+=1; continue
        ev.append(dict(call=z['call'],arguments=cut(adr(z['arguments']),400),observed=z['observed'],with_fix=a,without_fix=b,in_this_version=c))
    C[(i['kind'],s,bool(ev))]+=1; O[i['id']]=ev
print(C,'dropped',drop,'empty',[k for k,v in O.items() if not v]); print(collections.Counter(z['observed'] for v in O.values() for z in v if 'call' in z))
c=collections.Counter()
for i in R['items']:
    for z in O[i['id']]:
        if 'call' in z: c[(i['kind'],'fix' if z['in_this_version']==z['with_fix'] else 'vuln' if z['in_this_version']==z['without_fix'] else 'other')]+=1
print(c); print([(i['id'],z) for i in R['items'] for z in O[i['id']] if 'call' in z and z['in_this_version'] not in(z['with_fix'],z['without_fix'])][:4])
print([i['id'] for i in R['items'] if i['kind']=='way' and O[i['id']] and any('call' in z and z['in_this_version']==z['with_fix'] for z in O[i['id']])])
r=random.Random(20261226); fx=[f['id'] for f in R['fixes']]; r.shuffle(fx); cnt=collections.Counter(i['fix'] for i in R['items']); print('first 15 fixes:',sum(cnt[f] for f in fx[:15]),fx[:15])
json.dump(dict(first=15,fixes=[F[f] for f in fx],items=[dict(id=i['id'],fix=i['fix'],diff=i['diff'],ev=O[i['id']]) for i in R['items']]),open('rater/items.json','w'))
