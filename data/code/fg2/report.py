import json, glob, math, random, collections, csv, os
def load(d): return [json.load(open(f)) for f in sorted(glob.glob(d+'/*.json')) if not os.path.basename(f).startswith('_')]
def wilson(k,n,z=1.96):
    if not n: return (0,1)
    p=k/n; a=1+z*z/n; c=p+z*z/(2*n); h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)); return max(0,(c-h)/a),min(1,(c+h)/a)
def boot(rows,num,den,B=2000):
    """95% interval that resamples whole projects, because fixes of one project are not independent"""
    g=collections.defaultdict(list); [g[r['project']].append(r) for r in rows]; ks=list(g); R=random.Random(1); v=[]
    if len(ks)<2: return None
    for _ in range(B):
        s=[r for k in R.choices(ks,k=len(ks)) for r in g[k]]; d=sum(map(den,s))
        if d: v.append(sum(map(num,s))/d)
    v.sort(); return v[int(.025*len(v))],v[int(.975*len(v))]
def frac(k,n,ci=None):
    if not n: return '0/0 (no data)'
    if k in(0,n): ci=None      # resampling cannot give an interval at 0% or 100%
    lo,hi=ci or wilson(k,n); return f'{k}/{n} = {100*k/n:.1f}%  [95% CI {100*lo:.1f} to {100*hi:.1f}{", projects resampled" if ci else ", Wilson"}]'
def sec(r): return [w for w in r.get('weakenings',[]) if w.get('relapse') and w.get('security_inputs')]
def summary(rows,sel=None):
    P=print; ok=[r for r in rows if r['status']=='ok']; S=[r for r in ok if r.get('fix_has_security_witness')]; out={}
    P('A. WHAT WAS RUN'); 
    if sel: P('   advisories in the chosen projects:',sum(s[0] for s in sel),'| fixes selected:',sum(s[1] for s in sel),'| skipped:',dict(sum((collections.Counter(s[2]) for s in sel),collections.Counter())))
    P('   fixes analysed:',len(rows),'| outcome:',dict(collections.Counter(r['status'] for r in rows)))
    P('   fixes with a confirmed security witness:',len(S),'from',len({r['project'] for r in S}),'projects')
    P('\nB. PLAIN MEASURE (what a simple revert test would report)')
    T=[r for r in rows if r['status'] in('ok','no_witness')]; P('   full removal caught by the project tests, all testable fixes:  ',frac(sum(bool(r['full_removal_caught']) for r in T),len(T)))
    P('   full removal caught, fixes with a security witness:            ',frac(sum(bool(r['full_removal_caught']) for r in S),len(S)))
    P('\nC. NEW METRIC: FIX PROTECTION COVERAGE (relapse cuts caught / relapse cuts)')
    n=lambda r:len(sec(r)); c=lambda r:sum(bool(w['caught']) for w in sec(r)); a,b=sum(map(c,S)),sum(map(n,S)); P('   pooled over all cuts:   ',frac(a,b,boot(S,c,n) if b else None))
    Q=[r for r in S if n(r)]; fp=[c(r)/n(r) for r in Q]; P('   mean over fixes:        ',f'{sum(fp)/len(fp):.3f} over {len(fp)} fixes' if fp else 'no data')
    sil=lambda r:int(n(r)>c(r)); k=sum(map(sil,Q)); P('   fixes with at least one SILENT relapse cut:                    ',frac(k,len(Q),boot(Q,sil,lambda r:1) if Q else None))
    H=[r for r in Q if r['full_removal_caught']]; h=sum(map(sil,H)); P('   HIDDEN GAP: revert test says protected, yet a cut is silent:   ',frac(h,len(H),boot(H,sil,lambda r:1) if H else None)); out.update(sec=len(S),silent=(k,len(Q)),hidden=(h,len(H)))
    P('\nD. AGAINST ORDINARY MUTATION TESTING (same weakenings, same tests)')
    A=[(r,w) for r in S for w in r['weakenings'] if w.get('caught') is not None]; sv=[(r,w) for r,w in A if not w['caught']]; rl=[x for x in sv if x[1].get('relapse') and x[1].get('security_inputs')]
    P('   weakenings executed:',len(A),'| surviving the tests:',len(sv),'| of these, shown to restore vulnerable behaviour:',frac(len(rl),len(sv)))
    P('   (the others are what a plain mutation score would also report as gaps, without evidence that they matter)')
    P('\nE. RELAPSE CONTRACTS'); 
    U=[r for r in S if r.get('heldout')]; g=sum(r['heldout']['relapse_guided'] for r in U); m=sum(r['heldout']['unseen_weakenings'] for r in U); rv=sum(sum(r['heldout']['random_same_size_of_20_draws']) for r in U)
    P('   unseen weakenings detected, cut-guided contract:              ',frac(g,m)); P('   unseen weakenings detected, same number of random witnesses:  ',f'{rv}/{20*m} = {100*rv/(20*m):.1f}% (20 draws)' if m else 'no data')
    sz=[r['contract_size'] for r in S]; P('   contract size (inputs): ',f'median {sorted(sz)[len(sz)//2]}, max {max(sz)}' if sz else '-')
    L=[(r,l) for r in S for l in r.get('later',[])]; ch=[(r,l) for r,l in L if l['patched_files_unchanged']<l['files'] and l['live']]; al=[(r,l) for r,l in ch if l['forbid_alarm']]; sn=[(r,l) for r,l in ch if l['snapshot_alarm']]
    P('   later versions replayed:',len(L),'| with the patched file changed and the contract still executable:',len(ch),'| not executable any more:',sum(not l['live'] for _,l in L))
    P('   alarms of the forbidden-behaviour contract (each needs manual review):',frac(len(al),len(ch))); P('   alarms of ordinary snapshot assertions on the same inputs:            ',frac(len(sn),len(ch)))
    out.update(held=(g,m,rv),alarm=(len(al),len(ch)),snap=(len(sn),len(ch))); return out
