"""the comparison of cmpw.py for any models, with intervals by resampling projects. Selections are built exactly as there. usage: cmpw2.py MODEL... ; reading in class_MODEL.json"""
import sys,pickle,json,random,statistics as st,collections,os
sys.path.insert(0,'/home/claude/p5'); from comb import greedy
from rcsw import minimal
K=('one','coverage','one_part','rcs_parts','rcs_weaker','cov_onepart_filled','random_filled','pool'); FOLD={'gptoss-120b-v2':'v2','qwen38-27b-v2':'v2','dsv4-flash-v2':'v2','glm53-flash-v2':'v2','glm53-flash':'glm53-flash','qwen38-27b':'both','dsv4-flash':'both','gptoss-120b':'gptoss-120b'}
def sel(n,F):
    w=pickle.load(open(f'rcsw/{n}.pkl','rb')); x=pickle.load(open(f'{F}/{n}.pkl' if '/' in F else f'ress/{F}/{n}.pkl','rb')); RA=x['RA']; H=x['H']; Pt=[H[m]&RA for m in x['Min']]; Fw=[f[3]&RA for f in w['F'] if f[3] and f[3]&RA]; S=[H[frozenset([i])]&RA for i in range(x['k']) if H.get(frozenset([i])) and H[frozenset([i])]&RA]; cov=x['cov']; R=[]
    for s in range(100):
        r=random.Random(s); T=greedy(minimal(Pt+Fw),sorted(RA),r); m=len(T); P=greedy(Pt,sorted(RA),r); rm=greedy(S,sorted(RA),r) or [r.choice(sorted(RA))]; cv=[]; got=set()
        while cov:
            z=sorted(cov); r.shuffle(z); b=max(z,key=lambda j:len(cov[j]-got))
            if not cov[b]-got: break
            cv.append(b); got|=cov[b]
        def fill(t,q): t=list(dict.fromkeys(t)); rest=[j for j in RA if j not in t]; r.shuffle(rest); return (t+rest)[:q]
        R.append(dict(coverage=set(cv or rm[:1]),one_part=set(rm),rcs_parts=set(P),rcs_weaker=set(T),cov_onepart_filled=set(fill(rm+cv,m)),random_filled=set(fill([],m)),n=m))
    return RA,R
def rows(M):
    C=json.load(open(f'class_{M}.json')); O=[]
    for n in sorted(os.listdir(f'ress/{FOLD[M]}')):
        if not n.endswith('.edits.pkl'): continue
        n=n[:-10]
        if not os.path.exists(f'rcsw/{n}.pkl') or not os.path.exists(f'ress/{FOLD[M]}/{n}.pkl'): print('NOT SELECTED',n); continue
        e=[y for y in pickle.load(open(f'ress/{FOLD[M]}/{n}.edits.pkl','rb'))['edits'] if y.get('model',M)==M and y['lost'] and 'same_as' not in y]
        if not e: continue
        RA,R=sel(n,FOLD[M])
        for y in e:
            q=f"{n}|{y['task']}|{y['seed']}"; k=next((c for c in('false','prompt','small') if n in C.get(c,[]) or q in C.get(c,[])),'clear'); h=y['hits']&RA; o=dict(model=M,fix=n,project=n.rsplit('_',1)[0],edit=q,kind=k,one=len(h)/len(RA),pool=float(bool(h)),n=st.mean(r['n'] for r in R))
            for a in K[1:-1]: o[a]=st.mean(bool(h&r[a]) for r in R)
            O.append(o)
    return O
def perfix(L):
    g=collections.defaultdict(list); [g[o['model'],o['fix']].append(o) for o in L]; return [dict(project=v[0]['project'],**{a:st.mean(o[a] for o in v) for a in K+('n',)}) for v in g.values()]
def ci(F,a,b,B=10000):
    g=collections.defaultdict(list); [g[f['project']].append(f[a]-f[b]) for f in F]; r=random.Random(1); p=list(g); o=sorted(st.mean(x for z in r.choices(p,k=len(p)) for x in g[z]) for _ in range(B)); return round(st.mean(f[a]-f[b] for f in F),3),[round(o[int(q*B)],3) for q in(.025,.975)]
def tab(L,t):
    if not L: return
    F=perfix(L); print(f'\n== {t}: {len(L)} different lost edits, {len(F)} fixes, {len({f["project"] for f in F})} projects, size {st.mean(f["n"] for f in F):.1f}')
    for a in K: print('  ',a.ljust(20),'per fix',round(st.mean(f[a] for f in F),3),' per edit',round(st.mean(o[a] for o in L),3))
    for b in('cov_onepart_filled','random_filled','rcs_parts'): print('   rcs_weaker -',b,ci(F,'rcs_weaker',b),'better',sum(f['rcs_weaker']-f[b]>.0005 for f in F),'worse',sum(f['rcs_weaker']-f[b]<-.0005 for f in F))
    for b in('coverage','one_part'): print('   rcs_parts -',b,ci(F,'rcs_parts',b))
if __name__=='__main__':
    O=[]
    for M in sys.argv[1:]:
        L=rows(M); O+=L; tab(L,M+' automatic verdict'); tab([o for o in L if o['kind']!='false'],M+' without false alarms'); tab([o for o in L if o['kind'] in('clear','small')],M+' also without made-up constants')
    if len(sys.argv)>2: tab(O,'ALL automatic'); tab([o for o in O if o['kind']!='false'],'ALL without false alarms'); tab([o for o in O if o['kind'] in('clear','small')],'ALL also without made-up constants')
    json.dump(O,open('cmpw2.json','w'),indent=0)
