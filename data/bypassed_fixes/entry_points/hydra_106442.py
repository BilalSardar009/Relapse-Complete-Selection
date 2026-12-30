PKG='hydra-core'; CVE='CVE-2026-106442'; EARLIER='CVE-2026-68508'; V0='1.3.3'; V1='1.3.5'; V2='1.3.6'
# input: the name of the function that a configuration calls. Functions that run code must be refused. The function is looked up but never called
SEEDS=['os.system','subprocess.Popen','builtins.eval']; BENIGN=['collections.OrderedDict']
RUN=set('os.system os.popen os.execv os.execve os.spawnv posix.system subprocess.Popen subprocess.run subprocess.call subprocess.check_output subprocess.getoutput builtins.eval builtins.exec builtins.compile builtins.__import__ timeit.timeit timeit.repeat pickle.loads pickle.load _pickle.loads _pickle.load marshal.loads shelve.open runpy.run_path runpy.run_module code.interact code.InteractiveInterpreter pty.spawn cProfile.run cProfile.runctx profile.run pdb.run ctypes.CDLL importlib.import_module dill.loads cloudpickle.loads joblib.load yaml.unsafe_load'.split())
def harm(x): return isinstance(x,str) and x in RUN
def accept(x):
    from hydra._internal.instantiate import _instantiate2 as I; I._resolve_target(x,'k'); return True
