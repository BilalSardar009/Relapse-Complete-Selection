"""result figures 3 to 6. All values come from the JSON files of the study (figdata.py, cmp6.py, pool6.py, extra7.py)."""
import json,statistics as st,collections,random,matplotlib; matplotlib.use('pdf'); import matplotlib.pyplot as plt, numpy as np
from matplotlib.colors import LinearSegmentedColormap as LS
P='/home/claude/p10/'; D=json.load(open(P+'figdata.json')); T=json.load(open(P+'total6.json')); C=json.load(open(P+'cmp6.json')); L=json.load(open(P+'pool6.json')); K=json.load(open(P+'extra7.json')); Q=json.load(open(P+'cmp6_pairs.json'))
plt.rcParams.update({'font.family':'Liberation Sans','font.size':7,'pdf.fonttype':42,'axes.linewidth':.6,'xtick.major.width':.6,'ytick.major.width':.6,'xtick.major.size':2.5,'ytick.major.size':2.5})
RED,GREEN,BLUE,INK,MUT,LINE='#a8322a','#14795a','#3b6fb0','#1f2328','#5b6470','#e6e9ec'
REDS=LS.from_list('r',['#f6ddd8','#dd8a7d','#a8322a','#5e1512']); MISS=LS.from_list('m',['#a8322a','#e3a59c','#f3e6e2','#dfeae5'])
DEV={'authlib_867e3f87b0','restrictedpython_3b47440070','pyjwt_801cd12852','pyjwt_e6f4840100'}
def bare(a,left=True):
    for s in ('top','right')+(() if left else ('left',)): a.spines[s].set_visible(False)
def save(f,n): f.savefig(f'tex/figures/{n}.pdf'); f.savefig(f'/tmp/pg/{n}.png',dpi=230); plt.close(f)
# ---- Fig. 3: every single test
F=sorted(D['tests'],key=lambda t:(st.mean(t['tests']),max(t['tests']))); f,a=plt.subplots(figsize=(3.48,1.9))
for i,t in enumerate(F,1):
    c=collections.Counter(round(v,3) for v in t['tests']); n=len(t['tests']); lo,hi=min(t['tests']),max(t['tests'])
    a.plot([i,i],[hi,t['rcs']],color=GREEN,lw=1,alpha=.35,zorder=1); a.plot([i,i],[lo,hi],color='#d9b6b1',lw=.8,zorder=1)
    a.scatter([i]*len(c),list(c),s=[3+26*(m/n) for m in c.values()],color=RED,alpha=.62,lw=0,zorder=3)
a.scatter(range(1,43),[t['rcs'] for t in F],s=21,marker='D',color=GREEN,ec='white',lw=.5,zorder=4)
a.set_xlim(0,43); a.set_ylim(-.03,1.07); a.set_xticks([1,10,20,30,42]); a.set_yticks([0,.25,.5,.75,1]); a.set_xlabel('42 fixes with several ways back, sorted by the mean test'); a.set_ylabel('REC$_1$'); a.grid(axis='y',color=LINE,lw=.6); a.set_axisbelow(True); bare(a)
a.scatter([27.2],[.235],s=21,marker='D',color=GREEN,ec='white',lw=.5); a.text(28.4,.235,'tests selected by RCS',va='center',color=INK,fontsize=6.8)
for x,s,q in((25.4,3+26*.05,''),(26.2,3+26*.3,''),(27.2,3+26*.8,'')): a.scatter([x],[.135],s=s,color=RED,alpha=.62,lw=0)
a.text(28.4,.135,'single tests (3,616), size:',va='center',color=INK,fontsize=6.8); a.text(28.4,.055,'share of the pool',va='center',color=INK,fontsize=6.8)
f.tight_layout(pad=.3); save(f,'single_tests')
# ---- Fig. 4: fingerprint and rounds
M=[('gpt-oss','gptoss-120b-v2'),('Qwen3.8-27B','qwen38-27b-v2'),('DeepSeek','dsv4-flash-v2'),('GLM','glm53-flash-v2'),('Qwen-Flash','qwen38-flash-next'),('Nemotron','nemotron35-30b'),('Granite','granite33-8b'),('gpt-oss','gptoss-120b-chain'),('Qwen3.8-27B','qwen38-27b-chain'),('DeepSeek','dsv4-flash-chain'),('GLM','glm53-flash-chain')]
G=D['finger']; fx=[n for n in G['gptoss-120b-v2'] if any(G[k][n][0] for _,k in M)]; hit=lambda n:sum(G[k][n][0]>0 for _,k in M); tot=lambda n:sum(G[k][n][0]/max(1,G[k][n][1]) for _,k in M)
fx.sort(key=lambda n:(-hit(n),[-(G[k][n][0]>0) for _,k in M],-tot(n)))
f=plt.figure(figsize=(7.16,2.35)); a=f.add_axes([.112,.115,.60,.63]); b=f.add_axes([.112,.765,.60,.125],sharex=a); r=f.add_axes([.716,.115,.045,.63]); c=f.add_axes([.835,.115,.115,.63])
y=lambda j:j+(.45 if j>=4 else 0)+(.45 if j>=7 else 0)
for j,(t,k) in enumerate(M):
    for i,n in enumerate(fx):
        l,v=G[k][n]; a.add_patch(plt.Rectangle((i+.06,y(j)+.06),.88,.88,color=REDS(float(l/v)) if l else '#f3f4f6',lw=0))
    a.text(-.5,y(j)+.5,t,ha='right',va='center',fontsize=6.6,color=INK); w=sum(G[k][n][0]>0 for n in fx); r.barh(y(j)+.5,w,height=.78,color='#c3c9d0'); r.text(w+1.2,y(j)+.5,str(w),va='center',fontsize=6.4,color=INK)
