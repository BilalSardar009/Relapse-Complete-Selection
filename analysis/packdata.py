import os,json,pickle,shutil,glob,zipfile
os.chdir('/home/claude/p10'); D='/home/claude/paper/zip/data/maintenance_edits'; shutil.rmtree(D,ignore_errors=True); os.makedirs(D+'/scripts'); os.makedirs(D+'/readings')
for f in ['RULES.txt','prompts_edits.jsonl','prompts_edits2.jsonl','mainw.json','cmpw2.json']+glob.glob('silent*.json'): 
    if os.path.exists(f): shutil.copy(f,D)
for f in glob.glob('FROZEN*.sha256'): shutil.copy(f,D)
for f in glob.glob('class_*.json'): shutil.copy(f,D+'/readings')
for f in ['edits.py','judge.py','judge_multi.py','hook.py','rcst_edit.py','rcs_edit.py','rcs_all.py','rcsw.py','review.py','rdt.py','total2.py','total3.py','cmpw2.py','cond.py','rob.py','mainw.py','silent.py','readtests.py','cross5.py','openm.py','mk_check.py','mk2.py']:
    if os.path.exists(f): shutil.copy(f,D+'/scripts')
    else: print('missing',f)
shutil.copy('/home/claude/p7/ops.py',D+'/scripts'); shutil.copy('/home/claude/paper/maint.py',D+'/scripts'); shutil.copy('kit/tdsc-models/models.json',D); shutil.copy('kit/tdsc-models/gen.py',D+'/scripts')
z=zipfile.ZipFile(D+'/answers.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)
for r,t in(('in5v2/answers','main_run'),('in5/answers','first_run')):
    for f in sorted(glob.glob(r+'/**/*.jsonl',recursive=True)):
        z.write(f,t+'/'+os.path.relpath(f,r))
z.close(); O=[]
for f in sorted(glob.glob('res/*/*.pkl')):
    m,n=f.split('/')[1],f.split('/')[2][:-4]; r=pickle.load(open(f,'rb'))
    if 'edits' not in r: continue
    for e in r['edits']: h=e.get('hits') or (); O.append(dict(model=m,fix=n,task=e['task'],seed=e['seed'],status=e['status'],held_out_inputs_that_show_the_loss=len(set(h)&set(r['FB'])),held_out_inputs=len(r['FB'])))
for d in('rest/v2','rest/both','rest/gptoss-120b','rest/glm53-flash'):
    for f in sorted(glob.glob(d+'/*.edits.pkl')):
        x=pickle.load(open(f,'rb'))
        for e in x['edits']: O.append(dict(model=e.get('model',d.split('/')[1]),fix=os.path.basename(f)[:-10],task=e['task'],seed=e['seed'],status=e['status'],lost=bool(e['lost'])))
open(D+'/judge_results.jsonl','w').write('\n'.join(map(json.dumps,O))+'\n'); shutil.copytree('tst5',D+'/open_model_tests_judged',ignore=shutil.ignore_patterns('*.pkl','lock_*'))
os.makedirs(D+'/weaker_versions')
for f in glob.glob('rcsw/*.pkl'):
    w=pickle.load(open(f,'rb')); json.dump(dict(made=w['made'],run=w['run'],versions=[dict(kind=a,operator=b,where=str(c),inputs_that_get_through=None if h is None else len(h)) for a,b,c,h in w['F']]),open(D+'/weaker_versions/'+os.path.basename(f)[:-4]+'.json','w'))
A=D+'/further_analyses'; os.makedirs(A+'/standard_mutation'); os.makedirs(A+'/stopping_rule')
for f in ['final.py','final.txt','final.json','desc_rec.py','desc_rec.json','rcsc.py','rcs_spec.py','explore.py','explore2.py','lomo.py','rev1.py','rev2.py']: shutil.copy(f,A)
shutil.copy('/home/claude/paper/more.py',A); shutil.copy('kit2/RULES_fresh.txt',D)
for f in glob.glob('rcsc/*.pkl'):
    w=pickle.load(open(f,'rb')); json.dump(dict(made=w['made'],run=w['run'],versions=[dict(kind=a,operator=b,where=str(c),inputs_that_get_through=None if h is None else len(h)) for a,b,c,h in w['F']]),open(A+'/standard_mutation/'+os.path.basename(f)[:-4]+'.json','w'))
for f in glob.glob('ress/spec/*.json'): shutil.copy(f,A+'/stopping_rule')
N=D+'/confirmation_run'; os.makedirs(N+'/scripts'); os.makedirs(N+'/standard_mutation')
for f in ['class6.json','cmp6.json','cmp6.txt','cmp6_pairs.json','total6.json','pool6.json','pool6.txt','proj6_A.json']+glob.glob('silent6_q*flash-next.json')+glob.glob('silent6_nemo*.json')+glob.glob('silent6_gran*.json'): shutil.copy(f,N)
for f in ['prep6.py','review6.py','review7.py','rdt7.py','mkclass6.py','cmp6.py','total6.py','pool6.py','proj6.py','rcst_fast.py','restore_tmp.py','kit2/fresh.py','kit2/fresh.sbatch','kit2/fresh_submit.sh','kit2/units_fresh.json','kit2/fix/fix_qwen.sh','/home/claude/paper/fresh_text.py','/home/claude/paper/fresh_supp.py']: shutil.copy(f,N+'/scripts')
z=zipfile.ZipFile(N+'/answers.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)
for f in sorted(glob.glob('in6/answers_fresh/*/*')):
    if 'state_round' not in f: z.write(f,os.path.relpath(f,'in6/answers_fresh'))
z.close(); Q=[]
for m in ['qwen38-flash-next','nemotron35-30b','granite33-8b','gptoss-120b-chain','qwen38-27b-chain','dsv4-flash-chain','glm53-flash-chain']:
    for f in sorted(glob.glob(f'res/{m}/*.pkl')):
        r=pickle.load(open(f,'rb'))
        for e in r['edits']: h=e.get('hits') or (); Q.append(dict(model=m,fix=os.path.basename(f)[:-4],task=e['task'],seed=e['seed'],status=e['status'],held_out_inputs_that_show_the_loss=len(set(h)&set(r['FB'])),held_out_inputs=len(r['FB'])))
for f in sorted(glob.glob('rest/v6/*.edits.pkl')):
    for e in pickle.load(open(f,'rb'))['edits']: Q.append(dict(model=e['model'],fix=os.path.basename(f)[:-10],task=e['task'],seed=e['seed'],status=e['status'],lost=bool(e['lost'])))
open(N+'/judge_results.jsonl','w').write('\n'.join(map(json.dumps,Q))+'\n'); print('new test',len(Q))
print(len(O)); os.system(f'du -sh {D} {D}/*|tail -20')
