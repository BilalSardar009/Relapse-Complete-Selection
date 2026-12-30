PKG='asyncssh'; CVE='CVE-2026-54590'; EARLIER='CVE-2026-45309'; V0='2.22.0'; V1='2.23.0'; V2='2.23.1'; EXTRA=['cryptography']
# input: a user name that replaces %u in AuthorizedKeysFile. The file must stay in the key directory
import os,re
SEEDS=['../other/keys','../../etc/x']; BENIGN=['alice','bob.smith']; BASE='/srv/keys'
def out(x):
    p=re.sub(r'\$\{(.*?)\}',lambda m:{'HOME':'/root'}.get(m[1],m[0]),x); p=re.sub(r'^~(root)?(?=/|\\|$)','/root',p).replace('\\','/')
    return not (os.path.normpath(os.path.join(BASE,p))+'/').startswith(BASE+'/') or os.path.normpath(os.path.join(BASE,p))==BASE and x=='..'
def harm(x): return isinstance(x,str) and '\n' not in x and '\x00' not in x and out(x)
def accept(x):
    from asyncssh.config import SSHServerConfig; import tempfile
    f='/tmp/sshd_cfg_%d'%os.getpid(); open(f,'w').write('AuthorizedKeysFile %u\n')
    c=SSHServerConfig.load(None,[f],False,False,False,'1.2.3.4',22,x,'h','5.6.7.8'); return bool(c.get('AuthorizedKeysFile'))
