"""runtime helpers for weakened versions"""
def _w_in(a,b,m):
    if isinstance(b,(str,bytes)) and isinstance(a,(str,bytes)): return b.startswith(a) if m=='start' else b.endswith(a) if m=='end' else a==b
    if isinstance(b,(str,bytes)): return a in b
    q=list(b); return a in (q[:1] if m=='start' else q[-1:] if m=='end' else q)
def _w_first(xs,m):
    q=list(xs); return q[:1] if m=='start' else q[-1:]
def _w_norm(orig,arg):
    """drop a normalisation: keep the argument if it has the type of the result"""
    return arg if type(orig) is type(arg) and isinstance(arg,(str,bytes,int,float,list,tuple,dict,set)) else orig
def _w_eq(a,b):
    return a==b
