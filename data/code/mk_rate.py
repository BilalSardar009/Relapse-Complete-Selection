import sys; sys.path[:0]=['/home/claude/p5/fg2','/home/claude/p4','/home/claude/p5']
import json,glob,os,pickle,random,difflib,yaml,html,subprocess as sp
import fixguard as G, atoms as T
from core import undefined
exec(open('final.py').read().split("eps=.0005")[0])
P={}
for f in ['cand.json','plan.json','plan_x.json']:
    for r in json.load(open(f)): P.setdefault(r['fix'][:10],r)
SP={}
for f in glob.glob('/home/claude/p*/**/state.pkl',recursive=True):
    try: s=pickle.load(open(f,'rb')); SP.setdefault(s['rec']['fix'][:10],s)
    except Exception as e: pass
REPO=glob.glob('/home/claude/*/repos/*')+glob.glob('/home/claude/*/*/repos/*'); rng=random.Random(20261225); items=[]; fixes=[]
def adv(p,c):
    for q in glob.glob('/home/claude/pilot/advdb/vulns/*/'):
        if os.path.basename(q[:-1]).lower().replace('_','-')!=p.lower().replace('_','-'): continue
        for f in glob.glob(q+'*.yaml'):
            t=open(f).read()
            if c not in t: continue
            y=yaml.safe_load(t)
            if c in [y.get('id')]+(y.get('aliases') or []): return (y.get('details') or '').strip()
    return ''
def udiff(a,b,f,n=4): return [l.rstrip('\n') for l in difflib.unified_diff(a.splitlines(True),b.splitlines(True),f,f,n=n)][2:]
for x in M:
    h=x['fix'][:10]; r=P.get(h) or (SP.get(h) or {}).get('rec'); d=next((q for q in REPO if os.path.basename(q)==x['project'] and sp.run(['git','-C',q,'cat-file','-e',x['fix']],capture_output=True).returncode==0),None)
    if not r or not d: print('MISSING',x['project'],x['cve'],bool(r),d); continue
    if h in SP and x['source']!='D': news,olds=SP[h]['news'],SP[h]['olds']
    else:
        news={f:G.gshow(d,r['fix'],f) for f in r['src']}; olds={f:G.gshow(d,r['parent'],f) for f in r['src']}; news={f:s for f,s in news.items() if s and olds[f] and G.okparse(s) and G.okparse(olds[f]) and G.dump(s)!=G.dump(olds[f])}; olds={f:olds[f] for f in news}
    A=T.atoms(olds,news)
    if len(A)!=x['k']: print('PARTS DIFFER',x['project'],x['cve'],len(A),x['k']); continue
    c=x['cve'].split('+')[0]; fid=f'F{len(fixes)+1:02d}'
    fd=[(f,udiff(olds[f],news[f],f)) for f in news]; fixes.append(dict(id=fid,project=x['project'],cve=c,fix=h,adv=adv(r['project'],c),diff=fd))
    u=set().union(*map(set,x['minimal'])); st=[('way',m) for m in x['minimal']]; b0=undefined(news) or set(); rr={i for i,a in enumerate(A) if a['kind']=='Return'}
    fr=[i for i in range(len(A)) if i+1 not in u and i not in rr and (lambda q:q is not None and not q-b0)(undefined(T.build(news,[A[i]])))]
    if fr: st.append(('control',[rng.choice(fr)+1]))
    rng.shuffle(st)
    for j,(k,m) in enumerate(st):
        v=T.build(news,[A[i-1] for i in m]); items.append(dict(id=f'{fid}-{j+1}',fix=fid,kind=k,parts=m,diff=[(f,udiff(news[f],v[f],f,7)) for f in news if v[f]!=news[f]]))
print(len(fixes),'fixes',len(items),'items',collections.Counter(i['kind'] for i in items),'no advisory',[f['cve'] for f in fixes if not f['adv']],'diff lines per fix',sorted(sum(len(d) for _,d in f['diff']) for f in fixes)[-8:])
json.dump(dict(fixes=fixes,items=items),open('rate.json','w'))
