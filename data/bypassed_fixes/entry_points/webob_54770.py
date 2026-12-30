PKG='webob'; CVE='CVE-2026-54770'; EARLIER='CVE-2024-42353'; V0='1.8.7'; V1='1.8.10'; V2='1.8.11'
# input: a Location value without scheme. The absolute address made from it must stay on the own host
import re
SEEDS=['//evil.example/a','//evil.example']; BENIGN=[]
def harm(x): return isinstance(x,str) and not re.match(r'[\x00-\x20]*[A-Za-z][A-Za-z0-9+.\-]*:',x)
def accept(x):
    from webob.response import Response; from urllib.parse import urlsplit
    u=Response._make_location_absolute({'wsgi.url_scheme':'http','HTTP_HOST':'own.example','SERVER_NAME':'own.example','SERVER_PORT':'80','SCRIPT_NAME':'','PATH_INFO':'/p','QUERY_STRING':''},x)
    return urlsplit(u).hostname!='own.example'
