"""runs one version of a package on a pool of inputs. usage: runner.py HARNESS LIBDIR POOL.json [VARIANT.json {path:source}] ; COV=1 records lines/branches of functions in the package"""
import sys,json,os,signal,importlib.machinery as M,importlib.util as U
h,lib,pool=sys.argv[1:4]; var=json.load(open(sys.argv[4])) if len(sys.argv)>4 else {}
sys.dont_write_bytecode=True; sys.path.insert(0,lib)
if var:
    g=M.SourceFileLoader.get_data; ps=M.SourceFileLoader.path_stats
    M.SourceFileLoader.get_data=lambda s,p:(var[os.path.realpath(p)].encode() if os.path.realpath(p) in var else g(s,p))
    def st(s,p):
        if os.path.realpath(p) in var: raise OSError
        return ps(s,p)
    M.SourceFileLoader.path_stats=st
import builtins,rcw_rt; builtins.__dict__.update({k:v for k,v in vars(rcw_rt).items() if k.startswith('_w_')})
sp=U.spec_from_file_location('harness',h); H=U.module_from_spec(sp); real=os.dup(1); os.dup2(2,1)
class TO(Exception): pass
def al(*a): raise TO
signal.signal(signal.SIGALRM,al); out={}
def out_(o): os.write(real,json.dumps(o).encode()); os._exit(0)
try:
    signal.alarm(60); sp.loader.exec_module(H); getattr(H,'setup',lambda:None)(); signal.alarm(0)
except BaseException as e: out_({'error':repr(e)[:200]})
P=json.load(open(pool)); L=os.path.realpath(lib); res=[]; cov=[]
def one(x):
    try:
        signal.setitimer(signal.ITIMER_REAL,getattr(H,'TIMEOUT',3)); r=bool(H.accept(H.decode(x) if hasattr(H,'decode') else x)); return 1 if r else 0
    except TO: return 2
    except BaseException as e: return 0
    finally: signal.setitimer(signal.ITIMER_REAL,0)
if os.environ.get('COV'):
    cache={}; [one(x) for x in P[:3]]
    for x in P:
        S=set()
        def tr(f,e,a):
            fn=f.f_code.co_filename; k=cache.get(fn)
            if k is None: k=cache[fn]=os.path.realpath(fn).startswith(L)
            if not k: return None
            last=[0]; key=(os.path.relpath(os.path.realpath(fn),L),f.f_code.co_qualname,f.f_code.co_firstlineno); S.add((*key,0,f.f_lineno))
            def loc(f,e,a):
                if e=='line': S.add((*key,last[0],f.f_lineno)); last[0]=f.f_lineno
                return loc
            return loc
        sys.settrace(tr); r=one(x); sys.settrace(None); res.append(r); cov.append(sorted(S))
    out_({'res':res,'cov':cov})
B=[one(x) for x in getattr(H,'BENIGN',[])]
if B and not all(B): out_({'error':'benign refused','benign':B})
out_({'res':[one(x) for x in P]})
