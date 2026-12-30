import fixguard as G, os, shutil, json, random, collections
G.C['WORK']='/home/claude/p2/work'; p='urllib3'; d=G.C['WORK']+'/repos/'+p
G.git(d,'reset','-q','--hard'); G.git(d,'checkout','-qf','24d7b67ea'); fix=G.git(d,'rev-parse','HEAD')[1].strip(); par=G.git(d,'rev-parse','HEAD^1')[1].strip()
f='src/urllib3/response.py'; new,old=G.gshow(d,fix,f),G.gshow(d,par,f); ops,_=G.blocks(old,new); ln={x for o in ops for x in range(o[3]+1,max(o[4],o[3]+1)+1)}
q,F=G.targets_of(new,old,ln); print(q); s=G.instrument(new,q,F); print([l for l in s.split('\n') if '_fgrec' in l])
rd='/home/claude/p2/work/rec/dbg'; shutil.rmtree(rd,ignore_errors=True); os.makedirs(rd); G.put(d,{f:s}); py=f"{G.C['WORK']}/env/{p}/bin/python"
print(G.sh([py,'-c','import urllib3;print(urllib3.__file__)'],d,30,G.penv(d)))
r,rc,o=G.pytest(py,d,['test/test_response.py'],G.penv(d,FG_REC=rd),200); print(len(r or {}),collections.Counter((r or {}).values()),rc,o[-1200:]); print(os.listdir(rd)); G.put(d,{f:new})
r,rc,o=G.pytest(py,d,['test'],G.penv(d),240); print('whole',len(r or {}),collections.Counter((r or {}).values()),rc,o[-900:]); print(collections.Counter(k.split('::')[0] for k in (r or {})).most_common(30))
