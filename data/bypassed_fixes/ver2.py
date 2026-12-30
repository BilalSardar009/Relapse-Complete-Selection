import json,glob,yaml,urllib.request,re
from packaging.version import Version as V
AD={}
for f in glob.glob('/home/claude/pilot/advdb/vulns/*/*.yaml'):
    s=open(f).read()
    if 'withdrawn:' in s: pass
    y=yaml.safe_load(s)
    for a in [y['id']]+(y.get('aliases') or []): AD.setdefault((f.split('/')[-2],a),[]).append(y)
def fixed(y): return sorted({e['fixed'] for a in y['affected'] for r in a.get('ranges',[]) if r['type']=='ECOSYSTEM' for e in r['events'] if 'fixed' in e},key=V)
out=[]
for x in json.load(open('/home/claude/p5/pairs.json')):
    p=x['project']; Y=AD.get((p,x['cve'])) or AD.get((p,x['id'])); f2=fixed(Y[0]); e=None
    for c in x['earlier']:
        for q in AD.get((p,c),[]):
            if fixed(q): e=(c,fixed(q)); break
        if e: break
    if not f2 or not e: continue
    try: rel=sorted([V(r) for r,fs in json.load(urllib.request.urlopen(f'https://pypi.org/pypi/{p}/json'))['releases'].items() if fs],key=lambda v:v)
    except Exception as ex: print('no index',p,ex); continue
    st=[v for v in rel if not v.is_prerelease]; F1x=min(V(z) for z in e[1]); F2=min([V(z) for z in f2 if V(z)>F1x],default=V(f2[-1])); F1=[V(z) for z in e[1] if V(z)<F2]
    if not F1: print('order',p,x['cve'],e,f2); continue
    F1=F1[-1]; b=lambda v:max([r for r in st if r<v],default=None)
    if F2 not in rel: print('missing',p,F2); continue
    out.append(dict(p=p,cve=x['cve'],e=e[0],V0=str(b(F1)),V1=str(b(F2)),V2=str(F2),F1=str(F1)))
    print(p,x['cve'],'<-',e[0],'V0',b(F1),'first fix',F1,'V1',b(F2),'V2',F2)
json.dump(out,open('versions2.json','w'),indent=1); print(len(out))
