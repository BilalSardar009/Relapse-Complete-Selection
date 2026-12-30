exec(open('final.py').read().replace("for x in sorted(M,key","if 0:\n  pass\nfor x in sorted([],key"))
SG={}
for f in glob.glob('single/*.json'): y=json.load(open(f)); SG[y['fix'][:10]]=y
def single(x):
    n=[len(m) for m in x['minimal']]
    if all(v==1 for v in n): return x['rcs'],x['rcs_size'],'same set as RCS'
    if all(v>1 for v in n): return x['one_mean'],1,'no single part shows the flaw: one test'
    y=SG[x['fix'][:10]]; return y['single'],y['single_size'],'measured in an extra run'
for x in O: x['single'],x['single_size'],x['single_how']=single(x)
print('\n#### one part at a time as baseline')
for t,G in (('all',O),('several',M),('several automatic',[x for x in M if x['source']!='D']),('some way back needs 2+ parts',[x for x in O if any(len(m)>1 for m in x['minimal'])])):
    print(t,len(G),{k:round(st.mean(x[k] for x in G),3) for k in('one_mean','rnd_same','cov_mean','single','rcs','pool')},'incomplete',{k:sum(x[k]<1-eps for x in G) for k in('one_mean','cov_mean','single','rcs')},'RCS>single',sum(x['rcs']>x['single']+eps for x in G),'RCS<single',sum(x['rcs']<x['single']-eps for x in G),'diff',round(st.mean(x['rcs']-x['single'] for x in G),3),boot(G,lambda x:x['rcs']-x['single']),'single>cov',sum(x['single']>x['cov_mean']+eps for x in G),'single<cov',sum(x['single']<x['cov_mean']-eps for x in G),'states',st.median(x['rcs_runs'] for x in G),'parts',st.median(x['k'] for x in G))
print([(x['project'],x['cve'][:15],round(x['single'],2),round(x['rcs'],2)) for x in O if x['rcs']>x['single']+eps])
rows=list(csv.DictReader(open('final_per_fix.csv'))); H={x['fix'][:10]:x for x in O}
for r in rows: x=H[r['fix']]; r['one_part_removal']=x['single']; r['one_part_removal_size']=x['single_size']; r['one_part_removal_source']=x['single_how']
w=csv.DictWriter(open('final_per_fix.csv','w'),rows[0].keys()); w.writeheader(); w.writerows(rows)
