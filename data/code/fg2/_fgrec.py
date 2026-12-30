# recorder: injected into patched functions; logs which test reached them and with which arguments
import os, io, pickle, threading, functools, inspect, hashlib, importlib, types, weakref
_LK=(type(threading.Lock()),type(threading.RLock()))
class _P(pickle.Pickler):
    def reducer_override(self,o):
        if isinstance(o,_LK[0]): return threading.Lock,()
        if isinstance(o,_LK[1]): return threading.RLock,()
        if isinstance(o,types.ModuleType): return importlib.import_module,(o.__name__,)
        if isinstance(o,(weakref.WeakValueDictionary,weakref.WeakKeyDictionary)): return type(o),()
        return NotImplemented
def _dumps(x):
    f=io.BytesIO(); _P(f,4).dump(x); return f.getvalue()
_D=os.environ.get('FG_REC'); _CAP=int(os.environ.get('FG_CAP','1200')); _PT=int(os.environ.get('FG_PER_TEST','4')); _L=threading.RLock()
_seen=set(); _n={}; _h=set(); _busy=threading.local()
def _log(fn,a,k):
    if not _D or getattr(_busy,'v',False): return
    _busy.v=True
    try:
        key=(fn.__module__,fn.__qualname__); t=os.environ.get('PYTEST_CURRENT_TEST','?').rsplit(' (',1)[0]
        with _L:
            if (key,t) not in _seen:
                _seen.add((key,t))
                with open(_D+'/tests.txt','a') as f: f.write('\t'.join([*key,t.replace('\n',' ')])+'\n')
            if _n.get(key,0)>=_CAP or _n.get((key,t),0)>=_PT or '<locals>' in key[1]: return
            try: b=_dumps((a,k))
            except Exception:
                with open(_D+'/unpicklable.txt','a') as f: f.write('\t'.join(key)+'\n')
                return
            h=hashlib.sha1(repr(key).encode()+b).digest()
            if len(b)>2500000 or h in _h: return
            _h.add(h); _n[key]=_n.get(key,0)+1; _n[(key,t)]=_n.get((key,t),0)+1
            with open(_D+'/args.pkl','ab') as f: pickle.dump((*key,b,t),f,protocol=4)
    except Exception: pass
    finally: _busy.v=False
def _mat(a,k):
    # generator arguments cannot be stored: turn them into lists for the log and hand a fresh iterator to the function
    g=lambda x: list(x) if isinstance(x,types.GeneratorType) else x
    if not any(isinstance(x,types.GeneratorType) for x in (*a,*k.values())): return a,k,a,k
    a2=tuple(g(x) for x in a); k2={q:g(x) for q,x in k.items()}
    return a2,k2,tuple(iter(y) if isinstance(x,types.GeneratorType) else y for x,y in zip(a,a2)),{q:iter(k2[q]) if isinstance(k[q],types.GeneratorType) else k2[q] for q in k}
def rec(fn):
    if not inspect.isfunction(fn): return fn
    if inspect.iscoroutinefunction(fn):
        @functools.wraps(fn)
        async def w(*a,**k): _log(fn,a,k); return await fn(*a,**k)
    else:
        @functools.wraps(fn)
        def w(*a,**k):
            if getattr(_busy,'v',False): return fn(*a,**k)
            a1,k1,a2,k2=_mat(a,k); _log(fn,a1,k1); return fn(*a2,**k2)
    return w