def decide(o):
    P=print; k,n=o['silent']; h,m=o['hidden']; g,u,rv=o['held']; a,c=o['alarm']; s,_=o['snap']
    R=[('G1 enough evidence: at least 25 fixes with a security witness',o['sec']>=25,o['sec']),
       ('G2 the problem is real: at least 10% of these fixes have a silent relapse cut',n>0 and k/n>=.10,f'{k}/{n}'),
       ('G3 the metric adds something: hidden gap in at least 10% of fixes that a revert test calls protected',m>0 and h/m>=.10,f'{h}/{m}'),
       ('G4 contracts survive rewrites: alarms in at most 5% of changed later versions, and fewer than snapshots',c>0 and a/c<=.05 and a<s,f'{a}/{c} against {s}/{c}'),
       ('G5 cut guidance helps: at least 10 points better than random witnesses on unseen weakenings',u>0 and g/u-rv/(20*u)>=.10,f'{g}/{u} against {rv}/{20*u}')]
    for t,p,v in R: P('  PASS ' if p else '  FAIL ',t,'->',v)
    P('\n  HOW TO READ THIS\n  If G1, G2 and G3 all pass, the metric paper is viable.\n  If G4 also passes, the contract can be claimed as a second contribution; if not, present it only as a by-product.\n  If G5 fails, do not claim that cut guidance selects better inputs.')
def tables(rows,d):
    with open(d+'/per_fix.csv','w',newline='') as f:
        w=csv.writer(f); K=['project','cve','fix','date','lines','candidates','status','seed','stable_tests','failing_at_baseline','usable_reaching_tests','inputs','carved','raw_differences','witnesses','full_removal_failing_tests','full_removal_caught','relapse_security','caught_security','FPC_security','relapse_weakenings','caught_weakenings','FPC','contract_size','secs','why']; w.writerow(K); [w.writerow([r.get(k,'') for k in K]) for r in rows]
    with open(d+'/per_weakening.csv','w',newline='') as f:
        w=csv.writer(f); w.writerow(['project','cve','kind','where','relapse','security_inputs','relapse_inputs','failing_tests','full_suite_failing','caught'])
        for r in rows:
            for x in r.get('weakenings',[]): w.writerow([r['project'],r['cve'],x['kind'],x['desc'],x.get('relapse'),x.get('security_inputs',''),x.get('relapse_inputs'),x.get('failing_tests',''),x.get('full_suite_failing',''),x.get('caught')])
    n=0
    with open(d+'/manual_review.csv','w',newline='') as f:
        w=csv.writer(f); w.writerow(['type','project','cve','fix_commit_url','weakening_or_later_commit','function','observation','fixed_version','vulnerable_version','input','commit is the real fix? (yes/no)','rater_1: vulnerability restored? (yes/no/unclear)','rater_2','notes'])
        for r in rows:
            u=f"https://github.com/{r.get('repo','')}/commit/{r.get('fix','')}"
            for x in sec(r):
                if not x['caught']: e=x.get('example',{}); n+=1; w.writerow(['silent relapse cut',r['project'],r['cve'],u,x['kind']+' '+x['desc'],e.get('function'),e.get('level'),e.get('fixed'),e.get('vulnerable'),e.get('args'),'','','',''])
            for l in r.get('later',[]):
                if l['forbid_alarm']: n+=1; q=r['contract'][0]; w.writerow(['contract alarm in later version',r['project'],r['cve'],u,f"https://github.com/{r.get('repo','')}/commit/{l['commit']}",q['function'],q['level'],q['fixed'],q['forbidden'],'','','','',''])
    return n
