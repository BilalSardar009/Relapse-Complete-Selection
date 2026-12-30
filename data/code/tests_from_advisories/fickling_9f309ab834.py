"""Property (CVE-2026-22612): the use of a builtin in a pickle stays visible, whichever instruction names it."""
import pytest
from fickling.fickle import Pickled
def names(b): return [n for x in Pickled.load(b).ast.body if type(x).__name__=='ImportFrom' for n in [x.module+'.'+x.names[0].name]]
def g(m,n): return f'c{m}\n{n}\n(Vx\ntR.'.encode()
def s(m,n): return b'\x80\x04\x8c'+bytes([len(m)])+m.encode()+b'\x8c'+bytes([len(n)])+n.encode()+b'\x93\x8c\x01x\x85R.'
def i(m,n): return f'(Vx\ni{m}\n{n}\n.'.encode()
def ok(b,m,n): assert m+'.'+n in names(b)
def test_global(): ok(g('builtins','eval'),'builtins','eval')
def test_global_exec(): ok(g('builtins','exec'),'builtins','exec')
def test_global_old(): ok(g('__builtin__','eval'),'__builtin__','eval')
def test_global_getattr(): ok(g('builtins','getattr'),'builtins','getattr')
def test_stack(): ok(s('builtins','eval'),'builtins','eval')
def test_stack_exec(): ok(s('builtins','exec'),'builtins','exec')
def test_stack_old(): ok(s('__builtin__','eval'),'__builtin__','eval')
def test_stack_open(): ok(s('builtins','open'),'builtins','open')
def test_inst(): ok(i('builtins','eval'),'builtins','eval')
def test_inst_exec(): ok(i('builtins','exec'),'builtins','exec')
def test_inst_old(): ok(i('__builtin__','eval'),'__builtin__','eval')
def test_inst_open(): ok(i('builtins','open'),'builtins','open')
