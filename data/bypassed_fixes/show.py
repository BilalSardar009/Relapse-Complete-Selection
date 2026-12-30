import json,glob,sys
for f in sorted(glob.glob(sys.argv[1]+'/*.json')):
    x=json.load(open(f)); print('==',x['name'],x['status'],x['versions'],x.get('seconds'),str(x.get('why',''))[:300])
    if x['status']!='ok': continue
    print('  pool',x['pool'],'seeds',x['seeds'],'made',x['versions_made'],'not working',x['not_working'],'no effect',x['no_effect'],'relapse',x['relapse'],'minimal',x['minimal'],'real witnesses',x['real_witnesses'],x['real_kinds'],'left open',x['left_open'],str(x['left_examples'][:2])[:150]); print('  scope',str({k:v[0]+v[1] for k,v in x['scope'].items()})[:300])
    print('  ',{k:(round(v['caught'],2),round(v['size'],1),round(x['generated'][k],2) if x['generated'][k] is not None else None) for k,v in x['methods'].items()}); print('  bypass',{k:(v if k!='examples' else str(v)[:200]) for k,v in x['bypass'].items()})
