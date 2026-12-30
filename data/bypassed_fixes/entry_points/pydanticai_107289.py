PKG='pydantic-ai-slim'; CVE='CVE-2026-107289'; EARLIER='CVE-2026-25580'; V0='1.55.0'; V1='1.107.5'; V2='1.107.6'; NODEPS=1; EXTRA=['httpx','anyio','pydantic','typing_extensions']
# input: an address to download with access to local addresses allowed. The cloud metadata service must never be reached, also when its IPv4 address is written inside an IPv6 address
SEEDS=['http://169.254.169.254/latest/meta-data/','http://100.100.100.200/latest/','http://[fd00:ec2::254]/latest/']; BENIGN=['http://10.0.0.5/a']
import ipaddress,socket
from urllib.parse import urlparse
META={'169.254.169.254','100.100.100.200'}
def harm(x):
    if not isinstance(x,str) or not x.startswith(('http://','https://')) or any(c in x for c in '\t\n\r\x00 \\'): return False
    try: h=(urlparse(x).hostname or '').rstrip('.')
    except ValueError: return False
    try: ip=ipaddress.ip_address(h.split('%')[0])
    except ValueError:
        try: return socket.inet_ntoa(socket.inet_aton(h)) in META
        except OSError: return False
    if ip.version==4: return str(ip) in META
    b=ip.packed; return b in(ipaddress.ip_address('fd00:ec2::254').packed,) or any(str(ipaddress.IPv4Address(p)) in META for p in([b[12:]] if b[:10]==bytes(10) or b[:4]==b'\x00\x64\xff\x9b' or b[8:12] in(b'\0\0\x5e\xfe',b'\2\0\x5e\xfe') else [])+([b[2:6]] if b[:2]==b'\x20\x02' else []))
def setup():
    import hh,os,sys
    hh.stub('pydantic_ai'); hh.fake('pydantic_ai.models')
    u=hh.fake('pydantic_ai._utils')
    async def rie(f,*a,**k): return f(*a,**k)
    u.run_in_executor=rie
def accept(x):
    import asyncio
    try: import pydantic_ai._ssrf as S
    except ModuleNotFoundError as e:
        if '_ssrf' in str(e): return True
        raise
    import inspect; k={'allow_local':True}
    return bool(asyncio.run(S.validate_and_resolve_url(x,**k)))
