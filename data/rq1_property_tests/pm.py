import subprocess as sp,os,re
d='/tmp/own_pm'; g=lambda *a,**k: sp.run(['git','-C',d,*a],capture_output=True,text=True,**k); E=dict(os.environ,PYTHONPATH=d)
sp.run(['uv','pip','install','-q','-p','/tmp/v3.12/bin/python','markdown','pygments','pyyaml'])
for when in ('fix time','today'):
  for c,h in (('67422','c6849859'),('68142','b50d15a5')):
    for py in ('/home/claude/p2/work/env/pymdown-extensions/bin/python','/tmp/v3.12/bin/python'):
        def run(t):
            o=sp.run([py,'-m','pytest','-q','-p','no:cacheprovider','-rA',t],cwd=d,env=E,capture_output=True,text=True,errors='replace').stdout; return set(re.findall(r'^(?:FAILED|ERROR) (\S+)',o,re.M)),len(re.findall(r'^PASSED',o,re.M))
        g('reset','-q','--hard'); g('checkout','-qf',h if when=='fix time' else 'origin/HEAD'); q=f'/home/claude/p5/confirm/pymdown_{c}.py'; B,n=run('tests'); b=run(q)
        fs=[x for x in g('diff','--name-only',h+'^',h,'--','pymdownx').stdout.split() if '__meta__' not in x]; r=g('apply','-R','--3way',input=g('diff',h+'^',h,'--',*fs).stdout); F,m=run('tests'); a=run(q)
        print(when,g('log','-1','--format=%h %ad','--date=short').stdout.strip(),c,py.split('/')[2][:5],'applies',r.returncode==0,'| passed',n,'failing',len(B),'| fix lost: passed',m,'new failures',len(F-B),sorted(F-B)[:2],'| property with fix',(b[1],len(b[0])),'without',(a[1],len(a[0])),flush=True)
g('reset','-q','--hard')
