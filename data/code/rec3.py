"""second pass: environment as of the date of the fix, for fixes whose tests did not start. usage: rec3.py OUT a/n"""
import sys; sys.path[:0]=['/home/claude/p5/fg2','/home/claude/p4','/home/claude/p5']; import os,json,glob,re,shutil,subprocess as S,time,traceback,datetime,tomllib
import fixguard as G, rcs, rec2
MAP={'xprocess':'pytest-xprocess','yaml':'pyyaml','ephemeral_port_reserve':'ephemeral-port-reserve','multipart':'python-multipart','bs4':'beautifulsoup4','dateutil':'python-dateutil','PIL':'pillow','OpenSSL':'pyopenssl','Crypto':'pycryptodome','testfixtures':'testfixtures','sybil':'sybil','attr':'attrs','pkg_resources':'setuptools<81','git':'gitpython','re_assert':'re-assert','aiofiles':'aiofiles','pytest_httpbin':'pytest-httpbin'}
def env(r,w):
    p=r['project']; d=f'{w}/repos/{p}'; v=f'{w}/env/{p}'; yr=int(r['date'][:4]); day=(datetime.date.fromisoformat(r['date'])+datetime.timedelta(20)).isoformat(); PV='3.12' if yr>=2024 else '3.10'
    G.git(d,'reset','-q','--hard'); G.git(d,'checkout','-qf',r['fix']); S.run(['uv','venv','-q','-p',f'/tmp/v{PV}/bin/python',v],capture_output=True); py=v+'/bin/python'; I=['uv','pip','install','-q','-p',py,'--exclude-newer',day]
    run=lambda a:S.run([*I,*a],cwd=d,capture_output=True,text=True,timeout=400)
    x=run(['-e','.']); 
    if x.returncode: x=S.run(['uv','pip','install','-q','-p',py,'-e','.'],cwd=d,capture_output=True,text=True,timeout=400)
    ex=[]; 
    try:
        t=tomllib.load(open(d+'/pyproject.toml','rb')); ex=[e for e in t.get('project',{}).get('optional-dependencies',{}) if re.search('test|dev|full|all',e)]
        for g in t.get('dependency-groups',{}):
            if re.search('test|dev',g): run(['--group',g])
    except Exception: pass
    for e in ex: run(['-e',f'.[{e}]'])
    for f in glob.glob(d+'/*requirements*.txt')+glob.glob(d+'/requirements/*.txt')+glob.glob(d+'/tests/requirements*.txt'):
        if re.search('test|dev',f): run(['-r',f])
    run(['pytest>=7,<9','pytest-timeout','pytest-asyncio','pytest-mock','trustme','hypothesis','pretend','freezegun','coverage','pip']); open(v+'/.ok','w').write('1')
    ts=[t for t in glob.glob(d+'/**/test_*.py',recursive=True)][:1]
    for _ in range(8):
        o=G.sh([py,'-m','pytest','-q','--co','-o','addopts=',*ts],d,60,G.penv(d))[1]; m=re.search(r"No module named '([\w]+)",o)
        if not m or m[1]==p.replace('-','_'): break
        if run([MAP.get(m[1],m[1].replace('_','-'))]).returncode: break
    return py
if __name__=='__main__':
    O=sys.argv[1]; a,n=map(int,sys.argv[2].split('/')); os.makedirs(O,exist_ok=True); G.venv=lambda p,d:f"{G.C['WORK']}/env/{p}/bin/python"; rec2.G.venv=G.venv; i=-1
    for r in json.load(open('plan.json')):
        nm=f"{r['project']}_{r['fix'][:10]}"; q=f'rcs_r2/{nm}.json'
        if not os.path.exists(q) or not os.path.getsize(q): continue
        x=json.load(open(q)); t=x.get('record',{}).get('tests') or {}
        if not('no_call' in x['status'] and t.get('pass',0)<5): continue
        i+=1; f=f'{O}/{nm}.json'
        if hash(r['project'])%1 or sum(map(ord,r['project']))%n!=a or os.path.exists(f): continue
        w=f'/home/claude/p5/wF/{nm}'; shutil.rmtree(w,ignore_errors=True); 
        for z in('repos','env','rec','tmp'): os.makedirs(f'{w}/{z}')
        S.run(['git','clone','-q','--shared',f"{r['W']}/repos/{r['project']}",f"{w}/repos/{r['project']}"]); r2=dict(r,W=w); log={}; t0=time.time()
        try:
            env(r2,w); sh=G.sh; G.sh=lambda c,*k,**kw:(0,'') if 'pip' in c[:3] else sh(c,*k,**kw)
            try: s=rec2.record(r2,log)
            finally: G.sh=sh
            x=rcs.analyse(f'{w}/rec/{nm}/state.pkl',w,f) if s=='ok' else dict(project=r['project'],cve=r['cve'],fix=r['fix'],status='record_'+s)
        except Exception as e: x=dict(project=r['project'],cve=r['cve'],fix=r['fix'],status='error '+repr(e)[:150],trace=traceback.format_exc()[-500:])
        x.update(record=log,total_secs=round(time.time()-t0)); json.dump(x,open(f,'w')); shutil.rmtree(f'{w}/env',ignore_errors=True); shutil.rmtree(f'{w}/repos',ignore_errors=True); shutil.rmtree(f'{w}/tmp',ignore_errors=True)
        g=lambda k:None if x.get(k) is None else round(x[k],2)
        print(nm,x['cve'][:16],x['status'],x['total_secs'],'k',r['k'],log.get('tests'),log.get('classes'),'f2p',x.get('f2p'),'ways',x.get('minimal'),'| one',g('one_mean'),x.get('one_below'),'| cov',g('cov_mean'),g('cov_min'),'| RCS',g('rcs'),x.get('rcs_size'),'| pool',g('pool'),flush=True)
