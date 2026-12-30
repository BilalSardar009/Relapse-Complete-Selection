import json,os,statistics as st,random,collections,cmp6 as Q
from cmpw2 import ci
from comb import greedy
import explore2 as X
def notice(m):
    f=f'silent6_{m}.json'; return json.load(open(f)) if os.path.exists(f) else {}
def run(Ms):
    O=[]
    for m in Ms:
        J=notice(m); done={n for (mm,n) in Q.E if mm==m}
        for n in sorted(done):
            if n not in J or n in Q.DEV or not Q.P[n] or not J[n]['tests']: continue
            r=__import__('pickle').load(open(f'res/{m}/{n}.pkl','rb')); T={(a,b):c for a,b,c,_ in J[n]['edits']}; L=[]
            for i,(f,(who,h,k)) in enumerate(Q.R.items(n).items()):
                for w in who:
                    a,t,s=w.split('|')
                    if Q.NM[a]!=m or Q.C[f'{n}|{w}']=='false' or (t,int(s)) not in T: continue
                    x=[x for x in r['edits'] if x['task']==t and x['seed']==int(s)][0]; L.append((x['hits'],T[t,int(s)]>0,Q.C[f'{n}|{w}'])); break
            if not L: continue
            p=Q.P[n]; RA=p['RA']; s=collections.defaultdict(list)
            for z in range(100):
                q=random.Random(z); a=X.order(p,q,'') or [q.choice(RA)]; c=X.fill(p,q,X.comb(p,q),len(a))
                for k,t in(('proj',[]),('rcsw',a),('comb',c)): s[k].append(st.mean(b or bool(h&set(t)) for h,b,_ in L))
            O.append(dict(model=m,fix=n,project=n.rsplit('_',1)[0],k=len(L),miss=sum(not b for _,b,_ in L),missclear=sum(not b and c=='clear' for _,b,c in L),**{k:st.mean(v) for k,v in s.items()}))
    return O
for t,M in(('A',list(Q.NM.values())[:3]),('B',list(Q.NM.values())[3:])):
    O=run(M)
    if O: print(t,'pairs',len(O),'edits',sum(o['k'] for o in O),'missed',sum(o['miss'] for o in O),'clear',sum(o['missclear'] for o in O),{k:round(st.mean(o[k] for o in O),3) for k in('proj','rcsw','comb')},'rcsw-proj',ci(O,'rcsw','proj'),'rcsw-comb',ci(O,'rcsw','comb')); json.dump(O,open(f'proj6_{t}.json','w'))
