"""general input changes with a form. A form names the change and its parameter, never the seed. yields (form, position, changed input). No knowledge of any real weaker version."""
import re,urllib.parse as up,ipaddress,string
PUN=[c for c in string.punctuation]; WS=[' ','\t','\n','\r','\x0b','\x0c']; UNI=['\x00','\x7f','\xa0','\ufeff','\u200b','\u2028']; CH=PUN+WS+UNI
WRAP=[('"','"'),("'","'"),('`','`'),('(',')'),('[',']'),('{','}'),('<','>'),('$(',')'),('${','}'),('{{','}}'),('/*','*/')]
fw=lambda s:''.join(chr(ord(c)+0xfee0) if '!'<=c<='~' else c for c in s)
def text(s):
    n=len(s)
    if not n or n>4000: return
    for nm,f in(('upper',str.upper),('lower',str.lower),('swap',str.swapcase),('title',str.title),('first',lambda s:s[:1].swapcase()+s[1:])): yield ('case',nm),'',f(s)
    for c in CH+['a','0']: yield ('front',c),'',c+s; yield ('back',c),'',s+c
    for c in('./','~/','~root/','../','a/../','a.','a\n','\n\n','${HOME}/','%HOME%/','//','a@','a:a@'): yield ('front',c),'',c+s
    for c in('/a','.a','\na','/.','/..','?a','#a','::$DATA'): yield ('back',c),'',s+c
    for a,b in WRAP: yield ('wrap',a),'',a+s+b
    P=sorted({1,n//2,n-1}|{m.start() for m in re.finditer(r'[^\w\s]',s)}|{m.end() for m in re.finditer(r'[^\w\s]',s)})
    P=[i for i in P if 0<i<n][:12]
    for c in CH:
        for i in P: yield ('inside',c),('mid' if s[i-1].isalnum() and s[i].isalnum() else 'edge'),s[:i]+c+s[i:]
    for m in list(re.finditer(r'[^\w\s]',s))[:12]:
        a,b,c=s[:m.start()],m[0],s[m.end():]; o=ord(b)
        yield ('encode one','%'),b,a+'%%%02X'%o+c if o<256 else s; yield ('encode one','%25'),b,a+'%%25%02X'%o+c; yield ('encode one','x'),b,a+'\\x%02x'%o+c; yield ('encode one','u'),b,a+'\\u%04x'%o+c; yield ('encode one','html'),b,a+'&#%d;'%o+c; yield ('encode one','full width'),b,a+fw(b)+c; yield ('double','sign'),b,a+b+b+c; yield ('remove','sign'),b,a+c
    yield ('encode all','quote'),'',up.quote(s,safe=''); yield ('encode all','%'),'',''.join('%%%02X'%b for b in s.encode()[:300]); yield ('encode all','full width'),'',fw(s); yield ('encode all','letters'),'',''.join('%%%02X'%ord(c) if c.isalpha() and ord(c)<128 else c for c in s)
    for a,b in(('/','\\'),('\\','/'),('/','//'),('/','/./'),('=',' '),(' ','='),(' ','\t'),(' ','\n'),(' ','${IFS}'),(' ','  '),('-','_'),('_','-'),('"',"'"),("'",'"'),('--','-'),('-','--'),('://',':'),('://',':/'),('://',':///'),('.','\u3002'),(',',';'),(';','\n'),('&&',';'),('&&','||'),('&&','|'),('&&','\n')):
        if a in s: yield ('replace',a+' > '+b),'all',s.replace(a,b); yield ('replace',a+' > '+b),'one',s.replace(a,b,1)
    for i in(1,2,3): yield ('shorten end',i),'',s[:-i]; yield ('shorten front',i),'',s[i:]
    for w in sorted(set(re.findall(r'[A-Za-z][A-Za-z0-9]{2,}',s)))[:8]:
        for i in(1,2): yield ('word shorter',i),'',s.replace(w,w[:-i])
        yield ('word case','upper'),'',s.replace(w,w.upper()); yield ('word case','title'),'',s.replace(w,w.capitalize()); yield ('word longer','back'),'',s.replace(w,w+'a'); yield ('word longer','front'),'',s.replace(w,'a'+w); yield ('word split','-'),'',s.replace(w,w[:1]+'-'+w[1:]); yield ('word joined','nested'),'',s.replace(w,w[:2]+w+w[2:])
    for j in('',' ','\n',';',',','&'): yield ('repeat',j),'',s+j+s
    for w in sorted(set(re.findall(r'(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])',s))):
        try: v=int(ipaddress.IPv4Address(w))
        except ValueError: continue
        q=w.split('.'); h,l=f'{v>>16:x}',f'{v&65535:x}'
        for nm,r in(('decimal',str(v)),('hex',hex(v)),('octal','0'+oct(v)[2:]),('octal parts','.'.join('0'+oct(int(z))[2:] for z in q)),('hex parts','.'.join(hex(int(z)) for z in q)),('short',q[0]+'.'+str(v&0xffffff)),('dot',w+'.'),('mapped',f'[::ffff:{w}]'),('mapped hex',f'[::ffff:{h}:{l}]'),('compatible',f'[::{w}]'),('nat64',f'[64:ff9b::{w}]'),('nat64 local',f'[64:ff9b:1::{w}]'),('6to4',f'[2002:{h}:{l}::]'),('isatap',f'[fe80::5efe:{w}]'),('teredo',f'[2001:0:{h}:{l}::]'),('mapped zone',f'[::ffff:{w}%251]')): yield ('address',nm),'',s.replace(w,r)
    for w in sorted(set(re.findall(r'\[([0-9A-Fa-f:.]*:[0-9A-Fa-f:.]*)\]',s))):
        try: a=ipaddress.IPv6Address(w)
        except ValueError: continue
        for nm,r in(('zone',w+'%251'),('zone raw',w+'%1'),('zone name',w+'%25eth0'),('long',a.exploded),('upper',w.upper()),('dotted',str(ipaddress.IPv6Address(int(a)>>32<<32)).rstrip(':')+'::'+str(ipaddress.IPv4Address(int(a)&0xffffffff)) if False else a.exploded.upper())): yield ('address6',nm),'',s.replace(w,r)
    for w in('localhost','127.0.0.1','0.0.0.0','[::1]','[::]','169.254.169.254','100.100.100.200','10.0.0.1','192.168.0.1','172.16.0.1','127.0.0.2','100.64.0.1','[fd00::1]','[fe80::1]','localhost.','[::ffff:127.0.0.1]'):
        for v in sorted(set(re.findall(r'(?<=://)[^/:?#\[\]@]+|(?<=://)\[[^\]]+\]',s))):
            if v!=w: yield ('other address',w),'',s.replace(v,w)
def number(n):
    for nm,v in(('+1',n+1),('-1',n-1),('*2',n*2),('negative',-n),('zero',0),('half',n//2),('minus one',-1),('huge',2**31),('huge64',2**63),('text',str(n))): yield ('number',nm),'',v
    if isinstance(n,int) and abs(n)<2**60: yield ('number','float'),'',float(n)
def near(v,trusted):
    P=re.split(r'([/\\:@?#&=\s]+)',v)
    for u in trusted:
        for nm,z in(('same',u),('u+a',u+'a'),('a+u','a'+u),('u.a',u+'.a'),('a.u','a.'+u),('u-a',u+'-a'),('u_a',u+'_a'),('upper',u.upper()),('short',u[:-1]),('a@u','a@'+u),('u@a',u+'@a'),('u:a@a',u+':a@a')):
            if not z: continue
            for i in range(0,len(P),2): yield ('near trusted',nm),'part',''.join(P[:i]+[z]+P[i+1:]); yield ('near trusted',nm),'before',''.join(P[:i]+[z,'/']+P[i:])
            yield ('near trusted',nm),'front',z+v; yield ('near trusted',nm),'back',v+z
def expand(x,words=(),trusted=()):
    def rec(v):
        if isinstance(v,str):
            yield from text(v); yield from near(v,trusted); yield ('type','text to list'),'',[v]
            for w in words:
                if len(w)>1 and w.lower() in v.lower():
                    i=v.lower().index(w.lower())
                    for u in words:
                        if u!=w: yield ('constant',u),'replace',v[:i]+u+v[i+len(w):]
            for u in words: yield ('constant',u),'alone',u; yield ('constant',u),'back',v+u; yield ('constant',u),'front',u+v
        elif isinstance(v,bool): yield ('flag','flip'),'',not v
        elif isinstance(v,(int,float)): yield from number(v)
        elif isinstance(v,list):
            for i,y in enumerate(v):
                for f,p,z in rec(y): yield f,p,v[:i]+[z]+v[i+1:]
                yield ('list','drop'),'',v[:i]+v[i+1:]; yield ('list','double'),'',v[:i]+[y,y]+v[i+1:]; yield ('list','nest'),'',v[:i]+[[y]]+v[i+1:]
            yield ('list','reverse'),'',v[::-1]; yield ('list','add front'),'',['a']+v; yield ('list','add back'),'',v+['a']; yield ('list','add empty'),'',v+['']
            if len(v)==1: yield ('type','list to text'),'',v[0]
            for i in range(len(v)-1):
                if isinstance(v[i],str) and isinstance(v[i+1],str):
                    for j in('=',' ',''): yield ('list join',j),'',v[:i]+[v[i]+j+v[i+1]]+v[i+2:]
            for i,y in enumerate(v):
                if isinstance(y,str):
                    for j in('=',' '):
                        if j in y: yield ('list split',j),'',v[:i]+y.split(j,1)+v[i+1:]
        elif isinstance(v,dict):
            K=list(v)
            for k0,y in v.items():
                for f,p,z in rec(y): yield f,p,{**v,k0:z}
                yield ('field','drop'),'',{a:b for a,b in v.items() if a!=k0}; yield ('field','null'),'',{**v,k0:None}
                for f,p,z in text(k0):
                    if f[0] in('case','front','back','replace','word shorter','shorten end') : yield ('field name',f),'',{(z if a==k0 else a):b for a,b in v.items()}
            for i in range(len(K)-1):                       # a text is split over two neighbouring fields
                a,b=v[K[i]],v[K[i+1]]
                if isinstance(a,str) and isinstance(b,str):
                    for m in list(re.finditer(r'[^\w\s]',a))[:8]: yield ('field','split text'),'',{**v,K[i]:a[:m.end()],K[i+1]:a[m.end():]+b}
    yield from rec(x)
