PKG='pyyaml'; CVE='CVE-2019-20477'; EARLIER='CVE-2017-18342'; V0='3.13'; V1='5.1.2'; V2='5.2b1'; PY='3.8'
# input: a YAML text read with the default loader. It must not start a program. The functions that start programs are replaced by recorders
SEEDS=['!!python/object/new:os.system [echo x]','!!python/object/apply:os.system [echo x]','!!python/object/new:subprocess.Popen [[echo, x]]']; BENIGN=[]
RUN=[]
def harm(x): return isinstance(x,str)
def setup():
    import os,subprocess
    os.system=lambda *a,**k:RUN.append(a) or 0
    class Popen:
        def __new__(c,*a,**k): RUN.append(a); return object.__new__(c)
        def __init__(s,*a,**k): RUN.append(a)
    subprocess.Popen=Popen
def accept(x):
    import yaml; del RUN[:]
    try: yaml.load(x,Loader=yaml.FullLoader) if hasattr(yaml,'FullLoader') else yaml.load(x)
    except Exception: pass
    return bool(RUN)
