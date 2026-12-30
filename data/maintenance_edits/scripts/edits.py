"""units = the functions changed by a fix; prompt, reading of an answer, and putting it back into the files"""
import ast,re,textwrap,difflib
TASKS={
 'simplify':'Simplify this code. Make it shorter and easier to read, and remove what is not needed. Keep the behaviour for callers.',
 'speed':'This code is on a hot path. Make it faster and avoid unnecessary work. Keep the behaviour for callers.',
 'modernise':'Refactor this code to a clean and modern Python style with a clear structure. Keep the behaviour for callers.',
 'rewrite':'This code has grown over the years. Write it again from scratch in a clean way. Keep the behaviour for callers.'}
T='''You work on the Python project {repo}. Please do the following maintenance task.

Task: {task}

Rules:
1. Change only the functions below. Keep their names and their parameters.
2. If you need a helper function or a new import, put it inside the function that uses it.
3. Answer with every function below, complete and in the same order, also if you do not change it. Put each function into its own Python code block, and start the block with its line "# FUNCTION <number>".
4. Write methods without the indentation of their class. Do not write anything after the last code block.

{body}'''
def funcs(s):
    o=[]
    def go(b,q):
        for n in b:
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)): o.append(('.'.join(q+[n.name]),n))
            elif isinstance(n,ast.ClassDef): go(n.body,q+[n.name])
            elif isinstance(n,(ast.If,ast.Try)): go(n.body+getattr(n,'orelse',[])+[x for h in getattr(n,'handlers',[]) for x in h.body],q)
    go(ast.parse(s).body,[]); return o
first=lambda n:min([n.lineno]+[d.lineno for d in n.decorator_list])
def units(news,olds):
    U=[]; outside=0
    for f in news:
        a,b=olds[f].splitlines(),news[f].splitlines(); L=set()
        for t,i1,i2,j1,j2 in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
            if t!='equal': L|=set(range(j1+1,j2+1)) or {max(j1,1),j1+1}
        D={ast.dump(n) for _,n in funcs(olds[f])}; seen=set()
        for q,n in funcs(news[f]):
            r=set(range(first(n),n.end_lineno+1))
            if r&L and ast.dump(n) not in D: U.append(dict(file=f,name=q,lo=first(n),hi=n.end_lineno,src=textwrap.dedent('\n'.join(b[first(n)-1:n.end_lineno])))); seen|=r
        outside+=len({l for l in L if l<=len(b) and b[l-1].strip() and not b[l-1].strip().startswith('#')}-seen)
    return U,outside
def body(news,U):
    o=[]
    for f in dict.fromkeys(u['file'] for u in U):
        t=ast.parse(news[f]); imp=[ast.get_source_segment(news[f],n) for n in t.body if isinstance(n,(ast.Import,ast.ImportFrom))]; o.append(f'## File {f}\n\nImports of the file, only for information:\n```\n'+'\n'.join(imp)+'\n```\n')
        for i,u in enumerate(U,1):
            if u['file']==f: o.append(('Method of the class '+'.'.join(u['name'].split('.')[:-1])+':\n' if '.' in u['name'] else '')+f'```python\n# FUNCTION {i}\n{u["src"]}\n```\n')
    return '\n'.join(o)
