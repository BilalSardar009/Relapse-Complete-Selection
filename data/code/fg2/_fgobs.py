# worker: "gen" mutates carved arguments, "run" replays inputs on whatever version is checked out and records observations
import linecache, sys, os, json, pickle, random, signal, re, hashlib, importlib, inspect, tempfile, io, copy, types, asyncio
from _fgrec import _dumps
T=float(os.environ.get('FG_T','1.0'))
class FGTimeout(BaseException): pass
class FGBlocked(PermissionError): pass
_on=False; _eff=[]
_BLOCK={'os.remove','os.rename','os.rmdir','os.mkdir','os.chmod','os.chown','os.link','os.symlink','os.truncate','subprocess.Popen','os.system','os.exec','os.posix_spawn','os.fork','os.kill','os.killpg','socket.connect','socket.bind','socket.getaddrinfo','socket.gethostbyname','shutil.rmtree','shutil.move','shutil.copyfile','ftplib.connect','smtplib.connect'}
def _hook(ev,args):
    global _on
    if not _on: return
    if ev=='open':
        p,mode,fl=(list(args)+[None]*3)[:3]
        if isinstance(p,int): return
        p=os.fsdecode(p) if isinstance(p,(str,bytes)) else repr(p)
        w=(isinstance(mode,str) and any(c in mode for c in 'wax+')) or (isinstance(fl,int) and fl&(os.O_WRONLY|os.O_RDWR|os.O_CREAT))
        if w or not (p.endswith(('.py','.pyc','.so')) or '/python3' in p):
            _eff.append(('write' if w else 'read',p[:200]))
            if w: raise FGBlocked('blocked')
    elif ev in _BLOCK:
        _eff.append((ev,re.sub(r'0x[0-9a-f]+','',repr(args))[:200])); raise FGBlocked('blocked')
sys.addaudithook(_hook)
_AD=re.compile(r'0x[0-9a-fA-F]{5,}|(?<![0-9A-Za-z])[0-9A-F]{9,}(?![0-9A-Za-z])|(?<=[\'"])[0-9A-F]{9,}')
def scrub(s): return _AD.sub('ADDR',s)
def canon(v,d=0):
    if v is None or isinstance(v,(bool,int)): 
        s=repr(v) if not isinstance(v,int) or v.bit_length()<4000 else 'bigint'; return s
    if isinstance(v,float): return '%.6g'%v
    if isinstance(v,(str,bytes,bytearray)):
        s=scrub(repr(v)); return s if len(s)<300 else f'{type(v).__name__}#{len(v)}#'+hashlib.sha1(s.encode('utf8','replace')).hexdigest()[:12]
    if d>3: return type(v).__name__
    if isinstance(v,dict): return '{'+','.join(sorted(canon(a,d+1)+':'+canon(b,d+1) for a,b in list(v.items())[:200]))+'}'
    if isinstance(v,(list,tuple)): return type(v).__name__+'('+','.join(canon(x,d+1) for x in v[:200])+f')#{len(v)}'
    if isinstance(v,(set,frozenset)): return 'set('+','.join(sorted(canon(x,d+1) for x in list(v)[:200]))+')'
    if isinstance(v,BaseException): return 'E:'+type(v).__name__
    if isinstance(v,type) or inspect.isroutine(v): return 'F:'+getattr(v,'__qualname__','?')
    dd=getattr(v,'__dict__',None)
    sl=[x for c in type(v).__mro__ for x in ([c.__dict__['__slots__']] if isinstance(c.__dict__.get('__slots__'),str) else (c.__dict__.get('__slots__') or ()))] if type(v).__module__!='builtins' else []
    if sl: dd={**(dd if isinstance(dd,dict) else {}),**{x:getattr(v,x,None) for x in sl if x not in('__dict__','__weakref__','parent')}}
    if isinstance(dd,dict): return type(v).__qualname__+'<'+','.join(f'{a}={canon(b,d+1)}' for a,b in sorted(dd.items(),key=lambda z:str(z[0]))[:60])+'>'
    return type(v).__qualname__+':'+scrub(repr(v))[:120] if type(v).__module__!='builtins' else type(v).__name__
def resolve(mod,qual):
    m=importlib.import_module(mod); o=m; own=None
    for p in qual.split('.'): own=o; o=inspect.getattr_static(o,p)
    if isinstance(o,(staticmethod,classmethod)): o=o.__func__
    if isinstance(o,property): o=o.fget
    return o
