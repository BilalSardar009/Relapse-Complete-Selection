"""second version of the maintenance prompts: also shows the constants, class attributes and signatures of the same file that the functions use. Only prompts that change are written."""
import warnings; warnings.filterwarnings('ignore')
import json,ast,sys,os,pickle,collections
sys.path[:0]=['/home/claude/p5/fg2','/home/claude/p4','/home/claude/p5','/home/claude/p10']; import fixguard as G, edits as E
U0=json.load(open('/home/claude/p10/units.json')); CD={r['project']+'_'+r['fix'][:10]:r for r in json.load(open('/home/claude/p10/plan_cd.json'))}; S2=json.load(open('/home/claude/p10/state2.json')); OLD={json.loads(l)['name']:json.loads(l) for l in open('/home/claude/p10/prompts_edits.jsonl')}
NOTE='5. The parts marked "only for information" stay in the file as they are. Use them and do not define them again.\n'
def names(n): return {x.id for x in ast.walk(n) if isinstance(x,ast.Name)}
def attrs(n): return {x.attr for x in ast.walk(n) if isinstance(x,ast.Attribute) and isinstance(x.value,ast.Name)}
def tg(n):
    T=n.targets if isinstance(n,ast.Assign) else [n.target] if isinstance(n,(ast.AnnAssign,ast.AugAssign)) else []; return {x.id for t in T for x in ast.walk(t) if isinstance(x,ast.Name)}
def cut(s):
    l=s.splitlines(); l=l if len(l)<=40 else l[:30]+[f'# ... {len(l)-32} more lines ...']+l[-2:]; return '\n'.join(x if len(x)<=400 else x[:400]+' ...' for x in l)
def info(src,U):
    t=ast.parse(src); mine={u['name'] for u in U}; F=dict(E.funcs(src)); nodes=[F[q] for q in mine if q in F]; use=set().union(*map(names,nodes)); at=set().union(*map(attrs,nodes)); flat=[]
    def top(b):
        for n in b:
            if isinstance(n,(ast.If,ast.Try)): top(n.body+getattr(n,'orelse',[])+[x for h in getattr(n,'handlers',[]) for x in h.body])
            else: flat.append(n)
    top(t.body); A=[n for n in flat if isinstance(n,(ast.Assign,ast.AnnAssign,ast.AugAssign)) and tg(n)]; ch=True; pick=set()
    while ch:                                         # also what the shown constants are built from
        ch=False
        for i,n in enumerate(A):
            if i not in pick and tg(n)&use: pick.add(i); use|=names(n); ch=True
    o=[cut(ast.get_source_segment(src,A[i])) for i in sorted(pick)]
    def sig(n,q): s=ast.get_source_segment(src,n).split('\n'); e=n.body[0].lineno-n.lineno; h='\n'.join(s[:e]) if e>0 else s[0]; return h.rstrip()+(' ...' if h.rstrip().endswith(':') else '')
    for n in flat:
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in use and n.name not in mine: o.append(sig(n,n.name))
    def cl(b,q):
        for n in b:
            if not isinstance(n,ast.ClassDef): continue
            p='.'.join(q+[n.name]); L=[]
            if any(m.rsplit('.',1)[0]==p for m in mine if '.' in m):
                for m in n.body:
                    if isinstance(m,(ast.Assign,ast.AnnAssign)) and tg(m)&(at|use): L.append(cut(E.textwrap.dedent(' '*m.col_offset+ast.get_source_segment(src,m))))
                    if isinstance(m,(ast.FunctionDef,ast.AsyncFunctionDef)) and m.name in at and f'{p}.{m.name}' not in mine: L.append(E.textwrap.dedent(' '*m.col_offset+sig(m,m.name)))
            if L: o.append(f'class {p}:\n'+E.textwrap.indent('\n'.join(L),'    '))
            cl(n.body,q+[n.name])
    cl(t.body,[]); return '\n'.join(o)
if __name__=='__main__':
    O=[]; c=collections.Counter(); M={}
    for n,u in U0.items():
        if u['state']: s=pickle.load(open(S2.get(n,u['state']),'rb')); news,olds,repo=s['news'],s['olds'],s['rec']['repo']
        else: r=CD[n]; d=f"{r['W']}/repos/{r['project']}"; news={f:G.gshow(d,r['fix'],f) for f in r['src']}; olds={f:G.gshow(d,r['parent'],f) for f in r['src']}; news={f:x for f,x in news.items() if x and olds[f] and G.okparse(x) and G.okparse(olds[f]) and G.dump(x)!=G.dump(olds[f])}; olds={f:olds[f] for f in news}; repo=r['repo']
        U,_=E.units(news,olds); assert E.prompt(repo,'speed',news,U)==OLD[n+'|speed']['prompt'],n
        I={f:info(news[f],[x for x in U if x['file']==f]) for f in dict.fromkeys(x['file'] for x in U)}; c['with extra code' if any(I.values()) else 'same prompt']+=1; M[n]=sum(v.count('\n')+1 for v in I.values() if v)
        if not any(I.values()): continue
        for t in E.TASKS:
            p=OLD[n+'|'+t]['prompt']
            for f,v in I.items():
                if v: a=f'## File {f}\n\nImports of the file, only for information:\n```\n'; i=p.index(a); j=p.index('\n```\n',i+len(a))+5; p=p[:j]+f'\nOther code of the file that the functions use, only for information:\n```python\n{v}\n```\n'+p[j:]
            k='Do not write anything after the last code block.\n'; assert p.count(k)==1; p=p.replace(k,k+NOTE); O.append(dict(name=n+'|'+t,project=n.rsplit('_',1)[0],prompt=p))
    open('/home/claude/p10/prompts_edits2.jsonl','w').write('\n'.join(map(json.dumps,O))+'\n'); print(c,len(O),'prompts; extra lines median',sorted(M.values())[len(M)//2],'max',max(M.values())); L=sorted(len(o['prompt']) for o in O); print('chars',L[len(L)//2],L[-1])
