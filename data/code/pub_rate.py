import json,csv
R=json.load(open('rate.json')); json.dump(dict(fixes=R['fixes'],items=[{k:i[k] for k in('id','fix','diff')} for i in R['items']]),open('rater/items.json','w'))
w=csv.writer(open('rating_key.csv','w')); w.writerow(['item','project','cve','fix','what the tool found','parts undone']); F={f['id']:f for f in R['fixes']}
for i in R['items']: f=F[i['fix']]; w.writerow([i['id'],f['project'],f['cve'],f['fix'],'way back' if i['kind']=='way' else 'no relapse seen',' '.join(map(str,i['parts']))])
