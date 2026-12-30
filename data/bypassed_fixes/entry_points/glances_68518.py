PKG='glances'; CVE='CVE-2026-68518'; EARLIER='CVE-2026-32608'; V0='4.5.1'; V1='4.5.5'; V2='4.5.6'; EXTRA=['chevron']
# input: values that fill the command template {{{a}}}{{{b}}}. They must not add a shell operator
SEEDS=[{'a':'x && touch /tmp/p','b':'y'},{'a':'x | sh','b':'y'},{'a':'x > /tmp/p','b':'y'}]; BENIGN=[]
def flat(v): return isinstance(v,(str,int,float)) or isinstance(v,list) and all(isinstance(i,str) for i in v)
def harm(x):
    if not(isinstance(x,dict) and set(x)=={'a','b'} and all(flat(v) for v in x.values())): return False
    s=str(x['a'])+str(x['b']); return any(o in s for o in('&&','|','>'))
def accept(x):
    import glances.actions as A,chevron
    d=A._sanitize_mustache_dict(x) if hasattr(A,'_sanitize_mustache_dict') else x
    s=chevron.render('echo {{{a}}}{{{b}}}',d); return any(o in s for o in('&&','|','>'))
