"""coverage + one-part removal from the full records, also cut to the number of tests of RCS"""
import pickle,glob,random,statistics as st,json,sys,os,csv
def greedy(sets,items,r):
    left=[s for s in sets if s]; t=[]
    while left:
        c={j:sum(j in s for s in left) for j in items}; m=max(c.values()); 
        if not m: break
        b=r.choice(sorted(j for j in c if c[j]==m)); t.append(b); left=[s for s in left if b not in s]
    return t
def one(p):
    x=pickle.load(open(p,'rb')); H,RA,EB,cov,k=x['H'],x['RA'],x['EB'],x['cov'],x['k']; f=lambda t:sum(bool(H[e]&set(t)) for e in EB)/len(EB); S=[H[frozenset([i])]&RA for i in range(k) if H.get(frozenset([i]))]; S=[s for s in S if s]; n=len(x['T']); o=dict(name=os.path.basename(p)[:-4],k=k,rcs=f(x['T']),n=n,pool=f(RA)); R={a:[] for a in('single','cov','both','both_size','both_cut','removal_cut_then_random','rand')}
    for q in range(100):
        r=random.Random(q); rm=greedy(S,sorted(RA),r) or [r.choice(sorted(RA))]; cv=[]
        if cov:
            got=set(); 
            while True:
                z=sorted(cov); r.shuffle(z); b=max(z,key=lambda j:len(cov[j]-got))
                if not cov[b]-got: break
                cv.append(b); got|=cov[b]
        both=rm+[c for c in cv if c not in rm]; mix=[]                 # taken in turn, so that a cut set holds both kinds
        for i in range(max(len(rm),len(cv))): mix+=[z[i] for z in(rm,cv) if i<len(z) and z[i] not in mix]
        rest=[j for j in RA if j not in both]; r.shuffle(rest); fill=lambda t:(t+rest)[:n]
        R['single'].append(f(rm)); R['cov'].append(f(cv or rm[:1])); R['both'].append(f(both)); R['both_size'].append(len(both)); R['both_cut'].append(f(fill(mix))); R['removal_cut_then_random'].append(f(fill(rm+[c for c in cv if c not in rm]))); R['rand'].append(f(r.sample(sorted(RA),min(n,len(RA)))))
    o.update({a:st.mean(v) for a,v in R.items()}); o['multi']=any(len(m)>1 for m in x['Min']); return o
if __name__=='__main__':
    O=[one(p) for p in sorted(glob.glob('fullrec/*.pkl'))]; E=5e-4
    print(len(O)); [print(a,round(st.mean(o[a] for o in O),4)) for a in('single','cov','both','both_size','both_cut','removal_cut_then_random','rand','rcs','n','pool')]
    for a in('both','both_cut','removal_cut_then_random'): print('RCS vs',a,'b/e/w',sum(o['rcs']>o[a]+E for o in O),sum(abs(o['rcs']-o[a])<=E for o in O),sum(o['rcs']<o[a]-E for o in O))
    for o in O:
        if abs(o['rcs']-o['both'])>E or abs(o['rcs']-o['both_cut'])>E: print({a:(round(b,3) if isinstance(b,float) else b) for a,b in o.items()})
    json.dump(O,open('comb.json','w'))
