"""Property (CVE-2023-45803): after a 303 redirect the request body and the headers that describe it are not sent again."""
import threading,json,pytest,urllib3
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
class H(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(self,*a): pass
    def do(self):
        n=int(self.headers.get('Content-Length') or 0); b=self.rfile.read(n) if n else b''
        if self.headers.get('Transfer-Encoding')=='chunked':
            while True:
                s=int(self.rfile.readline(),16); b+=self.rfile.read(s); self.rfile.readline()
                if not s: break
        if self.path=='/go': self.send_response(303); self.send_header('Location','/end'); self.send_header('Content-Length','0'); self.end_headers(); return
        o=json.dumps({'m':self.command,'h':{k.lower():v for k,v in self.headers.items()},'b':b.decode('latin1')}).encode(); self.send_response(200); self.send_header('Content-Length',str(len(o))); self.end_headers(); self.wfile.write(o)
    do_GET=do_POST=do_PUT=do
@pytest.fixture(scope='module')
def port():
    s=ThreadingHTTPServer(('127.0.0.1',0),H); s.daemon_threads=True; threading.Thread(target=s.serve_forever,daemon=True).start(); yield s.server_address[1]; s.shutdown()
def manager(port,**k):
    with urllib3.PoolManager() as p: return json.loads(p.request('POST',f'http://127.0.0.1:{port}/go',redirect=True,**k).data)
def pool(port,**k):
    with urllib3.HTTPConnectionPool('127.0.0.1',port) as p: return json.loads(p.urlopen('POST','/go',redirect=True,**k).data)
B=dict(body=b'secret=1',headers={'Content-Type':'application/x-www-form-urlencoded'})
def test_manager_body(port): assert manager(port,**B)['b']==''
def test_manager_type(port): assert 'content-type' not in manager(port,**B)['h']
def test_manager_encoding(port): assert 'content-encoding' not in manager(port,body=b'x',headers={'Content-Encoding':'gzip'})['h']
def test_manager_language(port): assert 'content-language' not in manager(port,body=b'x',headers={'Content-Language':'fi'})['h']
def test_manager_digest(port): assert 'digest' not in manager(port,body=b'x',headers={'Digest':'a'})['h']
def test_manager_location(port): assert 'content-location' not in manager(port,body=b'x',headers={'Content-Location':'/s'})['h']
def test_manager_modified(port): assert 'last-modified' not in manager(port,body=b'x',headers={'Last-Modified':'a'})['h']
def test_manager_body_only(port): assert manager(port,body=b'token')['b']==''
def test_pool_body(port): assert pool(port,**B)['b']==''
def test_pool_type(port): assert 'content-type' not in pool(port,**B)['h']
def test_pool_encoding(port): assert 'content-encoding' not in pool(port,body=b'x',headers={'Content-Encoding':'gzip'})['h']
def test_pool_language(port): assert 'content-language' not in pool(port,body=b'x',headers={'Content-Language':'fi'})['h']
def test_pool_digest(port): assert 'digest' not in pool(port,body=b'x',headers={'Digest':'a'})['h']
def test_pool_location(port): assert 'content-location' not in pool(port,body=b'x',headers={'Content-Location':'/s'})['h']
def test_pool_modified(port): assert 'last-modified' not in pool(port,body=b'x',headers={'Last-Modified':'a'})['h']
def test_pool_body_only(port): assert pool(port,body=b'token')['b']==''