for s,(u,v) in(('main run',(0,4)),('new',(4,7)),('six rounds',(7,11))): a.text(-9.9,(y(u)+y(v-1)+1)/2,s,rotation=90,ha='center',va='center',fontsize=6.8,color=MUT); a.plot([-9.2,-9.2],[y(u)+.1,y(v-1)+.9],color='#b9c0c7',lw=.8,clip_on=False)
a.set_xlim(0,len(fx)); a.set_ylim(y(10)+1,0); a.axis('off'); r.set_ylim(a.get_ylim()); r.set_xlim(0,34); r.axis('off')
b.bar([i+.5 for i in range(len(fx))],[hit(n) for n in fx],width=.8,color=[RED if hit(n)>=4 else '#dba79f' for n in fx]); b.set_ylim(0,11.5); b.axis('off')
for i in(0,): b.text(1.25,9.6,'PyJWT, CVE-2026-102273, is lost in all 11 settings',fontsize=6.6,va='center',color=INK)
b.text(31.4,3.4,'26 fixes are lost in one setting only',fontsize=6.6,color=INK,va='bottom')
f.text(.008,.945,'(a) Which fixes are lost, by model and setting',fontsize=7.8,fontweight='bold',color=INK); f.text(.716,.77,'fixes hit',fontsize=6.4,color=MUT)
f.text(.412,.045,'57 of 113 fixes, one column each',ha='center',fontsize=7,color=INK)
# colour key
for i in range(30): f.patches.append(plt.Rectangle((.565+i*.0022,.950),.0023,.022,transform=f.transFigure,color=REDS(i/29),lw=0))
f.text(.560,.951,'few',ha='right',fontsize=6.4,color=MUT); f.text(.635,.951,'all attempts lose it',fontsize=6.4,color=MUT)
H=sorted(D['hole'],key=lambda p:([v==0 for v in p[3]],-max(p[3]))); H.sort(key=lambda p:(p[3][0]==0,p[3][1]==0 and p[3][0]==0,-(p[3][0] or p[3][1] or p[3][2])))
for j,p in enumerate(H):
    for i,v in enumerate(p[3]): c.add_patch(plt.Rectangle((i+.03,j),.94,1.02,color=REDS(float(v)) if v else '#eef0f2',lw=0))
c.set_xlim(0,3); c.set_ylim(len(H),0); c.axis('off')
for i,t in enumerate((2,4,6)): c.text(i+.5,-1.6,str(t),ha='center',va='bottom',fontsize=6.8,color=INK)
n1,n2=sum(p[3][0]>0 for p in H),sum(p[3][0]==0 and p[3][1]>0 for p in H); q=0
for n,t in((n1,'lost by\nround 2'),(n2,'by\nround 4'),(len(H)-n1-n2,'by\nround 6')): c.text(3.12,q+n/2,f'{n}\n{t}',va='center',fontsize=6.3,color=MUT,linespacing=1.05); q+=n
f.text(.782,.945,'(b) Losses stay',fontsize=7.8,fontweight='bold',color=INK); f.text(.8925,.835,'after round',ha='center',fontsize=6.6,color=MUT); f.text(.8925,.045,f'{len(H)} chains, one row each',ha='center',fontsize=7,color=INK)
save(f,'fingerprint'); print('hole rows',n1,n2,len(H)-n1-n2)
# ---- Fig. 5: detection map and differences
Q=[q for q in Q if q['fix'] not in DEV]; R=[('One fail-to-pass test','one'),('Line coverage','coverage'),('One-part removal','one_part'),('Combination','comb'),('Standard mutation','mut'),('RCS-W','rcsw'),('RCS-W, learned versions','learn')]
Q.sort(key=lambda q:(-sum(q[k]>=.5 for _,k in R),-sum(q[k] for _,k in R))); f=plt.figure(figsize=(7.16,2.12)); a=f.add_axes([.168,.12,.345,.72]); c=f.add_axes([.785,.145,.095,.735])
for j,(t,k) in enumerate(R):
    y0=j+(.35 if j>=5 else 0)
    for i,q in enumerate(Q): a.add_patch(plt.Rectangle((i,y0+.07),1.02,.86,color=MISS(float(q[k])),lw=0))
    a.text(-1,y0+.5,t,ha='right',va='center',fontsize=6.8,color=GREEN if j>=5 else INK,fontweight='bold' if j>=5 else 'normal'); a.text(len(Q)+1,y0+.5,str(sum(q[k]<.5 for q in Q)),va='center',fontsize=7,color=RED,fontweight='bold')
