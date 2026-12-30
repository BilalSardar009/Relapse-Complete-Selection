import subprocess as sp,os,re
for p,h,c in (('h2','292a4082','71554'),('python-multipart','20f0ef6b','24762')):
  d='/tmp/own_'+p; g=lambda *a,**k: sp.run(['git','-C',d,*a],capture_output=True,text=True,**k); E=dict(os.environ,PYTHONPATH=d+'/src:'+d)
  sp.run(['uv','pip','install','-q','-p','/tmp/v3.12/bin/python','hpack','hyperframe','hypothesis','pyyaml'])
  for when in ('fix time','today'):
    for py in (f'/home/claude/p2/work/env/{p}/bin/python','/tmp/v3.12/bin/python'):
        def run(t):
            o=sp.run([py,'-m','pytest','-q','-p','no:cacheprovider','-rA',t],cwd=d,env=E,capture_output=True,text=True,errors='replace').stdout; return set(re.findall(r'^(?:FAILED|ERROR) (\S+)',o,re.M)),len(re.findall(r'^PASSED',o,re.M))
        g('reset','-q','--hard'); g('clean','-fdq','-e','*.egg-info'); g('checkout','-qf',h if when=='fix time' else 'origin/HEAD'); q=f'/home/claude/p5/confirm/{p}_{c}.py'; B,n=run('tests'); b=run(q)
        r=g('apply','-R','--3way',input=g('diff',h+'^',h,'--','src','multipart').stdout); F,m=run('tests'); a=run(q)
        print(p,when,g('log','-1','--format=%h %ad','--date=short').stdout.strip(),py.split('/')[2][:5],'applies',r.returncode==0,'| passed',n,'failing',len(B),'| fix lost: passed',m,'new failures',len(F-B),sorted(F-B)[:2],'| property with fix',(b[1],len(b[0])),'without',(a[1],len(a[0])),flush=True)
  g('reset','-q','--hard')
