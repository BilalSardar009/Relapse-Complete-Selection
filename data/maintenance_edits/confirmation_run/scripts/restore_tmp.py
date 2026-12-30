"""two fixes record paths of temporary folders that a clean-up removed. The project tests make the folders again under the same names."""
import sys,json,pickle,os,subprocess as S; import judge as J, fixguard as G
s=json.load(open('state2.json')); os.makedirs('/tmp/pytest-of-root',exist_ok=True)
for n,N in(('banks_23ed13e50b',((1125,''),)),('virtualenv_d25f28699e',((1111,'creator_replaces_generated or creator_races or no_preimport'),(1117,'app_data_parallel_ok or seed_image_compiles'),(1122,'venv_redirect or clear_recovers'),(1124,'test_bash or test_batch or test_csh or test_fish')))):
    sf=s[n]; S0=pickle.load(open(sf,'rb')); W=sf.split('/rec/')[0]; rec=S0['rec']; p=rec['project']; G.C['WORK']=W; d=f'{W}/repos/{p}'; py=f'{W}/env/{p}/bin/python'; G.git(d,'reset','-q','--hard'); G.git(d,'checkout','-qf',rec['fix']); env=G.penv(d)
    files=sorted({l.split('\t')[2].split('::')[0] for l in open(os.path.dirname(sf)+'/tests.txt') if '::' in l})
    for k,kk in N:
        b=f'/tmp/pytest-of-root/pytest-{k}'; r=S.run([py,'-m','pytest','-q','-o','addopts=','-o','tmp_path_retention_policy=all','-p','no:cacheprovider','--timeout=60' if n[0]=='x' else '-q',f'--basetemp={b}',*(['-k',kk] if kk else []),*files],cwd=d,env=env,capture_output=True,text=True,timeout=500); open(b+'/.lock','w').write('keep'); S.run(['df','-h','/home']); print(n,k,r.stdout.strip()[-150:],len(os.listdir(b)))
U=json.load(open('units.json')); [U[q].update(state=v) for q,v in s.items()]
for n in s: z=J.pools(U[n]); o=J.ran(z,z['olds']); b=J.ran(z,z['news']); print(n,z['a'],len(z['P']),'vulnerable',len(o[0] or ()),'fixed',len(b[0] or ()))
