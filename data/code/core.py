import sys; sys.path.insert(0,'/home/claude/p5/fg'); sys.path.insert(0,'/home/claude/p5')
import ast,json,glob,pickle,itertools,collections,math,os,warnings; warnings.filterwarnings('ignore')
import atoms as T
from pyflakes import checker,messages
def attrs(files):
    b=set();u=set()
    for f,s in files.items():
        for n in ast.walk(ast.parse(s)):
            if isinstance(n,ast.ClassDef):
                for x in n.body:
                    if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)): b.add(x.name)
                    elif isinstance(x,ast.Assign): b|={t.id for t in x.targets if isinstance(t,ast.Name)}
                    elif isinstance(x,ast.AnnAssign) and isinstance(x.target,ast.Name): b.add(x.target.id)
            elif isinstance(n,ast.Attribute):
                if isinstance(n.ctx,ast.Store): b.add(n.attr)
                elif isinstance(n.value,ast.Name) and n.value.id in('self','cls'): u.add(n.attr)
    return b,u
BASE={}
def undefined(files):
    """names or own attributes that are used but no longer defined"""
    o=set()
    try: b,u=attrs(files)
    except SyntaxError: return None
    o|={('attribute',x) for x in u-b}
    for f,s in files.items():
        try: t=ast.parse(s)
        except SyntaxError: return None
        for m in checker.Checker(t,f).messages:
            if isinstance(m,(messages.UndefinedName,messages.UndefinedLocal,messages.UndefinedExport)): o.add((f,m.message_args[0]))
    return o
def states():
    S={}
    for f in glob.glob('/home/claude/p2/work/rec/*/state.pkl')+glob.glob('/home/claude/p3/work1/rec/*/state.pkl'):
        try: s=pickle.load(open(f,'rb')); S[s['rec']['fix']]=s
        except Exception: pass
    return S
def load(exh=True):
    ST=states(); out=[]
    for f in sorted(glob.glob('/home/claude/p4/lat/*.json')):
        R=json.load(open(f)); st=ST.get(R['fix'])
        if not st or (exh and (not R['exhaustive'] or R.get('truncated'))): continue
        A=T.atoms(st['olds'],st['news']); b0=undefined(st['news']) or set(); R['sig']={():0}; R['tau']={():0}; R['inv']=0; R['hit']={():frozenset()}; R['failset']={():frozenset()}
        for q in R['v']:
            s=tuple(q['s']); u=undefined(T.build(st['news'],[A[i] for i in s])) if q.get('parse') else None
            if u is None or u-b0: R['inv']+=1; continue
            R['sig'][s]=int(bool(q['hit'])); R['tau'][s]=int(q['nfail']>0); R['hit'][s]=frozenset(q['hit']); R['failset'][s]=frozenset(q['fail'])
        out.append(R)
    return out
def viol(D):
    n=v=0; bad=[]
    for s in D:
        if not D[s]: continue
        for u in D:
            if len(u)>len(s) and set(s)<set(u):
                n+=1
                if not D[u]: v+=1; bad.append((s,u))
    return n,v,bad
if __name__=='__main__':
    t=collections.Counter()
    for R in load():
        n1,v1,b1=viol(R['sig']); n2,v2,b2=viol(R['tau']); t.update(ns=n1,vs=v1,nt=n2,vt=v2); V=[s for s in R['sig'] if s]
        mins=[s for s in V if R['sig'][s] and not any(R['sig'][u] for u in V if set(u)<set(s))]
        sil=[s for s in V if R['sig'][s] and not R['tau'][s]]
        print(f"{R['project']:19}{R['cve'][:16]:17}k={R['k']} valid {len(V)}/{2**R['k']-1} min relapse {mins} missed {[s for s in mins if not R['tau'][s]]} viol sigma {v1}/{n1} tau {v2}/{n2} silent {len(sil)}/{sum(R['sig'].values())}",b1[:2],b2[:2])
    print(dict(t))
