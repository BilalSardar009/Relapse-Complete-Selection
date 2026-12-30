"""RCS with weaker forms: the ways back found by RCS plus the weakened versions made by the operators W and R of p7/ops.py (frozen on 25 December).
Only the first pool is used; no edit of a model is read here. usage: rcsw.py OUT PKLDIR names"""
import sys,os,json,pickle,random,time,collections,traceback; sys.path[:0]=['/home/claude/p10']
import judge as J, fixguard as G, edits as E; sys.path.append('/home/claude/p7'); import ops
CAPW,CAPR=200,60
def minimal(F): F=set(F); return [a for a in F if not any(b<a for b in F)]
def family(nm,info):
    z=J.pools(info); z['env']['PYTHONPATH']='/home/claude/p10/rtw:'+z['env']['PYTHONPATH']; a=z['a']; z['P']=z['P'][:a]; base=J.ran(z,z['news'])[0]; old=J.ran(z,z['olds'])[0]; RA=frozenset(old-base); V=[]; rng=random.Random(nm)
    for f in z['news']:
        q=[u['name'] for u in info['units'] if u['file']==f]; ch={x for n in (ops.consts(E.ast.parse(z['news'][f])).items()) for x in [n[0]] if E.ast.dump(n[1])!=(lambda o:E.ast.dump(o) if o is not None else '')(ops.consts(E.ast.parse(z['olds'][f])).get(n[0]))}
        V+=[(k,o,w,f,s) for k,o,w,s in ops.generate(z['news'][f],q,sorted(ch)) if k in 'CR']
    made=collections.Counter(v[0] for v in V); Z=[]
    for k,c in(('C',CAPW),('R',CAPR)): q=[v for v in V if v[0]==k]; rng.shuffle(q); Z+=q[:c]
    F=[]; t0=time.time(); n=0
    for k,o,w,f,s in Z:
        if time.time()-t0>900: break
        n+=1; h,_,_=J.ran(z,{**z['news'],f:s}); F.append((k,o,w,None if h is None else frozenset(h&RA)))
    return dict(RA=RA,F=F,made=dict(made),run=n,secs=round(time.time()-t0))
if __name__=='__main__':
    O=sys.argv[1]; os.makedirs(O,exist_ok=True); U=json.load(open('/home/claude/p10/units.json')); [U[q].update(state=v) for q,v in json.load(open('/home/claude/p10/state2.json')).items()]
    for n in sys.argv[2].split(','):
        if os.path.exists(f'{O}/{n}.pkl'): continue
        try: r=family(n,U[n]); pickle.dump(r,open(f'{O}/{n}.pkl','wb')); h=[x[3] for x in r['F'] if x[3]]; print(n,'RA',len(r['RA']),'made',r['made'],'run',r['run'],'weaker',len(h),'minimal',len(minimal(h)),r['secs'],'s',flush=True)
        except Exception: print('ERROR',n,traceback.format_exc()[-500:],flush=True)
