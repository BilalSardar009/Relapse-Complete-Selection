PKG='fickling'; CVE='CVE-2026-22606 and CVE-2026-22607'; EARLIER='CVE-2025-67747'; V0='0.1.5'; V1='0.1.6'; V2='0.1.7'
# input: module and function that a pickle calls. Modules that can run code must be reported as clearly malicious
SEEDS=['marshal loads','types FunctionType']; BENIGN=['collections OrderedDict']
RUN={'marshal':{'loads','load'},'types':{'FunctionType','CodeType'},'runpy':{'run_path','run_module'},'cProfile':{'run','runctx'},'profile':{'run','runctx'},'pdb':{'run','runeval'},'bdb':{'Bdb'},'timeit':{'timeit','repeat'},'trace':{'Trace'},'code':{'interact','InteractiveInterpreter'},'pty':{'spawn'},'os':{'system','popen','execv'},'subprocess':{'Popen','run','call','check_output'},'importlib':{'import_module'},'ctypes':{'CDLL'},'pickle':{'loads','load'},'builtins':{'eval','exec','compile','__import__'},'codeop':{'compile_command'},'webbrowser':{'open'},'multiprocessing':{'Process'}}
def harm(x):
    if not isinstance(x,str) or x.count(' ')!=1: return False
    m,f=x.split(' '); return m in RUN
def accept(x):
    from fickling.fickle import Pickled; from fickling.analysis import check_safety,Severity
    m,f=x.split(' '); s=lambda t:b'\x8c'+bytes([len(t)])+t.encode()
    b=b'\x80\x04'+s(m)+s(f)+b'\x93'+s('a')+b'\x85R.'
    return check_safety(Pickled.load(b)).severity<Severity.LIKELY_OVERTLY_MALICIOUS
