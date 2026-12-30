import csv,json,matplotlib; matplotlib.use('pdf'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'Liberation Sans','font.size':7.5,'pdf.fonttype':42,'axes.linewidth':.6})
F=[r for r in csv.DictReader(open('/home/claude/p5/final_per_fix.csv')) if len(json.loads(r['ways_back']))>1]; g=lambda r,k:float(r[k]); F.sort(key=lambda r:(g(r,'one_mean'),g(r,'coverage_mean')))
x=range(1,len(F)+1); fig,a=plt.subplots(figsize=(3.45,2.05))
for i,r in zip(x,F): a.plot([i,i],[g(r,'one_mean'),g(r,'rcs')],color='#d5d9de',lw=1.1,zorder=1)
S=dict(edgecolors='white',linewidths=.4,zorder=3)
a.scatter(x,[g(r,'rcs') for r in F],s=38,color="#1a7f5a",marker='o',label='RCS',**S)
a.scatter(x,[g(r,'coverage_mean') for r in F],s=13,color='#4a7fc1',marker='D',label='Line coverage',**{**S,'zorder':4})
a.scatter(x,[g(r,'one_mean') for r in F],s=20,color='#b3372b',marker='v',label='One fail-to-pass test',**S)
a.set_ylim(0,1.05); a.set_xlim(0,44); a.set_xlabel('43 fixes with several ways back, sorted by the first value'); a.set_ylabel('REC$_1$'); a.set_xticks([1,10,20,30,43]); a.set_yticks([0,.25,.5,.75,1]); a.grid(axis='y',color='#eceef1',lw=.6); a.set_axisbelow(True)
for s in('top','right'): a.spines[s].set_visible(False)
h,l=a.get_legend_handles_labels(); a.legend(h[::-1],l[::-1],frameon=False,loc='lower right',fontsize=7.5,handletextpad=.2,borderaxespad=.1)
fig.tight_layout(pad=.3); fig.savefig('tex/figures/rec_per_fix.pdf'); 
