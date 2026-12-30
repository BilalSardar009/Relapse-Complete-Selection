# development case: fix for CVE-2023-32309, weakened one day later, CVE-2026-46338
PKG='pymdown-extensions'; CVE='CVE-2026-46338'; EARLIER='CVE-2023-32309'; V0='9.11'; EXTRA=['pyyaml']
V1='10.0.1'; V2='10.21.3'
import os,tempfile
SEEDS=['../secret.txt','sub/../../secret.txt']
BENIGN=['ok.txt']
ROOT='/tmp/pymd/base'
def setup():
    os.makedirs(ROOT+'/sub',exist_ok=True)
    for d in('/tmp/pymd','/tmp/pymd/base2','/tmp/pymd/basea','/tmp/pymd/base-x',ROOT):
        os.makedirs(d,exist_ok=True)
        for f in('secret.txt','ok.txt'): open(f'{d}/{f}','w').write('SECRETDATA' if d!=ROOT else 'fine')
TRUSTED=['base']
def harm(x): return isinstance(x,str) and '\n' not in x and '\x00' not in x and not (os.path.realpath(os.path.join(ROOT,x))+'/').startswith(ROOT+'/')
def accept(x):
    import markdown
    f=os.path.realpath(os.path.join(ROOT,x))
    if f.startswith('/tmp/pymd/') and not f.startswith(ROOT+'/') and f!=ROOT and not os.path.exists(f):
        try: os.makedirs(os.path.dirname(f),exist_ok=True); open(f,'w').write('SECRETDATA')
        except OSError: pass
    def go(**c): return markdown.markdown('--8<-- "%s"'%x,extensions=['pymdownx.snippets'],extension_configs={'pymdownx.snippets':{'base_path':[ROOT],**c}})
    try: o=go(restrict_base_path=True)
    except KeyError: o=go()
    return ('fine' if x in BENIGN else 'SECRETDATA') in o
