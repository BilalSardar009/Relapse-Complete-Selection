"""Fig. 4 (losses in maintenance) and Fig. 5 (weak-version share). All values come from the JSON files of the study."""
import json,sys,os,contextlib,io,statistics as st,matplotlib; matplotlib.use('pdf'); import matplotlib.pyplot as plt
P='/home/claude/p10/'; T=json.load(open(P+'total6.json')); C=json.load(open(P+'cmp6.json')); L=json.load(open(P+'pool6.json')); K=json.load(open(P+'extra7.json'))
plt.rcParams.update({'font.family':'Liberation Sans','font.size':7,'pdf.fonttype':42,'axes.linewidth':.6,'xtick.major.width':.6,'ytick.major.width':.6,'xtick.major.size':2.5,'ytick.major.size':2.5})
RED,GREEN,BLUE,INK,MUT='#b3372b','#1a7f5a','#4a7fc1','#1f2328','#5b6470'
def bare(a,left=True):
    for s in ('top','right')+(() if left else ('left',)): a.spines[s].set_visible(False)
def title(a,t,x=0): a.text(x,1.06,t,transform=a.transAxes,fontsize=7.6,fontweight='bold',color=INK,va='bottom')
fig=plt.figure(figsize=(7.16,2.3)); a=fig.add_axes([.083,.165,.168,.70]); b=fig.add_axes([.312,.165,.158,.70]); c=fig.add_axes([.742,.165,.135,.70])
# (a) tasks
N=[('Simplify','simplify'),('Accelerate','speed'),('Rewrite','rewrite'),('Modernise','modernise')]
for i,(t,k) in enumerate(N):
    l,v,_=K['task'][k]; r=100*l/v; lo,hi=K['task_ci'][k]; y=3-i
    a.barh(y,r,height=.52,color=RED if i<2 else '#d9a39d',lw=0); a.plot([lo,hi],[y,y],color=INK,lw=.8); a.text(max(hi,r)+.12,y,f'{l} of {v:,}',va='center',color=INK,fontsize=6.6)
a.set_yticks([3,2,1,0]); a.set_yticklabels([t for t,_ in N]); a.tick_params(axis='y',length=0); a.set_xlim(0,6.6); a.set_ylim(-.55,3.55); a.set_xticks([0,2,4]); a.set_xlabel('Edits that lose protection (%)',x=.36); bare(a); title(a,'(a) Task of the single edit',-.44)
# (b) rounds
X=[2,4,6]; A=[T['all '+r] for r in('r2','r4','r6')]; b.fill_between(X,[d['ci'][0] for d in A],[d['ci'][1] for d in A],color='#f0d9d6',lw=0,zorder=1)
for t,k,dy in(('Qwen3.8 30','qwen38-27b-chain',.22),('gpt-oss 28','gptoss-120b-chain',-.12),('GLM 22','glm53-flash-chain',.32),('DeepSeek 6','dsv4-flash-chain',0)):
    y=[100*T[k][r]['read']/339 for r in('r2','r4','r6')]; b.plot(X,y,color='#9aa3ad',lw=1,marker='o',ms=2.6,zorder=2); b.text(6.18,y[-1]+dy,t,color=MUT,va='center',fontsize=6.6)
y=[100*d['read']/1356 for d in A]; b.plot(X,y,color=RED,lw=1.8,marker='o',ms=4,mec='white',mew=.5,zorder=3); b.text(6.18,y[-1]-.38,'All 86',color=RED,va='center',fontweight='bold',fontsize=6.6)
b.set_xlim(1.7,6.1); b.set_ylim(0,9.4); b.set_xticks(X); b.set_yticks([0,2,4,6,8]); b.set_xlabel('Rounds of maintenance'); b.set_ylabel('Chains without protection (%)',labelpad=2); b.grid(axis='y',color='#eceef1',lw=.6); b.set_axisbelow(True); bare(b); title(b,'(b) Repeated maintenance',-.22)
# (c) differences
S=[('Main run, three models',L['main3 nodev']),('Three new models',C['A without development fixes']),('Six rounds',C['B without development fixes']),('Together, 83 pairs',None)]
G=[('RCS-W against simple methods','rcsw-comb','pooled rcsw-comb',GREEN),('RCS-W against standard mutation','rcsw-mut','pooled rcsw-mut',BLUE),('With learned versions against simple methods','learn-comb_l','pooled learn-comb_l',GREEN)]
y=0
for h,k,q,col in G:
    c.text(-1.15,y,h,color=col,fontweight='bold',fontsize=6.8,va='center',transform=c.get_yaxis_transform(),bbox=dict(fc='white',ec='none',pad=.8),zorder=5); y-=1
    for t,d in S:
        m,(lo,hi)=(L[q][0],L[q][1]) if d is None else d[k][:2]; z=d is None
        c.plot([lo,hi],[y,y],color=col,lw=1.5 if z else 1,solid_capstyle='butt'); c.plot([m],[y],marker='D' if z else 'o',ms=4.6 if z else 3.6,color=col,mec='white',mew=.4); c.text(-1.1,y,t,fontsize=6.6,va='center',transform=c.get_yaxis_transform(),color=INK); c.text(1.04,y,f'+{m:.2f} [{lo:.2f}, {hi:.2f}]'.replace('-','\u2212'),fontsize=6.2,va='center',transform=c.get_yaxis_transform(),color=INK); y-=1
    y-=.35
c.axvline(0,color=INK,lw=.7); c.set_ylim(y+.8,.6); c.set_yticks([]); c.set_xlim(-.03,.62); c.set_xticks([0,.2,.4,.6]); c.set_xlabel('Difference of the shares'); c.grid(axis='x',color='#eceef1',lw=.6); c.set_axisbelow(True); bare(c,False); title(c,'(c) Gain in noticed losses with the same number of tests',-1.15)
fig.savefig('tex/figures/maintenance.pdf'); fig.savefig('/tmp/pg/maint.png',dpi=220)
# Fig. 5
fig,(a,b)=plt.subplots(1,2,figsize=(3.45,1.62),sharey=True)
for q,i,t,r in((a,1,'Weak-version share','weak'),(b,3,'REC$_1$','rec1')):
    for o in K['points']: q.scatter([o[i]],[o[2]],s=15,color=GREEN if i==1 else '#8b939d',edgecolors='white',linewidths=.4,alpha=.9,zorder=3)
    v,(lo,hi)=C['corr nodev A and B'][r]; q.set_title(f'rank correlation {v:.2f} [{lo:.2f}, {hi:.2f}]',fontsize=6.6,color=INK,pad=4); q.set_xlabel(t+' of one test'); q.set_xlim(-.03,1.04); q.set_ylim(-.04,1.06); q.set_xticks([0,.5,1]); q.set_yticks([0,.5,1]); q.grid(color='#eceef1',lw=.6); q.set_axisbelow(True); bare(q)
a.set_ylabel('Share of losses noticed'); fig.tight_layout(pad=.3,w_pad=.9); fig.savefig('tex/figures/weakshare.pdf'); fig.savefig('/tmp/pg/ws.png',dpi=250)
