import subprocess as sp,re,os
d='/tmp/own_authlib'; py='/home/claude/p2/work/env/authlib/bin/python'
def g(*a): return sp.run(['git','-C',d,*a],capture_output=True,text=True)
def suite():
    F=set(); n=0; e=dict(os.environ,PYTHONPATH=d)
    for a,x in ((['tests','--ignore=tests/django'],{}),(['tests/django'],{'DJANGO_SETTINGS_MODULE':'tests.django.settings'})):
        o=sp.run([py,'-m','pytest','-q','-p','no:cacheprovider','-rA',*a],cwd=d,env={**e,**x},capture_output=True,text=True).stdout
        F|=set(re.findall(r'^(?:FAILED|ERROR) (\S+)',o,re.M)); n+=len(re.findall(r'^PASSED',o,re.M))
    return F,n
def prop(c): return sp.run([py,'-m','pytest','-q','-p','no:cacheprovider',f'/home/claude/p5/confirm/authlib_{c}.py'],cwd=d,env=dict(os.environ,PYTHONPATH=d),capture_output=True,text=True).stdout.strip().split('\n')[-1]
def sub(f,a,b):
    s=open(f'{d}/{f}').read(); assert a in s,(f,a); open(f'{d}/{f}','w').write(s.replace(a,b,1))
def rev(h):
    p=g('diff',h+'^',h,'--','authlib').stdout; r=sp.run(['git','-C',d,'apply','-R','--3way'],input=p,text=True,capture_output=True); assert r.returncode==0,r.stderr
g('reset','-q','--hard'); g('checkout','-qf','origin/HEAD'); print('today',g('log','-1','--format=%h %ad','--date=short').stdout.strip()); B,n=suite(); print('unchanged: passed',n,'failed',len(B),sorted(B)[:3]); 
for c in('28802','28490','27962','62706'): print(' property',c,prop(c))
for c,f in (('28802',lambda:sub('authlib/jose/__init__.py','        "HS256",\n','        "none",\n        "HS256",\n')),('28490',lambda:rev('48b345f2')),('27962',lambda:rev('a5d4b2d4')),('62706',lambda:sub('authlib/jose/rfc7518/jwe_zips.py','decompressor.decompress(s, MAX_SIZE)','decompressor.decompress(s)'))):
    g('reset','-q','--hard'); f(); F,m=suite(); print(c,'fix lost today: passed',m,'new failures',len(F-B),sorted(F-B)[:3],'| property:',prop(c),flush=True)
g('reset','-q','--hard')
