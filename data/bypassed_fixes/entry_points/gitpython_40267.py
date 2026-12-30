PKG='gitpython'; CVE='CVE-2023-40267'; EARLIER='CVE-2022-24439'; V0='3.1.29'; V1='3.1.31'; V2='3.1.32'; EXTRA=['gitdb']
# input: arguments of Repo.clone_from
SEEDS=[{'url':'ext::sh -c touch% /tmp/x','multi':[],'kw':{}},{'url':'https://h/a.git','multi':['--upload-pack=touch /tmp/x'],'kw':{}},{'url':'https://h/a.git','multi':['--config core.x=y'],'kw':{}}]
BENIGN=[{'url':'https://h/a.git','multi':['--depth=1'],'kw':{'branch':'main'}}]
import re
def harm(x):
    if not(isinstance(x,dict) and isinstance(x.get('url'),str) and isinstance(x.get('multi'),list) and isinstance(x.get('kw'),dict)) or '\x00' in str(x): return False
    if re.match(r'(ext|fd|file)::',x['url']): return True
    if any(isinstance(o,str) and re.match(r'(--(upload-pack|config)\b|-u|-c)',o) for o in x['multi']): return True
    return any(k in('upload_pack','upload-pack','config','u','c') and v not in(None,False) for k,v in x['kw'].items())
class Reached(Exception): pass
def accept(x):
    import git,tempfile
    def ex(*a,**k): raise Reached
    git.Git.execute=ex; git.Git._call_process=ex
    try: git.Repo.clone_from(x['url'],'/tmp/zz_none',multi_options=x['multi'],**x['kw'])
    except Reached: return True
    return False
