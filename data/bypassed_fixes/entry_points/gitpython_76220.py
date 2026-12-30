PKG='gitpython'; CVE='CVE-2026-76220'; EARLIER='GHSA-r9mr-m37c-5fr3'; V0='3.1.53'; V1='3.1.57'; V2='3.1.58'; EXTRA=['gitdb']
# input: keyword arguments of clone and the setting split_single_char_options
SEEDS=[{'kw':{'n':'--upload-pack=touch /tmp/x'},'split':True},{'kw':{'v':'--config=a.b=c'},'split':True}]; BENIGN=[{'kw':{'depth':1,'b':'main'},'split':True}]
from importlib.machinery import SourceFileLoader as _L
import os
_g=_L('g67325',os.path.join(os.path.dirname(os.path.abspath(__file__)),'gitpython_67325.py')).load_module()
def argv(x):
    o=[]
    for k,v in x['kw'].items():
        for v in v if isinstance(v,list) else [v]:
            if v is None or v is False: continue
            if len(k)==1: o+=['-'+k] if v is True else ['-'+k,str(v)] if x['split'] else [f'-{k}{v}']
            else: o+=['--'+k.replace('_','-')] if v is True else [f"--{k.replace('_','-')}={v}"]
    return o
def harm(x):
    if not(isinstance(x,dict) and isinstance(x.get('kw'),dict) and isinstance(x.get('split'),bool)): return False
    A=argv(x); i=0
    while i<len(A):
        t=A[i]; i+=1
        if '\x00' in t: return False
        if t.startswith('--'):
            n=t[2:].split('=',1)[0]
            if n and _g.harm(n) and len(n)>1 and '_' not in n: return True
        elif t.startswith('-') and len(t)>1:
            for j,c in enumerate(t[1:],1):
                if c in 'uc': return True
                if c in 'objf':
                    if j==len(t)-1: i+=1
                    break
                if c not in '46lnqsv': return False
        else: return False      # first positional argument
    return False
def accept(x):
    from git import Git,Repo; import inspect
    kw=x['kw']; p=inspect.signature(Git._option_candidates).parameters
    o=Git._option_candidates([],kw,**({'split_single_char_options':x['split']} if 'split_single_char_options' in p else {}))
    Git.check_unsafe_options(options=o,unsafe_options=Repo.unsafe_git_clone_options); return True
