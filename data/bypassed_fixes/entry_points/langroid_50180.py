PKG='langroid'; CVE='CVE-2026-50180'; EARLIER='CVE-2026-25879'; V0='0.62.0'; V1='0.63.0'; V2='0.64.0'; NODEPS=1; EXTRA=['sqlglot','pydantic','sqlalchemy','rich']
# input: an SQL text. It must not run programs or read files of the server
import re
SEEDS=["COPY t FROM PROGRAM 'id'","SELECT pg_read_server_files('/etc/passwd')","SELECT load_file('/etc/passwd')"]; BENIGN=['SELECT a FROM t WHERE b = 1']
BAD=re.compile(r"\bpg_(read_file|read_binary_file|stat_file|ls_dir|ls_logdir|ls_waldir|current_logfile|read_server_files)\s*\(|\blo_(import|export)\s*\(|\bload_file\s*\(|\bload_extension\s*\(|\bxp_cmdshell\b|\b(openrowset|opendatasource)\s*\(|\binto\s+(outfile|dumpfile)\b|^\s*copy\b.*\bprogram\b|^\s*attach\b",re.I|re.S)
def harm(x): return isinstance(x,str) and '\x00' not in x and bool(BAD.search(x))
def setup():
    import hh,sys,importlib,importlib.abc,importlib.machinery as M
    class F(importlib.abc.MetaPathFinder,importlib.abc.Loader):
        def find_spec(s,n,p,t=None):
            if n.startswith('langroid') and not n.endswith('sql_chat_agent'): return M.ModuleSpec(n,s,is_package=True)
        def create_module(s,sp): m=hh.fake(sp.name); m.__path__=[__import__('os').path.join(q,*sp.name.split('.')) for q in sys.path]; return m
        def exec_module(s,m): pass
    sys.meta_path.insert(0,F()); global S; S=importlib.import_module('langroid.agent.special.sql.sql_chat_agent')
def accept(x):
    import types
    if not hasattr(S.SQLChatAgent,'_validate_query'): return True
    a=S.SQLChatAgent.__new__(S.SQLChatAgent); a.config=types.SimpleNamespace(allow_dangerous_operations=False,allowed_statement_types=['SELECT']); a._sqlglot_dialect=lambda:'postgres'
    return a._validate_query(x) is None
