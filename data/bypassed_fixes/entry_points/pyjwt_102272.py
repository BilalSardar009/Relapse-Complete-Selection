PKG='pyjwt'; CVE='CVE-2026-102272'; EARLIER='CVE-2026-48526'; V0='2.12.1'; V1='2.13.0'; V2='2.14.0'
# input: text given as HMAC secret. A public key in JSON form must not be used, also with invisible characters around it
import json
SEEDS=['{"kty":"RSA","n":"sXchTg","e":"AQAB"}','{"kty":"EC","crv":"P-256","x":"f83OJ3","y":"x_FEzR"}']; BENIGN=['secret-key-1234567890-1234567890']
def harm(x):
    if not isinstance(x,str): return False
    t=x.strip().strip('\ufeff\x00\u200b').strip()
    try: d=json.loads(t)
    except Exception: return False
    K=d.get('keys') if isinstance(d,dict) and 'keys' in d else d if isinstance(d,list) else [d]
    return isinstance(K,list) and any(isinstance(k,dict) and k.get('kty') in('RSA','EC','OKP') and 'd' not in k for k in K)
def accept(x):
    from jwt.algorithms import HMACAlgorithm; HMACAlgorithm(HMACAlgorithm.SHA256).prepare_key(x); return True
