# worker: lines of the changed files that each input executes on the checked-out version
import sys,os,json,pickle,tempfile
from _fgobs import observe
items=pickle.load(open(sys.argv[1],'rb')); files=json.loads(sys.argv[3]); out=[]; os.chdir(tempfile.mkdtemp())
def run(it):
    L=set()
    def loc(fr,ev,arg):
        if ev=='line': L.add((fr.f_code.co_filename,fr.f_lineno))
        return loc
    def tr(fr,ev,arg): return loc if any(fr.f_code.co_filename.endswith('/'+f) for f in files) else None
    sys.settrace(tr)
    try: observe(*it[:3])
    finally: sys.settrace(None)
    return sorted({(f,l) for p,l in L for f in files if p.endswith('/'+f)})
for it in items: out.append(run(it)); json.dump(out,open(sys.argv[2],'w')) if len(out)%25==0 or len(out)==len(items) else None
os._exit(0)
