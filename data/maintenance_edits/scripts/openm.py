import json,glob,sys,statistics as st
sys.path.insert(0,'/home/claude/p5'); from comb import one as ONE
N=['closed','gptoss-120b','qwen38-27b','dsv4-flash','glm53-flash']; R={m:[] for m in N}; S={m:[0,0,0,0] for m in N}; done=0
for f in sorted(glob.glob('tst5/*.json')):
    d=json.load(open(f)); n=f[5:-5]
    if not d.get('models'): print('no judge',n,d['status']); continue
    done+=1
    for m,v in d['models'].items():
        S[m][0]+=v.get('new_tests') or 0; S[m][1]+=v.get('new_pass_fixed') or 0; S[m][2]+=v.get('new_f2p') or 0; S[m][3]+=v.get('status')=='answer_is_not_python'
        if v.get('status')=='ok': c=ONE(f'tst5/{n}.{m}.pkl'); R[m].append((n,v['one_mean'],c['cov'],v['rcs'],v['pool'],v['rcs_size'],v['new_f2p']))
if __name__=='__main__':
    print('judged',done)
    for m in N: r=R[m]; print(m,'usable fixes',len(r),'written/pass/f2p/not python',S[m],{k:round(st.mean(x[i] for x in r),3) for i,k in((1,'one'),(2,'cov'),(3,'rcs'),(4,'pool'),(5,'n'),(6,'f2p'))} if r else '')
    o=[x for m in N[1:] for x in R[m]]; print('open pairs',len(o),'fixes',len({x[0] for x in o}),{k:round(st.mean(x[i] for x in o),3) for i,k in((1,'one'),(2,'cov'),(3,'rcs'),(4,'pool'),(5,'n'),(6,'f2p'))},'rcs vs cov',sum(x[3]>x[2]+.0005 for x in o),sum(x[3]<x[2]-.0005 for x in o))
