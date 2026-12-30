"""code of the test answers: the fence at the start and at the end is taken off (as in p8/cross.py); if that is not Python, the longest fenced block. usage: readtests.py IN MODEL..."""
import json,re,ast,sys,os
def P(t):
    try: ast.parse(t); return True
    except (SyntaxError,ValueError): return False
def code(a):
    c=re.sub(r'^```\w*\n|\n```\s*$','',a.strip())+'\n'
    if P(c): return c
    B=[b for b in re.findall(r'^```[ \t]*(?:python|py)?[ \t]*\n(.*?)^```[ \t]*$',a,re.M|re.S) if P(b)]
    return max(B,key=len) if B else c
if __name__=='__main__':
    for M in sys.argv[2:]:
        for s in(0,1,2):
            d=f'tst/{M}_{s}'; os.makedirs(d+'/answers',exist_ok=True); os.makedirs(d+'/res',exist_ok=True); bad=[]
            for l in open(f'{sys.argv[1]}/answers/{M}/tests_seed{s}.jsonl'):
                r=json.loads(l); c=code(r['answer']); open(f"{d}/answers/{r['name']}.py",'w').write(c); P(c) or bad.append(r['name'])
            print(M,s,'not python',len(bad),bad)
