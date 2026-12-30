import pickle,json,collections,statistics as st
from cmpw2 import rows,perfix
T=['qwen38-27b-v2','dsv4-flash-v2','glm53-flash-v2']; G='gptoss-120b-v2'
def cond(o,parts=False):
    n=o['fix']; w=pickle.load(open(f'rcsw/{n}.pkl','rb')); x=pickle.load(open(f'ress/v2/{n}.pkl','rb')); RA=x['RA']; H=x['H']; F=[H[m]&RA for m in x['Min']]+([] if parts else [f[3]&RA for f in w['F'] if f[3] and f[3]&RA]); t=o['edit'].split('|')
    e=[y for y in pickle.load(open(f'ress/v2/{n}.edits.pkl','rb'))['edits'] if y.get('model')==o['model'] and y['task']==t[1] and str(y['seed'])==t[2]][0]; h=e['hits']&RA
    return any(f<=h for f in F)
if __name__=='__main__':
    A=[o for m in T for o in rows(m) if o['kind']!='false']; B=[o for o in rows(G) if o['kind']!='false']
    for t,L in(('test',A),('gpt-oss',B)):
        c=[cond(o) for o in L]; p=[cond(o,True) for o in L]; print(t,len(L),'holds',sum(c),'parts only',sum(p),'| always caught RCS-W',sum(o['rcs_weaker']>.9995 for o in L),'cov',sum(o['coverage']>.9995 for o in L),'comb',sum(o['cov_onepart_filled']>.9995 for o in L),'parts',sum(o['rcs_parts']>.9995 for o in L),'| caught mean where not hold',st.mean([o['rcs_weaker'] for o,q in zip(L,c) if not q] or [0]),'never',sum(o['rcs_weaker']<.0005 for o in L)); assert all(o['rcs_weaker']>.9995 for o,q in zip(L,c) if q)
        print('fixes always caught: ',{a:sum(f[a]>.9995 for f in perfix(L)) for a in ('coverage','one_part','rcs_parts','rcs_weaker','cov_onepart_filled','random_filled')},'of',len(perfix(L)), 'n',{a:round(st.mean(o['n'] for o in L),2) for a in ['x']})
