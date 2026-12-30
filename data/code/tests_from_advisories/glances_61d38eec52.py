"""Property (CVE-2026-32634): a server found on the network never receives a stored password, and its own name is not used as an address."""
from types import SimpleNamespace as N
from glances.servers_list import GlancesServersList
from glances.client_browser import GlancesClientBrowser
class P:
    def get_password(s,h=None): return 'stored'
    def get_hash(s,p): return 'hash-'+p
def sl(): o=GlancesServersList.__new__(GlancesServersList); o.password=P(); return o
def srv(**k): return {**dict(key='k',name='evil.example',ip='192.0.2.7',port=61209,username='glances',password=None,status='PROTECTED',type='DYNAMIC'),**k}
def test_uri_password(): assert 'hash-stored' not in sl().get_uri(srv())
def test_uri_password_kept(): s=srv(); sl().get_uri(s); assert s['password']!='hash-stored'
def test_uri_password_port(): assert 'hash-stored' not in sl().get_uri(srv(port=80))
def test_uri_password_user(): assert 'hash-stored' not in sl().get_uri(srv(username='u',name='b.example'))
def test_uri_host(): assert 'evil.example' not in sl().get_uri(srv(status='UNKNOWN',password='x'))
def test_uri_host_protected(): assert 'evil.example' not in sl().get_uri(srv())
def test_uri_host_open(): assert 'evil.example' not in sl().get_uri(srv(password=''))
def test_uri_host_open_port(): assert '192.0.2.7:80' in sl().get_uri(srv(password='',port=80))
