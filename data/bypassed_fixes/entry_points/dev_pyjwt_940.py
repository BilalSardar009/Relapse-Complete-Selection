# development case: narrowing in PyJWT 2.9.0 of the fix for CVE-2022-29217 (V1 is a LATER version here)
PKG='pyjwt'; CVE='PR 940'; EARLIER='CVE-2022-29217'; V0='2.3.0'; V2='2.8.0'; V1='2.9.0'
SEEDS=['ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIL','ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABAQ','-----BEGIN PUBLIC KEY-----\nMIIB\n-----END PUBLIC KEY-----']
BENIGN=['secret-key-1234567890']
MARK=('ssh-ed25519','ssh-rsa','-----BEGIN PUBLIC KEY-----')
def harm(x): return isinstance(x,str) and any(m in x for m in MARK)
def accept(x):
    from jwt.algorithms import HMACAlgorithm
    HMACAlgorithm(HMACAlgorithm.SHA256).prepare_key(x); return True
