"""Property (CVE-2026-71870): a single token of a character map cannot be very long."""
import pytest
from pypdf._cmap import parse_bfrange,parse_bfchar
from pypdf.errors import LimitReachedError
L=b'0041'*300; M=b'0041'*5000; C=b'0'*17+b'1'; D=b'0'*40+b'1'
def no(f,*a):
    with pytest.raises(LimitReachedError): f(*a)
def r(l,m=None): no(parse_bfrange,l,{-1:2},[],m)
def test_multi(): r(L+b' ]',(0,9))
def test_multi_large(): r(M,(0,9))
def test_first(): r(C+b' 02 0041')
def test_first_large(): r(D+b' 02 0041')
def test_second(): r(b'01 '+C+b' [ 0041 ]')
def test_second_large(): r(b'01 '+D+b' [ 0041 ]')
def test_list(): r(b'0000 0001 [ '+L+b' ]')
def test_list_large(): r(b'0000 0001 [ '+M+b' ]')
def test_start(): r(b'0000 0001 '+L)
def test_start_large(): r(b'0000 0001 '+M)
def test_char_code(): no(parse_bfchar,b'00'*9+b' 0041',{-1:2},[])
def test_char_code_large(): no(parse_bfchar,b'00'*200+b' 0041',{-1:2},[])
def test_char_text(): no(parse_bfchar,b'0000 '+L,{-1:2},[])
def test_char_text_large(): no(parse_bfchar,b'0000 '+M,{-1:2},[])