FIXN=set(json.loads(os.environ.get('FG_NAMES','[]')))
def observe(mod,qual,blob):
    global _on
    try: fn=resolve(mod,qual); a,k=pickle.loads(blob)
    except Exception as e: return {'kind':'incomparable','why':type(e).__name__+': '+str(e)[:80]}
    try: inspect.signature(fn).bind(*a,**k)
    except TypeError: return {'kind':'incomparable','why':'signature'}
    except Exception: pass
    _eff.clear(); r=None; exc=None; kind='ret'
    def al(*_): raise FGTimeout()
    signal.signal(signal.SIGALRM,al); random.seed(0)
    so,se=sys.stdout,sys.stderr; sys.stdout=io.StringIO(); sys.stderr=io.StringIO()
    try:
        signal.setitimer(signal.ITIMER_REAL,T,0.2); _on=True
        r=fn(*a,**k)
        if inspect.iscoroutine(r):
            _on=False; lp=asyncio.new_event_loop(); _on=True
            try: r=lp.run_until_complete(r)
            finally: _on=False; lp.close(); _on=True
        if isinstance(r,types.GeneratorType):
            out=[]
            for x in r:
                out.append(x)
                if len(out)>=2000: break
            r=out
    except FGTimeout: kind='timeout'
    except BaseException as e: kind='exc'; exc=e
    finally:
        _on=False
        for _ in range(3):
            try: signal.setitimer(signal.ITIMER_REAL,0); break
            except FGTimeout: pass
        sys.stdout,sys.stderr=so,se
    o={'kind':kind,'effects':sorted({e[0] for e in _eff})}
    if kind=='timeout': return {'kind':'timeout'}
    if exc is not None:
        if isinstance(exc,(NameError,ImportError)): return {'kind':'incomparable','why':type(exc).__name__}
        if isinstance(exc,AttributeError) and getattr(exc,'name',None) in FIXN: return {'kind':'incomparable','why':'fix-added attribute'}
        o['type']=type(exc).__name__; o['value']='-'
        # deliberate rejection = the exception comes from an explicit raise statement in Python code; an accidental crash inside a builtin is not protection
        try:
            tb=exc.__traceback__
            while tb.tb_next: tb=tb.tb_next
            o['raised']=bool(re.match(r'\s*(else:\s*|if .*:\s*)?raise\b',linecache.getline(tb.tb_frame.f_code.co_filename,tb.tb_lineno)))
        except Exception: o['raised']=False
    else:
        try: tr=bool(r)
        except Exception: tr='?'
        o['type']=f'{type(r).__name__}/{tr}'; o['value']=canon(r)
    try: o['state']=canon((a,k))
    except Exception: o['state']='?'
    o['eargs']=scrub(repr(sorted(set(_eff))))[:600]
    return o
