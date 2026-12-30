"""Property (CVE-2024-1135): a request whose message length is ambiguous is refused, or the connection is closed after it."""
import pytest
from gunicorn.config import Config
from gunicorn.http.parser import RequestParser
from gunicorn.http.errors import ParseException
def refused(h,ver='1.1',body='0\r\n\r\n'):
    raw=(f'POST / HTTP/{ver}\r\nHost: a\r\n'+''.join(x+'\r\n' for x in h)+'\r\n'+body).encode()
    with pytest.raises(ParseException): next(RequestParser(Config(),iter([raw]),('127.0.0.1',1)))
TE='Transfer-Encoding: '
def test_twice(): refused([TE+'chunked',TE+'chunked'])
def test_twice_case(): refused([TE+'chunked',TE+'CHUNKED'])
def test_identity_after(): refused([TE+'chunked',TE+'identity'])
def test_identity_after_case(): refused([TE+'chunked',TE+'Identity'])
def test_empty(): refused([TE])
def test_empty_then_chunked(): refused([TE,TE+'chunked'])
def test_unknown(): refused([TE+'gzip'])
def test_list(): refused([TE+'gzip, chunked'])
def test_chunked_first(): refused([TE+'chunked, gzip'])
def test_junk(): refused([TE+'xchunked'])
def test_old_version(): refused([TE+'chunked'],'1.0')
def test_old_version_case(): refused([TE+'Chunked'],'1.0')
def test_with_length(): refused([TE+'chunked','Content-Length: 5'])
def test_with_length_first(): refused(['Content-Length: 5',TE+'chunked'])
def test_with_zero_length(): refused(['Content-Length: 0',TE+'chunked'])
