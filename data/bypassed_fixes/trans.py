"""general input changes. Applied to every text, number or container inside a seed. No knowledge of any weakened version."""
import re,urllib.parse as up,ipaddress
def text(s):
    yield 'case',s.upper(); yield 'case',s.swapcase(); yield 'case',s[:1].upper()+s[1:]; yield 'case',s.title()
    for c in(' ','\t','\n','\r','\x00','a','.','/','./','-','\ufeff'): yield 'front',c+s; yield 'back',s+c
    yield 'front','\n\n'+s; yield 'front','a\n'+s; yield 'back',s+'\na'; yield 'back',s+'.a'; yield 'back',s+'/a'; yield 'front','a/../'+s; yield 'front','a.'+s
    for i in {1,len(s)//2,len(s)-1}:
        if 0<i<len(s):
            for c in(' ','\t','\n','\x00','/','\\'): yield 'inside',s[:i]+c+s[i:]
    for m in re.finditer(r'[^\w\s]',s):
        a,b,c=s[:m.start()],m[0],s[m.end():]; yield 'encode',a+up.quote(b,safe='').replace('.','%2E').replace('-','%2D').replace('_','%5F')+c; yield 'encode',a+('%%25%02X'%ord(b) if ord(b)<256 else b)+c; yield 'double',a+b+b+c; yield 'separator',a+' '+b+c; yield 'separator',a+b+' '+c; yield 'remove character',a+c
    yield 'encode',up.quote(s,safe=''); yield 'encode',''.join('%%%02X'%b for b in s.encode()[:200])
    for a,b in(('/','\\'),('\\','/'),('/','//'),('=',' '),(' ','='),('-','_'),('_','-'),('"',"'"),("'",'"'),('--','-'),('://',':'),('://',':/'),('://',':///'),('.','\u3002')):
        if a in s: yield 'separator',s.replace(a,b); yield 'separator',s.replace(a,b,1)
    for i in(1,2,3): yield 'shorten',s[:-i]; yield 'shorten',s[i:]
    for w in set(re.findall(r'[A-Za-z][A-Za-z0-9]{3,}',s)):
        for i in(1,2): yield 'shorten word',s.replace(w,w[:-i])
        yield 'case',s.replace(w,w.upper()); yield 'case',s.replace(w,w.capitalize()); yield 'lengthen word',s.replace(w,w+'a'); yield 'lengthen word',s.replace(w,'a'+w)
    yield 'repeat',s+s; yield 'repeat',s+' '+s; yield 'repeat',s+'\n'+s
    for w in set(re.findall(r'(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])',s)):
        try: a=ipaddress.IPv4Address(w)
        except ValueError: continue
        n=int(a); q=w.split('.')
        for r in(str(n),hex(n),'0'+oct(n)[2:],'.'.join('0'+oct(int(z))[2:] for z in q),f'[::ffff:{w}]',f'[::{w}]',f'[64:ff9b::{w}]',f'[2002:{n>>16:x}:{n&65535:x}::]',w+'.',q[0]+'.'+str(n&0xffffff)): yield 'address notation',s.replace(w,r)
    for w in('localhost','127.0.0.1','0.0.0.0','[::1]','[::]','169.254.169.254','10.0.0.1','192.168.0.1','172.16.0.1','127.0.0.2','100.64.0.1','[fd00::1]','[fe80::1]','localhost.'):
        for v in set(re.findall(r'(?<=://)[^/:?#\[\]]+|(?<=://)\[[^\]]+\]',s)):
            if v!=w: yield 'other address',s.replace(v,w)
def number(n):
    for d in(1,-1): yield 'number',n+d
    yield 'number',n*2; yield 'number',-n; yield 'number',0; yield 'number',n//2
def near(v,trusted):
    """put a value that only looks like a trusted one in place of, or next to, each piece of the text"""
    P=re.split(r'([/\\:@?#&=\s]+)',v)
    for u in trusted:
        for z in(u,u+'a','a'+u,u+'.a','a.'+u,u+'-a',u+'_a',u.upper(),u[:-1],'a@'+u,u+'@a',u+':a@a'):
            if not z: continue
            for i in range(0,len(P),2):
                yield 'near trusted value',''.join(P[:i]+[z]+P[i+1:]); yield 'near trusted value',''.join(P[:i]+[z,'/']+P[i:])
            yield 'near trusted value',z+v; yield 'near trusted value',v+z
def expand(x,words=(),trusted=()):
    """all one-step changes of a JSON-like input; words = text constants of the patched code"""
    def rec(v):
        if isinstance(v,str):
            yield from text(v); yield from near(v,trusted)
            for w in words:
                if len(w)>1 and w.lower() in v.lower():
                    i=v.lower().index(w.lower())
                    for u in words:
                        if u!=w: yield 'other constant',v[:i]+u+v[i+len(w):]
            for u in words: yield 'other constant',u; yield 'other constant',v+u; yield 'other constant',u+v
        elif isinstance(v,bool): yield 'flag',not v
        elif isinstance(v,(int,float)): yield from number(v)
        elif isinstance(v,list):
            for i,y in enumerate(v):
                for k,z in rec(y): yield k,v[:i]+[z]+v[i+1:]
                yield 'list',v[:i]+v[i+1:]; yield 'list',v[:i]+[y,y]+v[i+1:]; yield 'list',v[:i]+[[y]]+v[i+1:]
            yield 'list',v[::-1]; yield 'list',['a']+v; yield 'list',v+['a']
            for i in range(len(v)-1):
                if isinstance(v[i],str) and isinstance(v[i+1],str):
                    for j in('=',' ',''): yield 'list',v[:i]+[v[i]+j+v[i+1]]+v[i+2:]
            for i,y in enumerate(v):
                if isinstance(y,str) and '=' in y: yield 'list',v[:i]+y.split('=',1)+v[i+1:]
        elif isinstance(v,dict):
            for k0,y in v.items():
                for k,z in rec(y): yield k,{**v,k0:z}
                yield 'field',{a:b for a,b in v.items() if a!=k0}
                for k,z in text(k0):
                    if k in('case','front','back','separator'): yield 'field name',{(z if a==k0 else a):b for a,b in v.items()}
    yield from rec(x)
