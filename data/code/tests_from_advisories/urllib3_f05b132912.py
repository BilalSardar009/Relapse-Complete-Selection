"""Property (CVE-2025-50181): retries given to the pool manager also switch redirects off."""
import threading,pytest,urllib3
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib3.exceptions import MaxRetryError
seen=[]
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        seen.append(self.path); 
        if self.path.startswith('/go'): self.send_response(int(self.path[3:6])); self.send_header('Location','/end')
        else: self.send_response(200)
        self.send_header('Content-Length','0'); self.end_headers()
    do_POST=do_GET
@pytest.fixture(scope='module')
def port():
    s=ThreadingHTTPServer(('127.0.0.1',0),H); s.daemon_threads=True; threading.Thread(target=s.serve_forever,daemon=True).start(); yield s.server_address[1]; s.shutdown()
def run(port,retries,code=302,m='GET',**k):
    seen.clear()
    with urllib3.PoolManager(retries=retries) as p:
        try: p.request(m,f'http://127.0.0.1:{port}/go{code}',**k)
        except MaxRetryError: pass
    assert '/end' not in seen
def test_false(port): run(port,False)
def test_zero(port): run(port,0)
def test_false_301(port): run(port,False,301)
def test_zero_307(port): run(port,0,307)
def test_retry_object(port): run(port,urllib3.Retry(redirect=False))
def test_retry_total(port): run(port,urllib3.Retry(total=0))
def test_retry_redirect_zero(port): run(port,urllib3.Retry(redirect=0),303)
def test_post_false(port): run(port,False,303,'POST')
