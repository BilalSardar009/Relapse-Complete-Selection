"""ratings of two people: python3 human.py R1.csv R2.csv ; writes the two files where rejudge2.py reads them (blind_h) and runs it"""
import csv,sys,os,re,subprocess
K=[r['item'] for r in csv.DictReader(open('rating_key.csv'))]; X=[]
for f in sys.argv[1:3]:
    d={r['item'].strip():r for r in csv.DictReader(open(f,encoding='utf-8-sig'))}; X.append(d); print(f,'items',len(d),'rated',sum(bool(r['rating'].strip()) for r in d.values()),'unknown ids',set(d)-set(K))
both=[i for i in K if all(d.get(i,{}).get('rating','').strip() for d in X)]; print('rated by both',len(both))
for d,n in zip(X,'ab'):
    os.makedirs(f'/home/claude/blind_h/{n}',exist_ok=True); fo=open(f'/home/claude/blind_h/{n}/ratings.csv','w'); w=csv.writer(fo); w.writerow(['item','rating','reason'])
    for i in both: w.writerow([i,d[i]['rating'].strip(),d[i].get('reason','')])
    fo.close()
s=open('rejudge2.py').read().replace('/home/claude/blind2/','/home/claude/blind_h/').replace('assert set(A)==set(B)==set(K)','assert set(A)==set(B)<=set(K); K={i:K[i] for i in A}'); fo=open('_h.py','w'); fo.write(s); fo.close(); subprocess.run([sys.executable,'_h.py'])
