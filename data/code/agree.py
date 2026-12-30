import csv,collections,json
K={r['item']:r for r in csv.DictReader(open('rating_key.csv'))}; A={r['item']:r for r in csv.DictReader(open('/home/claude/blind/ratings.csv'))}
C=collections.Counter((K[i]['what the tool found'],A[i]['rating']) for i in K); print(C)
src={r['fix']:r for r in csv.DictReader(open('final_per_fix.csv'))}; S=collections.defaultdict(list)
for i in K: 
    if K[i]['what the tool found']=='way back': S[K[i]['fix']].append(A[i]['rating']=='yes')
print('fixes with >=2 confirmed',sum(sum(v)>=2 for v in S.values()),'all confirmed',sum(all(v) for v in S.values()),'none',sum(not any(v) for v in S.values()),'one',sum(sum(v)==1 for v in S.values()))
bs=collections.defaultdict(collections.Counter)
for f,v in S.items(): bs[src[f]['source']]['yes']+=sum(v); bs[src[f]['source']]['all']+=len(v); bs[src[f]['source']]['fixes2']+=sum(v)>=2; bs[src[f]['source']]['fixes']+=1
print({k:dict(v) for k,v in bs.items()})
def m(G,k): return round(sum(float(src[f][k]) for f in G)/len(G),3)
for t,G in(('>=2 confirmed',[f for f in S if sum(S[f])>=2]),('all confirmed',[f for f in S if all(S[f])])): print(t,len(G),len({src[f]['project'] for f in G}),{k:m(G,k) for k in('one_mean','random_same_size','coverage_mean','one_part_removal','rcs')},'RCS>cov',sum(float(src[f]['rcs'])>float(src[f]['coverage_mean'])+.0005 for f in G),'RCS>single',sum(float(src[f]['rcs'])>float(src[f]['one_part_removal'])+.0005 for f in G))
for i in K:
    a,b=K[i]['what the tool found'],A[i]['rating']
    if (a=='way back')!=(b=='yes'): print(i,K[i]['project'],K[i]['cve'],'TOOL',a,'RATER',b,'|',A[i]['reason'][:170])
print('\n=== wide reading: same kind of harm at another place counts')
W=set('F06-1 F11-1 F11-2 F11-4 F11-5 F11-6 F11-7 F12-1 F12-2 F12-3 F33-1 F33-3 F33-4 F33-5 F36-1 F36-3 F36-4 F41-2 F41-4 F41-5'.split()); S2=collections.defaultdict(list); c=collections.Counter()
for i in K:
    y=A[i]['rating']=='yes' or i in W; c[(K[i]['what the tool found'],y)]+=1
    if K[i]['what the tool found']=='way back': S2[K[i]['fix']].append(y)
print(c,'fixes >=2',sum(sum(v)>=2 for v in S2.values()),'all confirmed',sum(all(v) for v in S2.values()))
for t,G in(('>=2 confirmed',[f for f in S2 if sum(S2[f])>=2]),('all confirmed and >=2',[f for f in S2 if all(S2[f])])): print(t,len(G),len({src[f]['project'] for f in G}),{k:m(G,k) for k in('one_mean','random_same_size','coverage_mean','one_part_removal','rcs')},'RCS>cov',sum(float(src[f]['rcs'])>float(src[f]['coverage_mean'])+.0005 for f in G),'RCS<cov',sum(float(src[f]['rcs'])<float(src[f]['coverage_mean'])-.0005 for f in G),'RCS>single',sum(float(src[f]['rcs'])>float(src[f]['one_part_removal'])+.0005 for f in G))
R=list(src.values()); f=float
print('best of coverage and one-part removal below RCS in',[(r['project'],r['cve'][:15],round(max(f(r['coverage_mean']),f(r['one_part_removal'])),3),round(f(r['rcs']),3)) for r in R if max(f(r['coverage_mean']),f(r['one_part_removal']))<f(r['rcs'])-.0005])
M2=[r for r in R if len(json.loads(r['ways_back']))>1]; print('mean of best of the two on',len(M2),round(sum(max(f(r['coverage_mean']),f(r['one_part_removal'])) for r in M2)/len(M2),4),'RCS',round(sum(f(r['rcs']) for r in M2)/len(M2),4))
