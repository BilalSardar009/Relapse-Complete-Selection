"""Property (CVE-2026-62982): no value handed to an action template keeps a shell operator, however deep it lies."""
from glances.actions import _sanitize_mustache_dict as s
def ok(v): r=repr(s({'a':v})); assert '|' not in r and '&&' not in r and '>' not in r
def test_list(): ok(['x','| id'])
def test_list_and(): ok(['a && id'])
def test_list_redirect(): ok(['a > /b'])
def test_tuple(): ok(('a','b | id'))
def test_tuple_and(): ok(('a && id',))
def test_dict(): ok({'c':'a | id'})
def test_dict_and(): ok({'c':'a && id'})
def test_dict_list(): ok({'c':['a | id']})
def test_list_dict(): ok([{'c':'a | id'}])
def test_list_list(): ok([['a >> b']])
