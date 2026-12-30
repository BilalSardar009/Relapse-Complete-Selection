import subprocess as sp,os,re
T={'requests':('66d21cb0','25645','src/requests'),'joserfc':('63932f16','65015','src/joserfc'),'aiosmtpd':('b3a4a2c6','34083','aiosmtpd')}
import sys
for p,(h,c,src) in [(x,T[x]) for x in sys.argv[1:]]:
    d='/tmp/own_'+p; g=lambda *a,**k: sp.run(['git','-C',d,*a],capture_output=True,text=True,**k); E=dict(os.environ,PYTHONPATH=d+'/src:'+d)
    for v in ('pilot','3.12'):
        if v=='pilot': py=f'/home/claude/pilot/env/{p}/bin/python'
        else:
            py=f'/tmp/v{v}/bin/python'
            sp.run(['uv','pip','install','-q','-p',py,'pytest<9','pytest-mock','pytest-httpbin','trustme','cryptography','pycryptodome','attrs','atpublic','charset_normalizer','urllib3','idna','certifi','httpbin','PySocks','pytest-cov','coverage','pynacl','typing_extensions'],capture_output=True)
        def run(t):
            o=sp.run([py,'-m','pytest','-q','-p','no:cacheprovider','-rA','--timeout=30' if v=='pilot' else '-q',t],cwd=d,env=E,capture_output=True,text=True,errors='replace').stdout
            return set(re.findall(r'^(?:FAILED|ERROR) (\S+)',o,re.M)),len(re.findall(r'^PASSED',o,re.M))
        tests='aiosmtpd/tests' if p=='aiosmtpd' else 'tests'; q=f'/home/claude/p5/confirm/{p}_{c}.py'
        g('reset','-q','--hard'); B,n=run(tests); b1=run(q); r=g('apply','-R','--3way',input=g('diff',h+'^',h,'--',src if p!='aiosmtpd' else 'aiosmtpd/smtp.py').stdout); 
        F,m=run(tests); F2,_=run(tests); print(p,c,v,'applies',r.returncode==0,'| passed',n,'already failing',len(B),'| fix lost: passed',m,'new failures',len((F&F2)-B),sorted((F&F2)-B)[:3],'| property with fix',b1[1]==1,'without',run(q)[1]==1,flush=True); g('reset','-q','--hard')
