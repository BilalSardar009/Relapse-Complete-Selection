"""Property (CVE-2022-0577): a cookie header set by hand is not sent to another host after a redirect."""
import pytest
from scrapy.downloadermiddlewares.redirect import RedirectMiddleware, MetaRefreshMiddleware
from scrapy.http import Request, Response, HtmlResponse
from scrapy.settings import Settings
class C: pass
def mw(k):
    c=C(); c.settings=Settings({'REDIRECT_ENABLED':True,'METAREFRESH_ENABLED':True,'METAREFRESH_MAXDELAY':100}); return k(c.settings)
def go(status,method='GET',to='https://b.example/',body=b''):
    r=Request('https://a.example/',method=method,headers={'Cookie':'a=1'},body=body); return mw(RedirectMiddleware).process_response(r,Response('https://a.example/',status=status,headers={'Location':to}),None)
def meta(method='GET',delay=0):
    r=Request('https://a.example/',method=method,headers={'Cookie':'a=1'}); return mw(MetaRefreshMiddleware).process_response(r,HtmlResponse('https://a.example/',body=f'<html><head><meta http-equiv="refresh" content="{delay};url=https://b.example/"/></head></html>'.encode()),None)
def ok(q): assert q.url.startswith('https://b.example') and b'Cookie' not in q.headers
def test_301(): ok(go(301))
def test_307(): ok(go(307))
def test_308_post(): ok(go(308,'POST',body=b'x'))
def test_302_head(): ok(go(302,'HEAD'))
def test_302(): ok(go(302))
def test_303(): ok(go(303))
def test_302_post(): ok(go(302,'POST',body=b'x'))
def test_303_put(): ok(go(303,'PUT',body=b'x'))
def test_protocol_relative_301(): ok(go(301,to='//b.example/x'))
def test_protocol_relative_302(): ok(go(302,to='//b.example/x'))
def test_meta(): ok(meta())
def test_meta_delay(): ok(meta(delay=5))
