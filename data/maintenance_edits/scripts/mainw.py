"""main study with RCS-W: REC_1 on held-out entries for the fixes with recorded inputs. 100 selections as in cmpw2.sel"""
import pickle,os,json,statistics as st
from cmpw2 import sel,ci
import random,collections
SRC=lambda n:next((d for d in ('ress/all','ress/v2','ress/glm53-flash','ress/both','ress/gptoss-120b','/home/claude/p5/fullrec') if os.path.exists(f'{d}/{n}.pkl')),None)
P=[]; bad=[]
for n in sorted(f[:-4] for f in os.listdir('res/gptoss-120b-v2')):
    if not SRC(n) or not os.path.exists(f'rcsw/{n}.pkl'): bad.append(n); continue
    x=pickle.load(open(f'{SRC(n)}/{n}.pkl','rb')); w=pickle.load(open(f'rcsw/{n}.pkl','rb')); H,RA,EB=x['H'],x['RA'],x['EB']
    a,R=sel(n,SRC(n)) ; f=lambda t:sum(bool(H[e]&t) for e in EB)/len(EB); W=len([1 for q in w['F'] if q[3]])
    o=dict(name=n,project=n.rsplit('_',1)[0],multi=len(x['Min'])>1,weaker=W,one=st.mean(f({j}) for j in RA),pool=f(RA),rcs_n=len(x['T']),n=st.mean(r['n'] for r in R),cov_n=st.mean(len(r['coverage']) for r in R))
    for k in('coverage','one_part','rcs_parts','rcs_weaker','cov_onepart_filled','random_filled'): o[k]=st.mean(f(r[k]) for r in R)
    P.append(o)
print(len(P),'not available',bad); json.dump(P,open('mainw.json','w'))
for t,L in(('all',P),('several ways back',[o for o in P if o['multi']])):
    print(t,len(L),{k:round(st.mean(o[k] for o in L),3) for k in('one','coverage','one_part','rcs_parts','rcs_weaker','cov_onepart_filled','random_filled','pool','rcs_n','n','cov_n')}); print('  W - comb',ci(L,'rcs_weaker','cov_onepart_filled'),'W - parts',ci(L,'rcs_weaker','rcs_parts'))
print('fixes with a weaker version that lets something through',sum(o['weaker']>0 for o in P),'n max',max(o['n'] for o in P),'more tests than RCS',sum(o['n']>o['rcs_n']+.5 for o in P))
