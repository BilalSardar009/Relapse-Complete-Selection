import json,pickle,glob,statistics as st
O=[]
for f in glob.glob('/home/claude/p10/ress/spec/*.pkl'):
    x=pickle.load(open(f,'rb'))
    if not x['EB']: continue
    H=x['H']; g=lambda T:st.mean(bool(H[e]&set(T)) for e in x['EB'])
    try: O.append((f.split('/')[-1][:-4],len(x['rcs']['ways']),g(x['rcs']['T']),g(x['rcsw']['T']),len(x['rcs']['T']),len(x['rcsw']['T']),x['rcs']['orders'],x['rcsw']['orders'],x['rcsw']['finished']))
    except KeyError as e: print('no state',f)
m=lambda L,i:st.mean(o[i] for o in L); W=[o for o in O if o[1]>1]
print(len(O),len(W),[o[0] for o in O if not o[8]])
json.dump(dict(n=len(O),m=len(W),rcs=m(O,2),rcsw=m(O,3),rcs_m=m(W,2),rcsw_m=m(W,3),rcs_t=m(W,4),rcsw_t=m(W,5),orders=st.median(o[7] for o in O),maxorders=max(o[7] for o in O)),open('/home/claude/p10/desc_rec.json','w'),indent=1); print(open('/home/claude/p10/desc_rec.json').read())