TOK=['../','..\\','/','//','\\','\x00','\r\n','\n',' ','\t','%2e%2e/','%00','@','#','?','&',';',':','<','>','"',"'",'`','$','{','}','{{','(',')','[',']','=','.','-','_','__class__','__globals__','javascript:','http://evil.com','file:///etc/passwd','127.0.0.1','\u202e','A']
def gen(src,out,n,toks,seed,wsrc=None):
    R=random.Random(seed); al=toks; toks=TOK+[t for t in al if isinstance(t,str)]*2; ints=[0,1,-1,2,255,65536,2**31,10**6]+[t for t in al if isinstance(t,int)]
    S=[]; f=open(src,'rb')
    while True:
        try: S.append(pickle.load(f))
        except EOFError: break
    by={}
    for m,q,b,*_ in S: by.setdefault((m,q),[]).append(b)
    if wsrc:
        by={}
        for m,q,b,*_ in pickle.load(open(wsrc,'rb')): by.setdefault((m,q),[]).append(b)
    pool=[]; big=[x for x in al if type(x) is int and 40<x<1_500_000]
    def rn(t): return max(1,(R.choice(big)+R.choice([0,1,5]))//max(1,len(t))+1) if big and R.random()<.35 else R.choice([2,20,300,300,4000])
    def leaves(v,d,acc,obj):
        if isinstance(v,(str,bytes,int)) or v is None: acc.append(1)
        elif isinstance(v,(list,tuple)) and d<4:
            acc.append(1)
            for x in v[:20]: leaves(x,d+1,acc,obj)
        elif isinstance(v,dict) and d<4:
            acc.append(1)
            for x in list(v.values())[:20]: leaves(x,d+1,acc,obj)
        elif hasattr(v,'__dict__') and d<3 and not isinstance(v,type):
            for x in list(vars(v).values())[:20]: leaves(x,d+1,acc,obj)
        return acc
    def ms(s):
        t=R.choice(toks); i=R.randrange(len(s)+1); j=min(len(s),i+R.randrange(1,6)); c=R.randrange(13)
        if c==0: return s[:i]+t+s[i:]
        if c==1: return s+t
        if c==2: return t+s
        if c==3: return t
        if c==4: return s[:i]+s[j:]
        if c==5: return s[:i]+(s[i:j] or t)*rn(s[i:j] or t)+s[j:]
        if c==6: return t*rn(t)
        if c==7: return s.swapcase()
        if c==8: return s[:i]+R.choice(pool)+s[i:] if pool else s
        if c==9: return R.choice(pool) if pool else t
        if c==10: return ''
        if c==11: return s[:i]+R.choice(' \t\r\n\x00\\/.')+s[j:]
        return s[:i]+t+R.choice(toks)+s[j:]
    def mv(v):
        if isinstance(v,bool): return not v
        if isinstance(v,str): return ms(v)
        if isinstance(v,bytes): return ms(v.decode('latin1')).encode('latin1','replace')
        if isinstance(v,int): return R.choice(ints+[v+1,v-1,v*2,-v,v+1000])
        if v is None: return R.choice([R.choice(toks),0,True,b'x',[],{}])
        if isinstance(v,(list,tuple)):
            l=list(v); c=R.randrange(4)
            if l and c==0: l.pop(R.randrange(len(l)))
            elif l and c==1: l=l+[R.choice(l)]*R.choice([1,20,500])
            elif c==2: l=[]
            else: l=l+[R.choice(toks)]
            return type(v)(l) if type(v) in(list,tuple) else v
        if isinstance(v,dict):
            d=copy.copy(v); c=R.randrange(3)
            try:
                if d and c==0: d.pop(R.choice(list(d)))
                elif d and c==1: d[R.choice(list(d))]=R.choice(toks)
                else: d[R.choice(toks)]=R.choice(toks)
            except Exception: pass
            return d
        return v
    def rb(v,d,st):
        if isinstance(v,(str,bytes,int)) or v is None:
            st[0]-=1; return mv(v) if st[0]==-1 else v
        if isinstance(v,(list,tuple)) and d<4:
            st[0]-=1
            if st[0]==-1: return mv(v)
            l=[rb(x,d+1,st) for x in v[:20]]+list(v[20:])
            return type(v)(l) if type(v) in(list,tuple) else v
        if isinstance(v,dict) and d<4:
            st[0]-=1
            if st[0]==-1: return mv(v)
            for q in list(v)[:20]:
                x=rb(v[q],d+1,st)
                if x is not v[q]: v[q]=x
            return v
        if hasattr(v,'__dict__') and d<3 and not isinstance(v,type):
            for q,x in list(vars(v).items())[:20]:
                y=rb(x,d+1,st)
                if y is not x:
                    try: setattr(v,q,y)
                    except Exception: pass
        return v
    ok={}
    for kq,bs in by.items():
        for b in bs:
            try: a,k=pickle.loads(b)
            except Exception: continue
            ok.setdefault(kq,[]).append(b)
            for x in list(a)+list(k.values()):
                if isinstance(x,str) and len(x)<2000: pool.append(x)
                elif isinstance(x,bytes) and len(x)<2000: pool.append(x.decode('latin1'))
    res=[] if wsrc else [(m,q,b,'carved') for (m,q),bs in ok.items() for b in bs]; ks=list(ok); tries=0; seen={b for bs in ok.values() for b in bs}
    while ks and len(res)<n and tries<n*3:
        tries+=1; kq=ks[tries%len(ks)]; b=R.choice(ok[kq])
        try:
            a,k=pickle.loads(b)
            for _ in range(R.choice([1,1,1,2,3])):
                # explicit arguments first; the receiver (self) only occasionally; arity never changes
                sl=[('a',i) for i in range(len(a)) if not(i==0 and '.' in kq[1])]+[('k',q) for q in k]
                if a and (not sl or R.random()<.15): sl=[('a',0)]
                if not sl: break
                w,z=R.choice(sl); x=a[z] if w=='a' else k[z]; tot=len(leaves(x,1,[],0))
                if tot<=0: continue
                x=rb(x,1,[R.randrange(tot)])
                if w=='a': a=a[:z]+(x,)+a[z+1:]
                else: k[z]=x
            nb=_dumps((a,k))
        except Exception: continue
        if nb in seen or len(nb)>3_000_000: continue
        seen.add(nb); res.append((*kq,nb,'mutated'))
    h=[x for x in res if x[3]=='carved']; g2=[x for x in res if x[3]!='carved']; R.shuffle(g2); pickle.dump(h+g2,open(out,'wb')); print(len(res),len(ok))
if __name__=='__main__':
    import resource, warnings, logging; warnings.simplefilter('ignore'); logging.disable(50)
    try: resource.setrlimit(resource.RLIMIT_AS,(4<<30,4<<30))
    except Exception: pass
    if sys.argv[1]=='gen': gen(sys.argv[2],sys.argv[3],int(sys.argv[4]),json.load(open(sys.argv[5])),int(sys.argv[6]),sys.argv[7] if len(sys.argv)>7 else None)
    else:
        items=pickle.load(open(sys.argv[2],'rb')); st=int(sys.argv[4]); out=open(sys.argv[3],'a')
        os.chdir(tempfile.mkdtemp())
        slow={}; import time as _t; W0=_t.time(); WALL=float(os.environ.get('FG_WALL','75'))
        for i in range(st,len(items)):
            if slow.get(items[i][:2],0)>=int(os.environ.get('FG_MAXTO','25')) or _t.time()-W0>WALL: out.write(json.dumps([i,{'kind':'incomparable','why':'budget'}])+'\n'); continue
            out.write(f'S {i}\n'); out.flush()
            o=observe(*items[i][:3]); out.write(json.dumps([i,o])+'\n'); out.flush()
            if o['kind']=='timeout': slow[items[i][:2]]=slow.get(items[i][:2],0)+1
        os._exit(0)
