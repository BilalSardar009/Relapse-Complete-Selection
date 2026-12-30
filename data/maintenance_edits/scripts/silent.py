"""rule 6: do the project tests that exercise the changed functions still give their earlier result? usage: silent.py MODEL OUT names"""
import sys,os,json,pickle; import judge as J, fixguard as G
M,O=sys.argv[1:3]; U=json.load(open('units.json')); [U[q].update(state=v) for q,v in json.load(open('state2.json')).items()]; R=json.load(open(O)) if os.path.exists(O) else {}
for n in sys.argv[3].split(','):
    if n in R: continue
    r=pickle.load(open(f'res/{M}/{n}.pkl','rb')); sf=U[n]['state']; S0=pickle.load(open(sf,'rb')); W=sf.split('/rec/')[0]; rec=S0['rec']; p=rec['project']; G.C['WORK']=W; d=f'{W}/repos/{p}'; rd=os.path.dirname(sf); news=S0['news']; py=f'{W}/env/{p}/bin/python'
    G.git(d,'reset','-q','--hard'); G.git(d,'clean','-fdq','-e','*.egg-info'); G.git(d,'checkout','-qf',rec['fix']); ids=sorted({l.rstrip('\n').split('\t')[2] for l in open(rd+'/tests.txt')}-{'?'}) if os.path.exists(rd+'/tests.txt') else []
    ids=[i for i in ids if os.path.exists(f"{d}/{i.split('::')[0]}")]; files=sorted({i.split('::')[0] for i in ids}); tg=ids if 0<len(ids)<=400 else files; env=G.penv(d); a,_,o=G.pytest(py,d,tg,env,400); b,_,_=G.pytest(py,d,tg,env,400); ok={k for k in (a or {}) if a[k]=='pass'==(b or {}).get(k)}; Q=[]
    for x in r['edits']:
        if not(x.get('hits') and x['hits']&r['FB']) or 'same_as' in x: continue
        G.put(d,x['files']); c,_,_=G.pytest(py,d,tg,env,400); G.put(d,news); bad=[k for k in ok if (c or {}).get(k)!='pass']
        if bad: G.put(d,x['files']); c,_,_=G.pytest(py,d,tg,env,400); G.put(d,news); bad=[k for k in bad if (c or {}).get(k)!='pass']
        Q.append([x['task'],x['seed'],len(bad),bad[:5]])
    R[n]=dict(tests=len(ok),reach=len(ids),edits=Q,note=(o or '')[-200:] if not ok else ''); json.dump(R,open(O,'w'),indent=0); print(n,len(ids),len(ok),Q,R[n]['note'],flush=True)
