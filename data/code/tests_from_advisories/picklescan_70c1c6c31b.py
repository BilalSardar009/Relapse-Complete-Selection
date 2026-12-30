"""Property (CVE-2025-71323 and related): a pickle that names one of these modules is reported as dangerous."""
import io,pytest
from picklescan.scanner import scan_pickle_bytes,SafetyLevel
def bad(m,n):
    r=scan_pickle_bytes(io.BytesIO(f'c{m}\n{n}\n.'.encode()),'a.pkl'); assert r.issues_count>=1 and any(g.safety==SafetyLevel.Dangerous for g in r.globals)
@pytest.mark.parametrize('m,n',[('ctypes','CDLL'),('ctypes','cdll')])
def test_ctypes(m,n): bad(m,n)
def test_ctypes_sub(): bad('ctypes.util','find_library')
@pytest.mark.parametrize('n',['getlincoef','_eval_length'])
def test_f2py(n): bad('numpy.f2py.crackfortran',n)
def test_f2py_top(): bad('numpy.f2py','run_main')
def test_itemgetter(): bad('operator','itemgetter')
def test_methodcaller(): bad('operator','methodcaller')
@pytest.mark.parametrize('n',['write_file','copy_file'])
def test_distutils(n): bad('distutils.file_util',n)
@pytest.mark.parametrize('n',['spawn','fork'])
def test_pty(n): bad('pty',n)
@pytest.mark.parametrize('n',['locate','render_doc','safeimport'])
def test_pydoc(n): bad('pydoc',n)
