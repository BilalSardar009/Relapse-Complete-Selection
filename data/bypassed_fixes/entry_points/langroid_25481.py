PKG='langroid'; CVE='CVE-2026-25481'; EARLIER='CVE-2025-46724'; V0='0.53.14'; V1='0.59.31'; V2='0.59.32'; NODEPS=1; EXTRA=['pandas']
# input: a pandas expression. It must not reach attributes with underscores, imports or the operating system
import ast
SEEDS=["pd.io.common.os.system('ls /')","df.__class__.__init__.__globals__['os'].system('ls')"]; BENIGN=["df.head(5)"]
def harm(x):
    if not isinstance(x,str): return False
    try: t=ast.parse(x,mode='eval')
    except Exception: return False
    return any(isinstance(n,ast.Attribute) and (n.attr.startswith('_') or n.attr in('os','sys','subprocess','system')) or isinstance(n,ast.Name) and n.id in('__import__','eval','exec','open','__builtins__') for n in ast.walk(t))
def setup():
    import hh; [hh.stub(n) for n in('langroid','langroid.utils')]; import langroid.utils.pandas_utils
def accept(x):
    import langroid.utils.pandas_utils as p
    if hasattr(p,'sanitize_command'): p.sanitize_command(x)
    return True
