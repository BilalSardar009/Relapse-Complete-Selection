import fixguard as G, pickle, collections, sys, json
G.C.update(WORK='/home/claude/p3/work1'); p='pymdown-extensions'
st=pickle.load(open('/home/claude/p3/work1/rec/pymdown-extensions_b7bb4878d6/state.pkl','rb')); keep=st['keep']
d='/home/claude/p3/work1/repos/'+__import__('os').listdir('/home/claude/p3/work1/repos')[0]; print(d, len(keep))
import re,inspect; src=open('fixguard.py').read(); print(re.findall(r'py=.*venv.*',src)[:3])
ks=[k[0] for k in keep]; res=json.load(open('/home/claude/p3/real_pymdown-extensions.json'))
import glob; py=glob.glob('/home/claude/p3/work1/env/*/bin/python')[0]
G.git(d,'checkout','-qf',st['rec']['fix']); G.put(d,st['news'])
w=G.git(d,'show','7c13bda5:pymdownx/snippets.py')[1]
con=res['contract']
for name,files in (('fixed (control)',st['news']),('REAL weakened commit 7c13bda5',{**st['news'],'pymdownx/snippets.py':w})):
    G.put(d,files); o=G.replay(py,d,ks,G.penv(d),90)
    hit=[j for j in range(len(ks)) if G.relapse(o[j],keep[j][2],keep[j][3])]
    print('==',name,'relapse inputs',len(hit),'of',len(ks),'by class',collections.Counter(keep[j][4] for j in hit),'of',collections.Counter(k[4] for k in keep))
    ex=collections.Counter()
    for j in hit:
        if keep[j][4]=='S': ex[(str(ks[j])[-140:], str(keep[j][1].get('value'))[:50],str(keep[j][2].get('value'))[:70],str(o[j].get('value'))[:70])]+=1
    for e,n in ex.most_common(14): print('  ',n,e)
G.put(d,st['news'])
