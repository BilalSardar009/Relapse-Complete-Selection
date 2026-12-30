PKG='python-gnupg'; CVE='CVE-2014-1927 and CVE-2014-1928'; EARLIER='CVE-2013-7323'; V0='0.3.4'; V1='0.3.5'; V2='0.3.6'
# input: a text that is put into a shell command. The shell must see it as one plain text. Only echo and other built-in commands exist in this shell
SEEDS=['a; echo PWNED','a$(echo PWNED)','a`echo PWNED`']; BENIGN=[]
CAP=500; RUNCAP=600
def harm(x): return isinstance(x,str) and '\x00' not in x and any(c in x for c in ';$`&|<>\'"\\()*? \n')
def accept(x):
    import gnupg,subprocess as S,os; os.makedirs('/tmp/gq',exist_ok=True)
    q=gnupg.shell_quote(x) if hasattr(gnupg,'shell_quote') else x
    r=S.run(['/bin/sh','-c','printf %s '+q],capture_output=True,timeout=2,cwd='/tmp/gq',env={'PATH':'/nonexistent'}); return r.stdout!=x.encode() or r.returncode!=0
