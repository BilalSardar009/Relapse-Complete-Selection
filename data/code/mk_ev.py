import json,pickle,os,random
R=json.load(open('rate.json')); F={f['id']:f for f in R['fixes']}; r=random.Random(9); miss=0; O=[]
cut=lambda s,n:(s[:n]+' [cut]') if len(s)>n else s
for i in R['items']:
    f=F[i['fix']]; p=f"fullrec/{f['project']}_{f['fix']}.pkl"; ev=[]
    if os.path.exists(p):
        x=pickle.load(open(p,'rb')); m=frozenset(q-1 for q in i['parts']); w=x['wit'].get(m)
        if w:
            for z in w[:4]:
                if 'test' in z: ev.append(dict(test=cut(z['source'],700),in_this_version='the test fails, as it does without the fix'))
                else: ev.append(dict(call=z['function'],arguments=cut(z['args'],320),observed=z['field'],with_fix=cut(z['fixed'],140),without_fix=cut(z['vulnerable'],140),in_this_version=cut(z['state'],140)))
        else:                                             # state without a recorded relapse: the same kind of evidence, with the result of the fixed version
            q=[z for ws in x['wit'].values() for z in ws]; r.shuffle(q); S=m in x['H'] and not x['H'][m]
            for z in q[:3] if S else []:
                if 'test' in z: ev.append(dict(test=cut(z['source'],700),in_this_version='the test passes, as it does with the fix'))
                else: ev.append(dict(call=z['function'],arguments=cut(z['args'],320),observed=z['field'],with_fix=cut(z['fixed'],140),without_fix=cut(z['vulnerable'],140),in_this_version=cut(z['fixed'],140)))
    miss+=not ev; O.append(dict(id=i['id'],fix=i['fix'],kind=i['kind'],change=i['diff'],evidence=ev))
r.shuffle(O); O.sort(key=lambda o:o['fix'])
print(len(O),'without evidence',miss,[o['id'] for o in O if not o['evidence']])
os.makedirs('/home/claude/blind2/a',exist_ok=True); os.makedirs('/home/claude/blind2/b',exist_ok=True)
for d in 'ab':
    for part,(lo,hi) in enumerate(((0,22),(22,43)),1):
        ids=[f['id'] for f in R['fixes']][lo:hi]; json.dump(dict(fixes=[f for f in R['fixes'] if f['id'] in ids],items=[{k:v for k,v in o.items() if k!='kind'} for o in O if o['fix'] in ids]),open(f'/home/claude/blind2/{d}/items{part}.json','w'),indent=0)
json.dump(O,open('ev_all.json','w'))
