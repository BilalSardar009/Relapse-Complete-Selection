PKG='glances'; CVE='CVE-2026-46608'; EARLIER='CVE-2026-33533'; V0='4.5.2'; V1='4.5.4'; V2='4.5.5'; EXTRA=['defusedxml']
# input: configured origins and the origin of a request. An origin that is not configured must not be allowed to read
SEEDS=[{'list':['http://a.example'],'origin':'http://evil.example'}]; BENIGN=[{'list':['http://a.example'],'origin':'http://a.example'}]
def ok(x): return isinstance(x,dict) and isinstance(x.get('list'),list) and x['list'] and all(isinstance(i,str) and i for i in x['list']) and isinstance(x.get('origin'),str)
def harm(x): return ok(x) and '*' not in x['list'] and x['origin'] not in x['list'] and x['origin'].startswith('http')
def accept(x):
    import glances.server as S,types
    class C:
        def get_list_value(s,sec,k,default=None,**kw): return x['list'] if k=='cors_origins' else default
        def __getattr__(s,n): return lambda *a,**k:k.get('default')
    h=[]
    try: srv=S.GlancesXMLRPCServer('127.0.0.1',0,config=C())
    except TypeError: srv=S.GlancesXMLRPCServer('127.0.0.1',0)
    f=types.SimpleNamespace(server=srv,send_header=lambda k,v:h.append((k,v)),headers={'Origin':x['origin']}); 
    try: S.GlancesXMLRPCHandler.send_my_headers(f)
    finally: srv.server_close()
    return any(k.lower()=='access-control-allow-origin' and v in('*',x['origin']) for k,v in h)
