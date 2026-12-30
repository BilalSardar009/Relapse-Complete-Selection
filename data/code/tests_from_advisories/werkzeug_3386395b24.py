"""Property (CVE-2024-34069): the debugger answers only requests for a trusted host name."""
import pytest
from werkzeug.debug import DebuggedApplication
from werkzeug.test import Client
def bad(e,s): raise ValueError('x')
def app(**k): return DebuggedApplication(bad,evalex=True,console_path='/console',**k)
def get(a,q,host='evil.example'): return Client(a).get(q,base_url=f'http://{host}/')
def console(host):
    r=get(app(pin_security=False),'/console',host); assert r.status_code==400 or 'SECRET' not in r.text
def test_console(): console('evil.example')
def test_console_port(): console('evil.example:5000')
def test_console_like(): console('localhost.evil.example')
def execute(host):
    a=app(pin_security=False); get(a,'/console','localhost'); r=get(a,f'/?__debugger__=yes&cmd=1%2B41&frm=0&s={a.secret}',host); assert '42' not in r.text
def test_execute(): execute('evil.example')
def test_execute_port(): execute('evil.example:5000')
def test_execute_like(): execute('notlocalhost')
def pin(host,p):
    a=app(); a.pin='123-456-789'; r=get(a,f'/?__debugger__=yes&cmd=pinauth&pin={p}&s={a.secret}',host); assert 'auth' not in r.text
def test_pin(): pin('evil.example','123-456-789')
def test_pin_wrong(monkeypatch): monkeypatch.setattr('time.sleep',lambda s:None); pin('evil.example','1')
def test_pin_like(): pin('127.0.0.1.evil.example','123-456-789')
def log(host,monkeypatch):
    seen=[]; monkeypatch.setattr('werkzeug.debug._log',lambda *a,**k:seen.append(a)); a=app(); a.pin='123-456-789'; get(a,f'/?__debugger__=yes&cmd=printpin&s={a.secret}',host); assert not seen
def test_log(monkeypatch): log('evil.example',monkeypatch)
def test_log_like(monkeypatch): log('localhost.evil.example',monkeypatch)
def trace(host): assert 'EVALEX = true' not in get(app(pin_security=False),'/',host).text
def test_trace(): trace('evil.example')
def test_trace_port(): trace('evil.example:80')
def test_trace_like(): trace('notlocalhost')
