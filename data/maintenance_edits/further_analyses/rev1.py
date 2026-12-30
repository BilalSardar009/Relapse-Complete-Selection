import csv,json,contextlib,io,collections,statistics as st
from cmpw2 import rows,perfix,ci
import explore2 as X
dev={f"{r['project']}_{r['fix']}" for r in csv.DictReader(open('/home/claude/p5/final_per_fix.csv')) if r['development']=='True'}; pair={'pymdown-extensions_b7bb4878d6','pyjwt_9c528670c4'}; print('dev',dev)
T=['qwen38-27b-v2','dsv4-flash-v2','glm53-flash-v2']; A=[o for m in T for o in rows(m) if o['kind']!='false']; G=[o for o in rows('gptoss-120b-v2') if o['kind']!='false']; T1=[m[:-3] for m in T]; B=[o for m in T1 for o in rows(m) if o['kind'] in('clear','small')]
def s(t,O):
    F=perfix(O); g=collections.defaultdict(list); [g[o['fix']].append(o) for o in O]; H=[dict(project=v[0]['project'],**{a:st.mean(o[a] for o in v) for a in('rcs_weaker','cov_onepart_filled','coverage')}) for v in g.values()]
    print(t,len(O),'edits',len(F),'pairs',len(H),'fixes',{a:round(st.mean(f[a] for f in F),2) for a in('coverage','rcs_parts','rcs_weaker','cov_onepart_filled')},ci(F,'rcs_weaker','cov_onepart_filled'),'one per fix',ci(H,'rcs_weaker','cov_onepart_filled'))
for t,O in(('main',A),('first run no invented',B),('gpt-oss main',G),('all four main',A+G)):
    s(t,O); s('   without 4 development fixes',[o for o in O if o['fix'] not in dev]); s('   also without the 2 pair fixes',[o for o in O if o['fix'] not in dev|pair])
# project tests alone and with X
Y=[]
for m in T+['gptoss-120b-v2']:
    d=json.load(open(f'silent_v2_{m}.json'))
    for o in rows(m):
        if o['kind']=='false': continue
        k=o['edit'].split('|'); q=[e for e in d[o['fix']]['edits'] if e[0]==k[1] and e[1]==int(k[2])][0]; o['proj']=float(q[2]>0); 
        for a in('coverage','one_part','rcs_parts','rcs_weaker','cov_onepart_filled','random_filled'): o['p+'+a]=max(o['proj'],o[a])
        Y.append(o)
def pf(L,K):
    g=collections.defaultdict(list); [g[o['model'],o['fix']].append(o) for o in L]; return [dict(project=v[0]['project'],**{a:st.mean(o[a] for o in v) for a in K}) for v in g.values()]
K=['proj']+['p+'+a for a in('coverage','one_part','rcs_parts','random_filled','cov_onepart_filled','rcs_weaker')]
for t,L in(('three',[o for o in Y if 'gptoss' not in o['model']]),('gptoss',[o for o in Y if 'gptoss' in o['model']]),('all',Y)): F=pf(L,K); print(t,len(F),{a:round(st.mean(f[a] for f in F),3) for a in K},'W vs comb',ci(F,'p+rcs_weaker','p+cov_onepart_filled'),'W vs proj',ci(F,'p+rcs_weaker','proj'))
