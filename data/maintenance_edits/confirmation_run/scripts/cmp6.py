"""comparison of the fresh test, rules in kit2/RULES_fresh.txt. output cmp6.json"""
import pickle,json,os,random,statistics as st,collections,sys
sys.path.insert(0,'/home/claude/p5'); from comb import greedy
from rcsw import minimal
from cmpw2 import ci
from scipy.stats import spearmanr
import explore2 as X, review7 as R
DEV={'authlib_867e3f87b0','restrictedpython_3b47440070','pyjwt_801cd12852','pyjwt_e6f4840100'}; C=json.load(open('class6.json')); V2=X.V2
NM={'qwen38-fl':'qwen38-flash-next','nemotron3':'nemotron35-30b','granite33':'granite33-8b','gptoss-12C':'gptoss-120b-chain','qwen38-27C':'qwen38-27b-chain','dsv4-flasC':'dsv4-flash-chain','glm53-flaC':'glm53-flash-chain'}
def rec(n):
    for f in(f'ress/v2/{n}.pkl',f'ress/all/{n}.pkl',f'/home/claude/p5/fullrec/{n}.pkl'):
        if os.path.exists(f):
            x=pickle.load(open(f,'rb'))
            if 'H' in x: return x
def load(n):
    x=rec(n); w=pickle.load(open(f'rcsw/{n}.pkl','rb')) if os.path.exists(f'rcsw/{n}.pkl') else None
    if not x or not w: return None
    RA=x['RA']; m=f'rcsc/{n}.pkl'; M=pickle.load(open(m,'rb')) if os.path.exists(m) else None; s=f'ress/spec/{n}.pkl'; s=pickle.load(open(s,'rb')) if os.path.exists(s) else None
    ae=[]
    for a in V2:
        f=f'res/{a}/{n}.pkl'
        for y in (pickle.load(open(f,'rb'))['edits'] if os.path.exists(f) else []):
            if y.get('hits') and 'same_as' not in y and y['hits']&RA: ae.append((a,y['hits']&RA))
    return dict(same=RA==w['RA'],RA=sorted(RA),V=[f[3]&RA for f in w['F'] if f[3] and f[3]&RA],Pt=[x['H'][m]&RA for m in x['Min']],S=[x['H'][frozenset([i])]&RA for i in range(x['k']) if x['H'].get(frozenset([i])) and x['H'][frozenset([i])]&RA],cov=x['cov'],EB=x['EB'],H=x['H'],mut=None if M is None else [f[3]&RA for f in M['F'] if f[3] and f[3]&RA],spec=s['rcsw']['T'] if s and s.get('rcsw') else None,ae=ae)
E=collections.defaultdict(list)          # (model, fix) -> hits of the different real lost edits
for n in sorted({k.split('|')[0] for k in C}-{'nltk_43aaca1b90','virtualenv_d25f28699e'}):
    hit={}
    for m in NM.values():
        r=pickle.load(open(f'res/{m}/{n}.pkl','rb')); [hit.__setitem__((m,x['task'],x['seed']),x['hits']) for x in r['edits'] if x.get('hits')]
    for i,(f,(who,h,k)) in enumerate(R.items(n).items()):
        done=set()
        for w in who:
            m,t,s=w.split('|')
            if C[f'{n}|{w}']=='false' or m in done: continue
            done.add(m); E[NM[m],n].append((hit[NM[m],t,int(s)],C[f'{n}|{w}']))
P={n:load(n) for n in {n for _,n in E}}; NO=[n for n in P if P[n] is None]; NOM=[n for n in P if P[n] and P[n]['mut'] is None]
if __name__=='__main__' and sys.argv[1:]==['need']: print(','.join(NOM)); print('no record',NO,'pool differs',[n for n in P if P[n] and not P[n]['same']]); sys.exit()
def pairs(Ms,Z=100,own=True,kinds=('clear','small')):
    F=[]
    for (m,n),L in sorted(E.items()):
        L=[h for h,c in L if c in kinds]; p=P[n]
        if m not in Ms or p is None or not L: continue
        RA=p['RA']; ex=[h for a,h in p['ae'] if own or a!=m.replace('-chain','-v2')]; s=collections.defaultdict(list); N=collections.defaultdict(list)
        for z in range(Z):
            r=random.Random(z); a=X.order(p,r,'') or [r.choice(RA)]; k=len(a); rm=greedy(p['S'],RA,r) or [r.choice(RA)]; cb=X.comb(p,r); cov=[]; got=set()
            while p['cov']:
                q=sorted(p['cov']); r.shuffle(q); b=max(q,key=lambda j:len(p['cov'][j]-got))
                if not p['cov'][b]-got: break
                cov.append(b); got|=p['cov'][b]
            b=greedy(minimal(p['Pt']+p['V']+ex),RA,r) or [r.choice(RA)]; q=len(b); S={'one':[r.choice(RA)],'coverage':cov or rm[:1],'one_part':rm,'rcs':greedy(p['Pt'],RA,r) or [r.choice(RA)],'random':X.fill(p,r,[],k),'comb':X.fill(p,r,cb,k),'rcsw':a,'learn':b,'rcsw_l':X.fill(p,r,a,q),'comb_l':X.fill(p,r,cb,q),'pool':RA}
            if p['mut'] is not None: S['mut']=X.fill(p,r,greedy(minimal(p['mut']),RA,r) or [r.choice(RA)],k); S['mut_l']=X.fill(p,r,S['mut'],q)
            if p['spec']: S['desc']=p['spec']; S['comb_d']=X.fill(p,r,cb,len(p['spec']))
            for q,t in S.items(): t=set(t); s[q].append(st.mean(bool(h&t) for h in L)); N[q].append(len(t))
        o=dict(model=m,fix=n,project=n.rsplit('_',1)[0],edits=len(L),n={q:st.mean(v) for q,v in N.items()},**{q:st.mean(v) for q,v in s.items()}); o['one']=st.mean(len(h&set(RA))/len(RA) for h in L); F.append(o)
    return F
