import json,final as F,random; from cmpw2 import ci
D={}; A=[f for f in F.pairs(F.V2) if f['fix'] not in F.DEV]; F.show('main3 nodev',[f for f in A if f['model'] in F.T3],D); F.show('gptoss nodev',[f for f in A if f['model']==F.V2[0]],D)
P=[f for f in json.load(open('cmp6_pairs.json')) if f['fix'] not in F.DEV]
allp=[f for f in A if f['model'] in F.T3]+P; print('POOLED pairs',len(allp),'edits',sum(f['edits'] for f in allp),'fixes',len({f['fix'] for f in allp}),'projects',len({f['project'] for f in allp}))
import statistics as st
for q in('comb','mut','rcsw','learn'): G=[f for f in allp if q in f]; print(q,round(st.mean(f[q] for f in G),3),len(G)); D['pooled '+q]=st.mean(f[q] for f in G)
def ci2(G,a,b): return ci(G,a,b)
for a,b in(('rcsw','comb'),('rcsw','mut'),('mut','comb'),('learn','rcsw_l'),('learn','comb_l')): G=[f for f in allp if a in f and b in f]; D['pooled '+a+'-'+b]=[*ci2(G,a,b),len(G)]; print(a,b,*D['pooled '+a+'-'+b])
G=[f for f in P if 'mut_l' in f]; D['fresh learn-mut_l']=[*ci(G,'learn','mut_l'),len(G)]; print('fresh',D['fresh learn-mut_l'])
json.dump(D,open('pool6.json','w'),indent=1)
