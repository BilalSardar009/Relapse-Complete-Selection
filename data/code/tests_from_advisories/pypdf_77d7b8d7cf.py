"""Property (CVE-2026-27025): a character map cannot grow without limit."""
import pytest
from pypdf._cmap import parse_bfrange,parse_bfchar
from pypdf.errors import LimitReachedError
FULL=lambda n=100000:[0]*n
def no(f,*a):
    with pytest.raises(LimitReachedError): f(*a)
def test_range(): no(parse_bfrange,b'00000000 000FFFFF 0000',{-1:4},[],None)
def test_range_exact(): no(parse_bfrange,b'00000000 000186A0 0000',{-1:4},[],None)
def test_range_added(): no(parse_bfrange,b'0000 0001 0000',{-1:2},FULL(99999),None)
def test_list(): no(parse_bfrange,b'0000 0001 [ 0041 0042 ]',{-1:2},FULL(99999),None)
def test_list_full(): no(parse_bfrange,b'0000 0005 [ 0041 0042 0043 ]',{-1:2},FULL(99998),None)
def test_multi(): no(parse_bfrange,b'0041 0042 ]',{-1:2},FULL(99999),(0,9))
def test_multi_open(): no(parse_bfrange,b'0041 0042 0043',{-1:2},FULL(99998),(0,9))
def test_start(): no(parse_bfrange,b'] ',{-1:2},FULL(100001),(0,9))
def test_start_far(): no(parse_bfrange,b'] ',{-1:2},FULL(150000),(3,9))
def test_char(): no(parse_bfchar,b'0000 0041 0001 0042',{-1:2},FULL(99999))
def test_char_far(): no(parse_bfchar,b'0000 0041',{-1:2},FULL(150000))
def test_char_one(): no(parse_bfchar,b'0000 0041',{-1:2},FULL(100000))
