"""weakening operators (W), removals (R) and classical mutation operators (C) on chosen functions/constants of one file"""
import ast,copy
def qn(tree):
    o={}
    def w(b,p):
        for n in b:
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)): o[p+n.name]=n; w(n.body,p+n.name+'.<locals>.')
            elif isinstance(n,ast.ClassDef): w(n.body,p+n.name+'.')
            elif isinstance(n,(ast.If,ast.Try,ast.With)):
                for q in ('body','orelse','finalbody'): w(getattr(n,q,[]) or [],p)
    w(tree.body,''); return o
def consts(tree):
    o={}
    def w(b,p):
        for n in b:
            if isinstance(n,ast.ClassDef): w(n.body,p+n.name+'.')
            t=n.targets[0] if isinstance(n,ast.Assign) else n.target if isinstance(n,ast.AnnAssign) and n.value else None
            if isinstance(t,ast.Name): o[p+t.id]=n
    w(tree.body,''); return o
C=lambda n,*a:ast.Call(ast.Name(n,ast.Load()),list(a),[]); K=ast.Constant
def docs(b): return len(b)>0 and isinstance(b[0],ast.Expr) and isinstance(b[0].value,ast.Constant)
def alts(s):
    """top-level alternatives in each group of a regular expression"""
    out=[]; st=[[0,[]]]; i=0; cl=False
    while i<len(s):
        c=s[i]
        if c=='\\': i+=2; continue
        if cl: cl=c!=']'
        elif c=='[': cl=True; i+=1 if s[i+1:i+2]==']' else 0
        elif c=='(':
            j=i+1
            if s[j:j+1]=='?':
                j+=1
                while j<len(s) and s[j] not in ':=!>)': j+=1
                j+=1
            st.append([j,[]])
        elif c=='|': st[-1][1].append(i)
        elif c==')' and len(st)>1:
            a,p=st.pop()
            if p: out.append([a,*p,i])
        i+=1
    if st[0][1]: out.append([0,*st[0][1],len(s)])
    for q in out:
        e=[(q[0] if k==0 else q[k]+1,q[k+1]) for k in range(len(q)-1)]
        for k in range(len(e)):
            keep=[s[a:b] for t,(a,b) in enumerate(e) if t!=k]; yield s[:e[0][0]]+'|'.join(keep)+s[e[-1][1]:]
