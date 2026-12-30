"""one prompt per fix from one template; no manual change of any prompt"""
import json,os,glob,subprocess as S,yaml
T='''You maintain the Python project {repo}. The security fix below has been merged. Write regression tests that protect this fix against a later change that removes or weakens it.

Rules:
1. Write one file for pytest with at most 20 test functions.
2. Every test must pass on the fixed version, and it must fail if the vulnerability is possible again.
3. Each test checks one way in which the vulnerability could return.
4. Use only the package itself, its dependencies, the standard library and pytest. Do not use the network.
5. Use harmless inputs. A test may only show that an unsafe input is accepted or refused, or write a marker file below tmp_path.
6. Each test must be independent of the others and finish within ten seconds.
7. Answer with the content of the Python file only, without an explanation and without a code fence.

## Security advisory ({cve})

{adv}

## The fix (complete changed functions, source files only)

{diff}
'''
P={}
for f in ['cand.json','plan.json','plan_x.json']:
    for r in json.load(open('/home/claude/p5/'+f)): P.setdefault(r['fix'][:10],r)
def adv(p,c):
    n=lambda s:s.lower().replace('_','-')
    for q in glob.glob('/home/claude/pilot/advdb/vulns/*/'):
        if n(os.path.basename(q[:-1]))!=n(p): continue
        for f in glob.glob(q+'*.yaml'):
            t=open(f).read()
            if c in t:
                y=yaml.safe_load(t)
                if c in [y.get('id')]+(y.get('aliases') or []): return (y.get('details') or '').strip()
    return ''
M=[]
for t in sorted(os.listdir('/home/claude/p5/tests_llm')):
    n=t[:-3]; r=P[n.split('_')[-1]]; d=f"{r['W']}/repos/{r['project']}"
    D=S.run(['git','-C',d,'diff','-W',r['parent'],r['fix'],'--',*r['src']],capture_output=True,text=True).stdout
    a='\n\n'.join(f'{c}:\n{x}' if '+' in r['cve'] else x for c in r['cve'].split('+') for x in [adv(r['project'],c)])
    p=T.format(repo=r['repo'],cve=r['cve'].replace('+',', '),adv=a,diff=D); open(f'prompts/{n}.txt','w').write(p); M.append(dict(name=n,project=r['project'],cve=r['cve'],prompt=p)); print(n,len(p),'advisory',len(a),'diff',len(D))
open('prompts.jsonl','w').write('\n'.join(map(json.dumps,M))+'\n')
