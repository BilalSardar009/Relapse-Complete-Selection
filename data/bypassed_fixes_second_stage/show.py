import json,glob,sys
for f in sorted(glob.glob(sys.argv[1]+'/*.json')):
    x=json.load(open(f))
    if x['status']!='ok': print('==',x['name'],x['status'],str(x.get('why'))[:200]); continue
    print('==',x['name'],x['seconds'],'s pool',x['pool'],'forms',x['forms'],x['forms_pos'],'real',x['real_witnesses'],'holds code/forms/pos',x['holds_code'],x['holds_forms'],x['holds_pos']); print('   ',{k:(round(v['caught'],2),round(v['size'],1)) for k,v in x['methods'].items()}); print('    first fix: inputs through',x['bypass'].get('through'),'closed later',x['bypass'].get('closed_by_second_fix'),x['bypass'].get('error',''))