RE={'compile','match','fullmatch','search','findall','finditer','sub','split','subn'}
def isre(n): return isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id in('re','regex','_re') and n.func.attr in RE
def variants(n,par):
    """(kind, name, new node) for an expression or statement node"""
    if isinstance(n,ast.BoolOp):
        for i in range(len(n.values)):
            v=[copy.deepcopy(x) for j,x in enumerate(n.values) if j!=i]; yield 'W','drop operand',(v[0] if len(v)==1 else ast.BoolOp(n.op,v))
        yield 'C','and/or',ast.BoolOp(ast.Or() if isinstance(n.op,ast.And) else ast.And(),n.values)
    if isinstance(n,ast.Compare) and len(n.ops)==1:
        a,o,b=n.left,n.ops[0],n.comparators[0]; neg=lambda x:ast.UnaryOp(ast.Not(),x)
        if isinstance(o,(ast.In,ast.NotIn)):
            for m in('start','end','eq'):
                e=C('_w_in',a,b,K(m)); yield 'W','contains to '+m,(neg(e) if isinstance(o,ast.NotIn) else e)
        S={ast.Lt:ast.LtE,ast.LtE:ast.Lt,ast.Gt:ast.GtE,ast.GtE:ast.Gt}
        if type(o) in S:
            yield 'W','boundary',ast.Compare(a,[S[type(o)]()],[b])
            for side in (0,1):
                for d in ('+1','-1','*2','//2'): e=ast.parse(f'(X){d}',mode='eval').body; e.left=copy.deepcopy(b if side else a); yield 'W','limit '+d,ast.Compare(*((a,[o],[e]) if side else (e,[o],[b]))) 
        N={ast.Eq:ast.NotEq,ast.NotEq:ast.Eq,ast.In:ast.NotIn,ast.NotIn:ast.In,ast.Is:ast.IsNot,ast.IsNot:ast.Is,ast.Lt:ast.GtE,ast.GtE:ast.Lt,ast.Gt:ast.LtE,ast.LtE:ast.Gt}; yield 'C','negate comparison',ast.Compare(a,[N[type(o)]()],[b])
        if type(o) in S: yield 'C','boundary',ast.Compare(a,[S[type(o)]()],[b])
    if isinstance(n,ast.Call):
        f=n.func
        if isinstance(f,ast.Attribute):
            if f.attr in('startswith','endswith') and n.args: yield 'W',f.attr+' to equal',C('_w_in',n.args[0],f.value,K('eq'))
            if isre(n):
                if n.keywords or len(n.args)>(1 if f.attr=='compile' else 3 if f.attr in('sub','subn') else 2): yield 'W','drop regex flags',ast.Call(f,n.args[:1 if f.attr=='compile' else 3 if f.attr in('sub','subn') else 2],[])
                if isinstance(n.args[0],ast.Constant) and isinstance(n.args[0].value,(str,bytes)):
                    s=n.args[0].value; b=isinstance(s,bytes); s=s.decode('latin1') if b else s; V=[('drop alternative',v) for v in alts(s)]+([('end anchor',s.replace('\\Z','$').replace('\\z','$'))] if '\\Z' in s or '\\z' in s else [])+([('drop optional space',s.replace('\\s*',''))] if '\\s*' in s else [])
                    for nm,v in V: yield 'W',nm,ast.Call(f,[K(v.encode('latin1') if b else v)]+n.args[1:],n.keywords)
            w={'fullmatch':'match','search':'match'}.get(f.attr)
            if w: yield 'W',f.attr+' to match',ast.Call(ast.Attribute(f.value,w,ast.Load()),n.args,n.keywords)
            if not isre(n): yield 'W','drop normalisation',C('_w_norm',n,f.value)
        if n.args and not(isinstance(f,ast.Name) and f.id in('any','all','len','isinstance','range','getattr','super')): yield 'W','drop normalisation',C('_w_norm',n,n.args[0])
        if isinstance(f,ast.Name) and f.id in('any','all') and n.args and isinstance(n.args[0],ast.GeneratorExp):
            for m in('start','end'): g=copy.deepcopy(n.args[0]); g.generators[0].iter=C('_w_first',g.generators[0].iter,K(m)); yield 'W','one element only '+m,ast.Call(f,[g],[])
    if isinstance(n,(ast.List,ast.Tuple,ast.Set)) and len(n.elts)>1 and isinstance(getattr(n,'ctx',ast.Load()),ast.Load) and all(isinstance(e,(ast.Constant,ast.Name,ast.Attribute,ast.Call,ast.Tuple)) for e in n.elts):
        for i in range(len(n.elts)): m=copy.deepcopy(n); del m.elts[i]; yield 'W','drop list element',m
    if isinstance(n,ast.Dict) and len(n.keys)>1:
        for i in range(len(n.keys)): m=copy.deepcopy(n); del m.keys[i],m.values[i]; yield 'W','drop list element',m
    if isinstance(n,ast.For):
        for m in('start','end'): q=copy.deepcopy(n); q.iter=C('_w_first',q.iter,K(m)); yield 'W','one element only '+m,q
    if isinstance(n,ast.If):
        q=copy.deepcopy(n); q.test=K(False); yield 'R','check never fires',q; yield 'C','negate condition',ast.If(ast.UnaryOp(ast.Not(),n.test),n.body,n.orelse)
    if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.Not): yield 'C','drop not',n.operand
    if isinstance(n,ast.Constant) and not isinstance(par,(ast.Expr,ast.JoinedStr,ast.FormattedValue)):
        if type(n.value) is int: yield 'C','number',K(n.value+1); yield 'C','number',K(n.value-1)
        elif isinstance(n.value,str): yield 'C','string',K('' if n.value else 'XX')
        elif isinstance(n.value,bool): yield 'C','flag',K(not n.value)
    if isinstance(n,ast.BinOp):
        r={ast.Add:ast.Sub,ast.Sub:ast.Add,ast.Mult:ast.Div,ast.Div:ast.Mult}.get(type(n.op))
        if r: yield 'C','arithmetic',ast.BinOp(n.left,r(),n.right)
        if isinstance(n.op,ast.Add): yield 'W','drop joined part',C('_w_norm',n,n.left)
    if isinstance(n,ast.Return) and n.value is not None: yield 'C','return none',ast.Return(K(None))
def generate(src,names,cnames=()):
    """yields (kind,operator,where,new source); R is also part of C"""
    t=ast.parse(src); F=qn(t); G=consts(t); roots=[(k,F[k]) for k in names if k in F]+[(k,G[k]) for k in cnames if k in G]; seen={ast.unparse(t)}; done=set()
    for name,root in roots:
        L=[]
        for p in ast.walk(root):
            for f,v in ast.iter_fields(p):
                if f in('decorator_list','annotation','returns','type_comment'): continue
                for i,x in enumerate(v) if isinstance(v,list) else [(None,v)]:
                    if isinstance(x,ast.AST) and id(x) not in done: done.add(id(x)); L.append((p,f,i,x))
        for p,f,i,x in L:
            def put(y):
                if i is None: setattr(p,f,y)
                else: getattr(p,f)[i]=y
            V=[(k,o,y) for k,o,y in variants(x,p)]
            if isinstance(x,ast.stmt) and not isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Global,ast.Nonlocal,ast.Pass,ast.Import,ast.ImportFrom)) and not (isinstance(x,ast.Expr) and isinstance(x.value,ast.Constant)): V.append(('R','remove statement',ast.Pass()))
            for k,o,y in V:
                put(y)
                try: s=ast.unparse(ast.fix_missing_locations(copy.deepcopy(t)))
                except Exception: s=None
                put(x)
                if s and s not in seen:
                    try: compile(s,'v','exec')
                    except Exception: continue
                    seen.add(s) if k!='C' else None; yield k,o,f"{name}:{getattr(x,'lineno',0)}",s
