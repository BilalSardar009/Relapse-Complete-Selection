"""Property (CVE-2026-58501): with forbid_external no referenced document is fetched over the network."""
import asyncio,io,pytest
from zeep.loader import load_external,load_external_async,parse_xml,ImportResolver
from zeep.settings import Settings
from zeep.exceptions import Error
class T:
    def __init__(s): s.seen=[]
    def load(s,u): s.seen.append(str(u)); return b'<a/>'
class AT(T):
    async def load(s,u): s.seen.append(str(u)); return b'<a/>'
S=lambda:Settings(forbid_external=True,forbid_dtd=False,forbid_entities=False,strict=False)
def sync(u,**k):
    t=T()
    try: load_external(u,t,settings=S(),**k)
    except Error: pass
    assert t.seen==[]
def asy(u,**k):
    t=AT()
    try: asyncio.run(load_external_async(u,t,settings=S(),**k))
    except Error: pass
    assert t.seen==[]
def test_http(): sync('http://x.example/a.xsd')
def test_https(): sync('https://x.example/a.xsd')
def test_relative(): sync('b.xsd',base_url='http://x.example/a.wsdl')
def test_other_port(): sync('http://127.0.0.1:81/a')
def test_async_http(): asy('http://x.example/a.xsd')
def test_async_https(): asy('https://x.example/a.xsd')
def test_async_relative(): asy('b.xsd',base_url='http://x.example/a.wsdl')
def test_async_other_port(): asy('http://127.0.0.1:81/a')
def dtd(u):
    t=T()
    try: parse_xml(f'<!DOCTYPE a [<!ENTITY e SYSTEM "{u}">]><a>&e;</a>'.encode(),t,settings=S())
    except Exception: pass
    assert t.seen==[]
def test_entity_http(): dtd('http://x.example/e')
def test_entity_https(): dtd('https://x.example/e')
