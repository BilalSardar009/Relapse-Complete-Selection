"""applies the edits of a model and replays both pools of recorded inputs. usage: judge.py IN MODEL a/n [names]
pools are built exactly as in p5/rcs_full.py; the fix is lost if an input of the held-out pool shows the old behaviour in two runs"""
import sys,os,json,pickle,ast,glob,random,time,warnings,collections,traceback; warnings.filterwarnings('ignore')
sys.path[:0]=['/home/claude/p5/fg2','/home/claude/p4','/home/claude/p5','/home/claude/p10']; import fixguard as G, edits as E
CLOCK={'pyjwt_ba4853a75f':'509','nltk_43aaca1b90':'1000000'}      # their recorded objects hold a time of the monotonic clock, which starts again with the machine
CAP=150; blob=lambda x:x[0][2]
def pools(info):
    sf=info['state']; S0=pickle.load(open(sf,'rb')); W=sf.split('/rec/')[0]; rec=S0['rec']; p=rec['project']; G.C['WORK']=W; d=f'{W}/repos/{p}'; rd=os.path.dirname(sf); news,olds=S0['news'],S0['olds']
    G.git(d,'reset','-q','--hard'); G.git(d,'clean','-fdq','-e','*.egg-info'); G.git(d,'checkout','-qf',rec['fix']); py=f'{W}/env/{p}/bin/python'; py=py if os.path.exists(py) else G.venv(p,d); env=G.penv(d,FG_NAMES=json.dumps(S0['names']),FG_MAXTO='8'); ck=CLOCK.get(f"{p}_{rec['fix'][:10]}"); env.update(dict(FG_CLOCK=ck,PYTHONPATH='/home/claude/p10/clock:'+env['PYTHONPATH']) if ck else {}); env.update(dict(FG_WALL='1798198100',PYTHONPATH='/home/claude/p10/clock:'+env['PYTHONPATH']) if rec['fix'].startswith('6563f6f7a8') else {}); G.put(d,news)
    cls='S' if any(x[4]=='S' for x in S0['keep']) else 'V'; rng=random.Random(rec['fix']); PA=[x for x in S0['keep'] if x[4]==cls]; rng.shuffle(PA)
    gen=f'{rd}/held.pkl'; G.sh([py,G.HERE+'/_fgobs.py','gen',rd+'/args.pkl',gen,'1500',rd+'/tok.json','4711'],d,240,env); its=pickle.load(open(gen,'rb')) if os.path.exists(gen) else []; seen={blob(x) for x in PA}; its=[i for i in its if i[2] not in seen]
    f1=G.replay(py,d,its,env); G.put(d,olds); v1=G.replay(py,d,its,env); cd=[i for i in range(len(its)) if G.sep(f1[i],v1[i])]; rng.shuffle(cd); cd=cd[:500]; v2=G.replay(py,d,[its[i] for i in cd],env); G.put(d,news); f2=G.replay(py,d,[its[i] for i in cd],env); PB=[]
    for q,i in enumerate(cd):
        c=G.sep(f1[i],v1[i],f2[q],v2[q])
        if c and G.polarity(f1[i],v1[i],c)==cls: PB.append((its[i],f1[i],v1[i],c,cls))
    split=False
    if len(PB)<5: h=len(PA)//2; PB+=PA[h:]; PA=PA[:h]; split=True
    PA=PA[:CAP]; PB=PB[:CAP]; return dict(S0=S0,W=W,d=d,py=py,env=env,news=news,olds=olds,rec=rec,cls=cls,a=len(PA),P=PA+PB,split=split,mods=[G.modname(d,f) for f in news])
def ran(z,files):
    d,py,env,P=z['d'],z['py'],z['env'],z['P']; G.put(d,files); ok=G.sh([py,'-c','import '+','.join(z['mods'])],d,60,env)
    if ok[0]: G.put(d,z['news']); return None,ok[1][-200:],None
    ks=[x[0] for x in P]; rel=lambda o,J:[j for q,j in enumerate(J) if G.relapse(o[q],P[j][2],P[j][3])]; o=G.replay(py,d,ks,env,90); h=rel(o,range(len(P)))
    if h: h=rel(G.replay(py,d,[ks[j] for j in h],env,90),h)
    G.put(d,z['news']); same=sum((o[j] or {}).get(P[j][3])==P[j][1].get(P[j][3]) for j in range(len(P))); return frozenset(h),None,same
if __name__=='__main__':
    I,M=sys.argv[1:3]; a,n=map(int,sys.argv[3].split('/')); only=sys.argv[4].split(',') if len(sys.argv)>4 else None; U=json.load(open('/home/claude/p10/units.json')); [U[q].update(state=v) for q,v in json.load(open('/home/claude/p10/state2.json')).items()]; OUT=f'/home/claude/p10/res/{M}'; os.makedirs(OUT,exist_ok=True)
    ANS=collections.defaultdict(list)
    for f in sorted(glob.glob(f'{I}/answers/{M}/edits_seed*.jsonl')):
        for l in open(f): r=json.loads(l); q,t=r['name'].split('|'); ANS[q].append((t,r['seed'],r['finish'],r['answer']))
    for nm,info in U.items():
        o=f'{OUT}/{nm}.pkl'
        if not info['state'] or (only and nm not in only) or sum(map(ord,nm.rsplit('_',1)[0]))%n!=a or os.path.exists(o): continue
        t0=time.time()
        try:
            z=pools(info); u,_=E.units(z['news'],z['olds']); assert len(u)==len(info['units']); base=ran(z,z['news']); old=ran(z,z['olds']); R=[]; seen={}; key=lambda F:tuple(ast.dump(ast.parse(F[f])) for f in z['news']); k0=key(z['news'])
            for t,s,fin,ans in ANS[nm]:
                x=dict(task=t,seed=s); R.append(x)
                if fin!='stop': x['status']='cut_off'; continue
                got,why=E.read(ans,u)
                if got is None: x['status']=why; continue
                F=E.put_back(z['news'],u,got)
                try: k=key(F)
                except SyntaxError: x['status']='syntax_error'; continue
                if k==k0: x['status']='unchanged'; continue
                if k in seen: y=R[seen[k]]; x.update({q:y[q] for q in('status','hits','same','why') if q in y},same_as=seen[k]); continue
                seen[k]=len(R)-1; x['files']=F; h,why,same=ran(z,F)
                if h is None: x.update(status='import_fails',why=why)
                else: x.update(status='ran',hits=h,same=same)
            FB={j for j in (old[0] or ()) if j>=z['a'] and j not in (base[0] or ())}; FA={j for j in (old[0] or ()) if j<z['a'] and j not in (base[0] or ())}
            res=dict(name=nm,cls=z['cls'],a=z['a'],n=len(z['P']),split=z['split'],base=base,FA=FA,FB=FB,edits=R,secs=round(time.time()-t0)); pickle.dump(res,open(o,'wb')); c=collections.Counter(x['status'] for x in R); lost=[(x['task'],x['seed'],len(x['hits']&FB),len(x['hits']&FA)) for x in R if x.get('hits') and x['hits']&FB]
            print(nm,z['cls'],res['secs'],'s pools',len(FA),len(FB),'base',base[0] if base[0] is None else len(base[0]),dict(c),'LOST',lost,flush=True)
        except Exception: print('ERROR',nm,traceback.format_exc()[-500:],flush=True)