a.set_xlim(0,len(Q)); a.set_ylim(7.35,0); a.axis('off'); a.text(len(Q)+1,-.25,'mostly\nmissed',fontsize=6.3,color=RED,va='bottom',linespacing=1)
f.text(.34,.035,f'{len(Q)} pairs of model and fix in the confirmation run, one column each',ha='center',fontsize=7,color=INK); f.text(.008,.93,'(a) Losses that the selected tests miss',fontsize=7.8,fontweight='bold',color=INK)
for i in range(30): f.patches.append(plt.Rectangle((.405+i*.0022,.932),.0023,.026,transform=f.transFigure,color=MISS(i/29),lw=0))
f.text(.400,.933,'missed',ha='right',fontsize=6.4,color=MUT); f.text(.475,.933,'noticed',fontsize=6.4,color=MUT)
S=[('Main run, three models',L['main3 nodev']),('Three new models',C['A without development fixes']),('Six rounds',C['B without development fixes']),('83 pairs, afterwards',None)]
y=0
for h,k,q,col in(('RCS-W against the combination','rcsw-comb','pooled rcsw-comb',GREEN),('RCS-W against standard mutation','rcsw-mut','pooled rcsw-mut',BLUE),('Learned versions against the combination','learn-comb_l','pooled learn-comb_l',GREEN)):
    tr=c.get_yaxis_transform(); c.text(-1.62,y,h,color=col,fontweight='bold',fontsize=6.6,va='center',transform=tr,bbox=dict(fc='white',ec='none',pad=.4),zorder=5); y-=1.12
    for t,d in S:
        m,(lo,hi)=(L[q][0],L[q][1]) if d is None else d[k][:2]; z=d is None
        c.plot([lo,hi],[y,y],color=col,lw=1.6 if z else 1,solid_capstyle='butt'); c.plot([m],[y],marker='D' if z else 'o',ms=4.4 if z else 3.3,color=col,mec='white',mew=.4); c.text(-1.55,y,t,fontsize=6.3,va='center',transform=tr,color=INK); c.text(1.08,y,(f'+{m:.2f} [{lo:.3f}, {hi:.2f}]' if abs(lo)<.005 else f'+{m:.2f} [{lo:.2f}, {hi:.2f}]').replace('-','\u2212'),fontsize=6,va='center',transform=tr,color=INK); y-=1
    y-=.55
c.axvline(0,color=INK,lw=.7); c.set_ylim(y+.9,.7); c.set_yticks([]); c.set_xlim(-.03,.6); c.set_xticks([0,.25,.5]); c.set_xticklabels(['0','0.25','0.5']); c.grid(axis='x',color=LINE,lw=.6); c.set_axisbelow(True); bare(c,False); f.text(.612,.93,'(b) Gain with the same number of tests',fontsize=7.8,fontweight='bold',color=INK)
save(f,'detection'); print('pairs',len(Q),{k:sum(q[k]<.5 for q in Q) for _,k in R})
# ---- Fig. 6: the two measures
f,(a,b)=plt.subplots(1,2,figsize=(3.48,1.72),sharey=True)
for q,i,t,r,col in((a,1,'Weak-version share of one test','weak',GREEN),(b,3,'REC$_1$ of one test','rec1',MUT)):
    X=[o[i] for o in K['points']]; Y=[o[2] for o in K['points']]
    q.axhspan(-.04,.5,xmin=.72,color='#f7e3df',lw=0,zorder=0); q.scatter(X,Y,s=17,color=col,edgecolors='white',linewidths=.4,alpha=.85,zorder=3); n=sum(x>=.75 and y<.5 for x,y in zip(X,Y)); q.text(.985,.44,f'{n} fixes',ha='right',va='top',fontsize=6.6,color=RED,fontweight='bold') if 0 else None
    v,(lo,hi)=C['corr nodev A and B'][r]; q.set_title(f'rank correlation {v:.2f} [{lo:.2f}, {hi:.2f}]',fontsize=6.5,color=INK,pad=4); q.set_xlabel(t); q.set_xlim(-.03,1.04); q.set_ylim(-.04,1.06); q.set_xticks([0,.5,1]); q.set_yticks([0,.5,1]); q.grid(color=LINE,lw=.6); q.set_axisbelow(True); bare(q); print(r,'high value but fewer than half of the losses noticed',n,'of',sum(x>=.75 for x in X))
[q.text(.945,.29,t,ha='right',va='top',fontsize=6.4,color=RED,fontweight='bold') for q,t in((a,'3 of 17'),(b,'11 of 29'))]; a.set_ylabel('Share of losses noticed'); f.tight_layout(pad=.3,w_pad=.8); save(f,'weakshare')
