"""helpers for the entry points; nothing here knows a weakened version"""
import sys,types,os,importlib,ipaddress,socket,re
def stub(name,lib=None,**kw):
    """an empty package, so that a module below it can be imported without its heavy parent"""
    m=types.ModuleType(name); m.__path__=[os.path.join(p,*name.split('.')) for p in sys.path if os.path.isdir(os.path.join(p,*name.split('.')))]
    m.__dict__.update(kw); sys.modules[name]=m; return m
class _M(type):
    def __getattr__(c,n):
        if n.startswith('__'): raise AttributeError(n)
        return Any()
class Any(metaclass=_M):
    def __init__(s,*a,**k): pass
    def __call__(s,*a,**k): return Any()
    def __getattr__(s,n):
        if n.startswith('__'): raise AttributeError(n)
        return Any()
def fake(name,**kw):
    m=types.ModuleType(name); m.__dict__.update(kw); m.__getattr__=lambda n:(_ for _ in ()).throw(AttributeError(n)) if n.startswith('__') else Any; sys.modules[name]=m; return m
