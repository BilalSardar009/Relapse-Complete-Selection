"""Split the change v->f into atoms. Each atom reverts one part of the fix. Any subset can be reverted together."""
import ast,difflib,textwrap
def stmts_in(new_tree,lo,hi):
    """outermost statements lying completely inside lines lo..hi (1-based, inclusive); inserted functions/classes are opened up"""
    out=[]
    def go(body,depth):
        for s in body:
            a=min([s.lineno]+[d.lineno for d in getattr(s,'decorator_list',[])]); b=s.end_lineno
            if a>=lo and b<=hi:
                if isinstance(s,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                    go(s.body,depth+1)
                elif isinstance(s,ast.Expr) and isinstance(s.value,ast.Constant): pass
                else: out.append((a,b,s))
            elif not(b<lo or a>hi):
                for f in('body','orelse','finalbody'): go(getattr(s,f,[]) or [],depth+1)
                for h in getattr(s,'handlers',[]) or []: go(h.body,depth+1)
    go(new_tree.body,0); return out
def ok(s):
    try: ast.parse(s); return True
    except Exception: return False
def atoms(olds,news):
    """list of dict(file, lo, hi, repl): replace new lines lo..hi (0-based half open) by repl"""
    A=[]
    for f in news:
        a,b=olds[f].splitlines(True),news[f].splitlines(True); t=ast.parse(news[f])
        for tag,i1,i2,j1,j2 in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
            if tag=='equal': continue
            whole=dict(file=f,lo=j1,hi=j2,repl=''.join(a[i1:i2]),kind=tag); cand=[]
            if tag=='insert':
                for s,e,n in stmts_in(t,j1+1,j2):
                    ind=b[s-1][:len(b[s-1])-len(b[s-1].lstrip())]; cand.append(dict(file=f,lo=s-1,hi=e,repl=ind+'pass\n',kind=type(n).__name__))
            elif tag=='replace' and i2-i1==j2-j1 and i2-i1>1:
                cand=[dict(file=f,lo=j1+x,hi=j1+x+1,repl=a[i1+x],kind='line') for x in range(i2-i1) if a[i1+x].strip()!=b[j1+x].strip()]
                if not all(ok(build(news,[c])[f]) for c in cand): cand=[]
            elif tag=='replace':
                # keep the replaced part as one atom, split off complete statements that were only added
                ss=stmts_in(t,j1+1,j2)
                cand=[]
            use=[c for c in cand if ok(build(news,[c])[f])] if cand else []
            if use and len(use)>=1 and tag=='insert': A+=use
            elif use: A+=use
            else: A.append(whole)
    A=[x for x in A if any(l.strip() and not l.strip().startswith('#') for l in news[x['file']].splitlines()[x['lo']:x['hi']]) or x['repl'].strip()]
    B=[]
    for x in A:                                             # drop atoms without any effect on the program
        v=build(news,[x])[x['file']]
        try:
            if ast.dump(ast.parse(v))==ast.dump(ast.parse(news[x['file']])): continue
        except SyntaxError: pass
        B.append(x)
    return B
def build(news,S):
    out=dict(news)
    for f in {x['file'] for x in S}:
        L=news[f].splitlines(True)
        for x in sorted([x for x in S if x['file']==f],key=lambda x:-x['lo']): L[x['lo']:x['hi']]=[x['repl']] if x['repl'] else []
        out[f]=''.join(L)
    return out
