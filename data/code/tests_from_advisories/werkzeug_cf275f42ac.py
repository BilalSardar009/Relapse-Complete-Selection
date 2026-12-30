"""Property (CVE-2023-23934): a cookie without a name never becomes a cookie with a name."""
import pytest
from werkzeug.http import parse_cookie
def go(c,bad):
    assert bad not in parse_cookie(c); assert bad not in parse_cookie(c.encode())
def test_first(): go('=__Host-t=bad','__Host-t')
def test_middle(): go('a=b; =__Host-t=bad','__Host-t')
def test_double(): go('==x=bad','x')
def test_double_middle(): go('a=1; ==x=bad','x')
def test_space(): go(' =x=bad','x')
def test_quoted(): go('="x=bad"','x')
def test_last(): go('a=1; b=2; =c=3','c')
def test_keep():
    assert dict(parse_cookie('=__Host-t=bad; a=b'))=={'a':'b'}