def show(t,F,D):
    if not F: return
    r=dict(pairs=len(F),edits=sum(f['edits'] for f in F),fixes=len({f['fix'] for f in F}),projects=len({f['project'] for f in F})); print('\n##',t,r)
    for q in('one','coverage','one_part','rcs','random','comb','mut','rcsw','desc','comb_d','rcsw_l','comb_l','mut_l','learn','pool'):
        G=[f for f in F if q in f]
        if G: r[q]=[st.mean(f[q] for f in G),sum(f[q]>.9999 for f in G),st.mean(f['n'][q] for f in G),len(G)]; print('  ',q.ljust(9),round(r[q][0],3),'always',r[q][1],'tests',round(r[q][2],2),'pairs',len(G))
    for a,b in(('rcsw','comb'),('rcsw','mut'),('mut','comb'),('rcs','coverage'),('learn','rcsw_l'),('learn','comb_l'),('learn','mut_l'),('desc','comb_d')):
        G=[f for f in F if a in f and b in f]
        if G: r[a+'-'+b]=ci(G,a,b); print('  ',a,'-',b,*r[a+'-'+b],'better',sum(f[a]-f[b]>.0005 for f in G),'worse',sum(f[a]-f[b]<-.0005 for f in G))
    D[t]=r
def corr(Ms,skip=()):
    T=[]
    for n,p in P.items():
        L=[h for m in Ms for h,c in E.get((m,n),[])]
        if not L or not p or not p['V'] or n in skip: continue
        RA=set(p['RA']); T.append((n.rsplit('_',1)[0],st.mean(len(v)/len(RA) for v in p['V']),st.mean(len(h&RA)/len(RA) for h in L),st.mean(len(p['H'][e]&RA)/len(RA) for e in p['EB'])))
    f=lambda L,i:spearmanr([t[i] for t in L],[t[2] for t in L]).statistic; g=collections.defaultdict(list); [g[t[0]].append(t) for t in T]; r=random.Random(1); q=list(g); B=[[t for z in r.choices(q,k=len(q)) for t in g[z]] for _ in range(3000)]
    def c(i): o=sorted(v for v in (f(b,i) for b in B) if v==v); return round(f(T,i),2),[round(o[int(z*len(o))],2) for z in(.025,.975)]
    return dict(fixes=len(T),weak=c(1),rec1=c(3))
if __name__=='__main__':
    import warnings; warnings.filterwarnings('ignore'); A3=list(NM.values())[:3]; B4=list(NM.values())[3:]; D={}; F=pairs(A3); nd=lambda F:[f for f in F if f['fix'] not in DEV]
    show('A without development fixes',nd(F),D); show('A',F,D); [show('A '+m,[f for f in F if f['model']==m],D) for m in A3]; show('A clear only, without development fixes',nd(pairs(A3,kinds=('clear',))),D)
    G=pairs(B4); show('B without development fixes',nd(G),D); show('B',G,D); [show('B '+m,[f for f in G if f['model']==m],D) for m in B4]; show('B learned without own model, without development fixes',nd(pairs(B4,own=False)),D)
    for t,M in(('A',A3),('B',B4),('A and B',A3+B4)): D['corr '+t]=corr(M); D['corr nodev '+t]=corr(M,DEV); print(t,D['corr '+t],'without development fixes',D['corr nodev '+t])
    json.dump(D,open('cmp6.json','w'),indent=1); json.dump(F+G,open('cmp6_pairs.json','w'),indent=0)
