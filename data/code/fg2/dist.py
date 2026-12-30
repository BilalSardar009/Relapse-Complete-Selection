import fixguard as G, atoms as T, os, glob, collections, json
G.C.update(WORK='/home/claude/p2/work'); P=sorted(os.path.basename(d) for d in glob.glob('/home/claude/p2/work/repos/*')); P=[p for p in P if os.path.isdir(f'/home/claude/p2/work/repos/{p}/.git')]
A=G.advisories('/home/claude/pilot/advdb',P); H=collections.Counter(); n=0; rows=[]
for p in P:
    if p not in A: continue
    try: recs,_,_=G.pick(p,A[p])
    except Exception as e: print(p,e); continue
    d=f'/home/claude/p2/work/repos/{p}'
    for r in recs:
        try:
            news={f:G.gshow(d,r['fix'],f) for f in r['src']}; olds={f:G.gshow(d,r['parent'],f) for f in r['src']}
            news={f:s for f,s in news.items() if s and olds[f] and G.dump(s)!=G.dump(olds[f])}; a=T.atoms({f:olds[f] for f in news},news)
        except Exception as e: H['err']+=1; continue
        H[min(len(a),12)]+=1; rows.append((p,r['cve'],r['fix'][:10],len(a),r['date']))
json.dump(rows,open('/home/claude/p4/dist.json','w')); print(len(rows),'fixes',len({r[0] for r in rows}),'projects'); print(sorted(H.items(),key=str))
