import json,statistics as st,collections,random
from cmpw2 import rows,perfix,ci,K
T=['qwen38-27b-v2','dsv4-flash-v2','glm53-flash-v2']; G='gptoss-120b-v2'
D={m:[o for o in rows(m) if o['kind']!='false'] for m in T+[G]}
def bydist(L):
    g=collections.defaultdict(list); [g[o['fix']].append(o) for o in L]
    return [dict(fix=k,project=v[0]['project'],**{a:st.mean(o[a] for o in v) for a in K}) for k,v in g.items()]
def show(t,F):
    print(t,len(F),{a:round(st.mean(f[a] for f in F),3) for a in ('coverage','rcs_parts','rcs_weaker','cov_onepart_filled')},'diff',ci(F,'rcs_weaker','cov_onepart_filled'),'vs coverage own size',ci(F,'rcs_weaker','coverage'))
A=sum((D[m] for m in T),[]); show('test, model-fix pairs',perfix(A)); show('test, distinct fixes',bydist(A)); show('all four incl. gpt-oss, pairs',perfix(A+D[G])); show('all four, distinct',bydist(A+D[G]))
c=[o for o in A if o['kind']=='clear']; print('clear only edits',len(c)); show('test, clear only',perfix(c))
F=perfix(A); print('leave one project out:',sorted((ci([f for f in F if f['project']!=p],'rcs_weaker','cov_onepart_filled',2000)+(p,)) for p in {f['project'] for f in F})[:4])
print('distinct gptoss fixes'); 
for f in bydist(D[G]): print('  ',f['fix'],{a:round(f[a],2) for a in ('coverage','rcs_weaker','cov_onepart_filled','pool')})
print('test fixes')
for f in bydist(A): print('  ',f['fix'],{a:round(f[a],2) for a in ('coverage','rcs_weaker','cov_onepart_filled','pool')})
