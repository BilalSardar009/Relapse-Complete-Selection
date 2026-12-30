"""exploration on data already seen (both runs, four models); nothing here is a test"""
import pickle,json,os,random,statistics as st,collections,contextlib,io
import cmpw2; from cmpw2 import rows,FOLD
from scipy.stats import spearmanr
MS=['gptoss-120b','qwen38-27b','dsv4-flash','glm53-flash']; ALL=MS+[m+'-v2' for m in MS]
def load():
    D={}
    for M in ALL:
        C=json.load(open(f'class_{M}.json'))
        for n in sorted(os.listdir(f'ress/{FOLD[M]}')):
            if not n.endswith('.edits.pkl'): continue
            n=n[:-10]
            if not os.path.exists(f'rcsw/{n}.pkl') or not os.path.exists(f'ress/{FOLD[M]}/{n}.pkl'): continue
            for y in pickle.load(open(f'ress/{FOLD[M]}/{n}.edits.pkl','rb'))['edits']:
                if y.get('model',M)!=M or not y['lost'] or 'same_as' in y: continue
                q=f"{n}|{y['task']}|{y['seed']}"; k=next((c for c in('false','prompt','small') if n in C.get(c,[]) or q in C.get(c,[])),'clear')
                D.setdefault(n,[]).append(dict(M=M,kind=k,hits=y['hits'],task=y['task'],seed=y['seed'],files=y.get('files')))
    return D
if __name__=='__main__':
    D=load(); print(len(D),sum(map(len,D.values())))
    # per test: share of weaker versions noticed vs share of edits noticed, inside a fix
    R=[];X=[];Y=[];Z=[]
    for n,E in D.items():
        E=[e for e in E if e['kind'] in('clear','small')]
        if not E: continue
        F=next(f'ress/{FOLD[e["M"]]}/{n}.pkl' for e in E); x=pickle.load(open(F,'rb')); RA=x['RA']; w=pickle.load(open(f'rcsw/{n}.pkl','rb')); V=[f[3]&RA for f in w['F'] if f[3] and f[3]&RA]
        if not V: print('no versions',n,len(E)); continue
        S={j:sum(j in v for v in V)/len(V) for j in RA}; T={j:st.mean(j in e['hits'] for e in E) for j in RA}; r=spearmanr(list(S.values()),list(T.values())).statistic if len(set(S.values()))>1 and len(set(T.values()))>1 else None
        one=st.mean(sum(j in x['H'][e] for e in x['EB'])/len(x['EB']) for j in RA)
        X.append(st.mean(S.values())); Y.append(st.mean(T.values())); Z.append(one); R.append(r); print(n,'versions',len(V),'mean share weaker',round(X[-1],2),'edits',round(Y[-1],2),'REC1',round(one,2),'within rho',None if r is None else round(r,2),'edits',len(E),'tests',len(RA))
    print('ACROSS fixes: weaker share vs edits',spearmanr(X,Y),' REC1 vs edits',spearmanr(Z,Y)); q=[r for r in R if r is not None]; print('within: mean rho',st.mean(q),'positive',sum(r>0 for r in q),'of',len(q))