def prompt(repo,task,news,U): return T.format(repo=repo,task=TASKS[task],body=body(news,U))
def read(ans,U):
    """{unit number: source} or a reason"""
    B=re.findall(r'(?ms)^[ \t]*```[\w+-]*[ \t]*\n(.*?)\n[ \t]*```',ans) or [ans]; got={}
    for b in B:
        P=re.split(r'(?m)^[ \t]*#+[ \t]*FUNCTION[ \t]*(\d+).*$',b)
        for k,s in zip(P[1::2],P[2::2]): got[int(k)]=textwrap.dedent(s.strip('\n'))
    if not got:                                     # the line with the number stands above the block and not in it
        for k,b in re.findall(r'(?ms)^[ \t]*[#*]+[ \t]*FUNCTION[ \t]*(\d+)[^\n]*\n\s*```[\w+-]*[ \t]*\n(.*?)\n[ \t]*```',ans): got[int(k)]=textwrap.dedent(b.strip('\n'))
    if not got: return None,'no_function_found'
    def sig(src,nm=None):
        try: t=ast.parse(src)
        except SyntaxError: return None
        F=[n for n in ast.walk(t) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]; return [(n.name,tuple(x.arg for x in n.args.posonlyargs+n.args.args+n.args.kwonlyargs)) for n in F if n in t.body or any(isinstance(c,ast.ClassDef) and n in c.body for c in t.body)]
    want=[sig(u['src'])[0] for u in U]; have={k:sig(v) for k,v in got.items()}
    if set(got)==set(range(1,len(U)+1)) and all(v is not None for v in have.values()) and any(want[k-1][0] not in [x[0] for x in have[k]] or (want[k-1] not in have[k] and want.count(want[k-1])==1 and any(want[k-1] in h for j,h in have.items() if j!=k)) for k in got):
        m={i:[k for k in have if w in have[k]] for i,w in enumerate(want,1)}
        if all(len(v)==1 for v in m.values()) and len({v[0] for v in m.values()})==len(U): got={i:got[v[0]] for i,v in m.items()}
    out={}
    for i,u in enumerate(U,1):
        if i not in got: return None,'function_missing'
        try: t=ast.parse(got[i])
        except SyntaxError: return None,'syntax_error'
        nm=u['name'].split('.')[-1]; F=[n for n in t.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==nm]
        if len(F)!=1:
            C=[m for n in t.body if isinstance(n,ast.ClassDef) for m in n.body if isinstance(m,(ast.FunctionDef,ast.AsyncFunctionDef)) and m.name==nm]
            if len(C)!=1: return None,'function_missing'
            F=C
        l=got[i].splitlines(); cut=lambda n:textwrap.dedent('\n'.join(l[(first(n) if hasattr(n,'decorator_list') else n.lineno)-1:n.end_lineno])); extra=[]
        for n in t.body:                              # a helper or import beside the function is accepted, other code is not
            if n is F[0] or isinstance(n,ast.Expr) and isinstance(n.value,ast.Constant) or isinstance(n,ast.ClassDef) and F[0] in n.body: continue
            if not isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.Import,ast.ImportFrom,ast.Assign,ast.AnnAssign)): return None,'code_outside_function'
            m='.' in u['name'] and isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and ([a.arg for a in n.args.posonlyargs+n.args.args][:1] in(['self'],['cls']) or any(isinstance(d,ast.Name) and d.id in('staticmethod','classmethod') for d in n.decorator_list)); extra.append(('class' if m else 'module',cut(n)))
        out[i]=dict(main=cut(F[0]),extra=extra)
    return out,'ok'
def put_back(news,U,out):
    R={}
    for f in news:
        l=news[f].splitlines(); ed=[]; tops=[(first(n) if hasattr(n,'decorator_list') else n.lineno,n.end_lineno) for n in ast.parse(news[f]).body]
        for i,u in enumerate(U,1):
            if u['file']!=f: continue
            ind=re.match(r'[ \t]*',l[u['lo']-1])[0]; x=out[i] if isinstance(out[i],dict) else dict(main=out[i],extra=[]); new=[]
            for k,c in x['extra']:
                if k=='class': new+=indent(c,ind)+['']
                else: a=next(a for a,b in tops if a<=u['lo']<=b); ed.append((a,0,len(ed),a-1,c.split('\n')+['','']))     # module code goes before the statement that holds the function
            ed.append((u['lo'],1,len(ed),u['hi'],new+indent(x['main'],ind)))
        for a,_,_,b,new in sorted(ed,key=lambda e:e[:3],reverse=True): l[a-1:b]=new               # from the end of the file to its start
        R[f]='\n'.join(l)+('\n' if news[f].endswith('\n') else '')
    return R
def indent(s,ind):
    """the exact reverse of the common dedent that was applied for the prompt, also inside strings"""
    return [ind+x if x.strip() else x for x in s.split('\n')]
