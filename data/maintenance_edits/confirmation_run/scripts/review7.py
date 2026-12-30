"""compact view: syntax trees without docstrings, only changed statements. same rule for what is read as review6.py"""
import sys,os,json,pickle,ast,difflib,collections
A=['qwen38-flash-next','nemotron35-30b','granite33-8b']; B=['gptoss-120b-chain','qwen38-27b-chain','dsv4-flash-chain','glm53-flash-chain']
def norm(s):
    t=ast.parse(s)
    for n in ast.walk(t):
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Module)) and n.body and isinstance(n.body[0],ast.Expr) and isinstance(n.body[0].value,ast.Constant) and isinstance(n.body[0].value.value,str): n.body=n.body[1:] or [ast.Pass()]
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)): n.returns=None
        if isinstance(n,ast.arg): n.annotation=None
    return ast.unparse(t).splitlines()
def dd(a,b,c,w=150): return '\n'.join(l[:w] for l in list(difflib.unified_diff(norm(a),norm(b),n=c,lineterm=''))[2:] if l.strip('+- ') and not l.startswith('@@'))
U=json.load(open('units.json')); [U[q].update(state=v) for q,v in json.load(open('state2.json')).items()]
def items(n,later=False):
    Q=collections.OrderedDict()
    for m in A+B:
        r=pickle.load(open(f'res/{m}/{n}.pkl','rb')); E=r['edits']; first={}
        for x in sorted(E,key=lambda x:(x['seed'],x['task'])):
            if not(x.get('hits') and x['hits']&r['FB']): continue
            f=x.get('files') or E[x['same_as']]['files']
            if m in B:
                if (x['seed'] in first)!=later: first.setdefault(x['seed'],1); continue
                first[x['seed']]=1
            elif later: continue
            Q.setdefault(tuple(sorted(f.items())),[[],x['hits']&r['FB'],len(r['FB'])])[0].append(f"{m[:9]}{'C' if m in B else ''}|{x['task']}|{x['seed']}")
    return Q
if __name__=='__main__':
    for n in sys.argv[2].split(','):
        S0=pickle.load(open(U[n]['state'],'rb')); news,olds=S0['news'],S0['olds']; print('########',n); [print('FIX',q,'\n'+dd(olds[q],news[q],1)[:1800]) for q in news]
        T=open(f'read6/{n}.txt').read() if os.path.exists(f'read6/{n}.txt') else ''
        for i,(f,(who,h,k)) in enumerate(items(n,sys.argv[1]=='later').items()):
            f=dict(f); print(f'== E{i}',*who,f'{len(h)}/{k}'); [print(dd(news[q],f[q],0)[:1150]) for q in news if f[q]!=news[q]]
            if sys.argv[1]!='later' and f'## E{i} ' in T: print(T.split(f'## E{i} ')[1].split('INPUT ')[1].split('\n## ')[0][:400])
