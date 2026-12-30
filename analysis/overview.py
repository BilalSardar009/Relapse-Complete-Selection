from xml.sax.saxutils import escape as X, quoteattr as Q
import subprocess,itertools
W,H=1032,372; S=[];C=[];ids=itertools.count(2)
INK,MUT,LINE,RED,GRN,LR,LG,LGY='#1b1f24','#5a626c','#b9bfc7','#b3372b','#1a7f5a','#fbeceA','#e8f4ee','#f4f5f7'
def cell(style,x,y,w,h,val='',edge=None):
    i=next(ids)
    if edge:
        x1,y1,x2,y2=edge; C.append(f'<mxCell id="{i}" value="" style="{style}" edge="1" parent="1"><mxGeometry relative="1" as="geometry"><mxPoint x="{x1}" y="{y1}" as="sourcePoint"/><mxPoint x="{x2}" y="{y2}" as="targetPoint"/></mxGeometry></mxCell>')
    else: C.append(f'<mxCell id="{i}" value={Q(val)} style="{style}" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
def rect(x,y,w,h,fill='#ffffff',stroke=LINE,r=4,sw=1):
    S.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'); cell(f'rounded=1;arcSize={int(100*r/max(1,min(w,h)))};whiteSpace=wrap;html=0;fillColor={fill};strokeColor={stroke};strokeWidth={sw};',x,y,w,h)
def text(x,y,s,size=14,color=INK,weight='normal',anchor='start',mono=False,italic=False,w=None):
    f="DejaVu Sans Mono" if mono else "Liberation Sans"
    S.append(f'<text x="{x}" y="{y}" font-family="{f}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}"{" font-style=%s"%Q("italic") if italic else ""} xml:space="preserve">{X(s)}</text>')
    ww=w or max(20,int(len(s)*size*(.61 if mono else .55))+8); xx={'start':x,'middle':x-ww/2,'end':x-ww}[anchor]; al={'start':'left','middle':'center','end':'right'}[anchor]
    cell(f'text;html=0;align={al};verticalAlign=middle;spacing=0;fontFamily={"Courier New" if mono else "Helvetica"};fontSize={size};fontColor={color};fontStyle={(1 if weight=="bold" else 0)+(2 if italic else 0)};strokeColor=none;fillColor=none;',xx,y-size,ww,size+4,s)
def line(x1,y1,x2,y2,color=MUT,arrow=False,dash=False,sw=1.3):
    S.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{sw}"{" stroke-dasharray=%s"%Q("4 3") if dash else ""}{" marker-end=%s"%Q("url(#a)") if arrow else ""}/>'); cell(f'endArrow={"blockThin" if arrow else "none"};endFill=1;endSize=5;html=0;strokeColor={color};strokeWidth={sw};dashed={int(dash)};',0,0,0,0,edge=(x1,y1,x2,y2))
def tag(x,y,s):
    rect(x,y,34,17,'#ffffff',INK,3); text(x+17,y+13,s,12,INK,'bold','middle')
def panel(x,w,t,rq):
    rect(x,2,w,H-4,'#ffffff',LINE,5); text(x+10,22,t,14.5,INK,'bold')
    for i,r in enumerate(rq): tag(x+w-42-38*i,8,r)
# (a)
panel(2,232,'(a) Fix split into parts',[]); 
text(12,46,'A merged fix with three parts',14,MUT)
rect(12,54,212,104,LGY,'#e3e6ea',3); y=71
for n,s in ((0,'def page(p):'),(1,'if ".." in p: refuse()'),(2,'if p[0]=="/": refuse()'),(3,'if p[0]=="~": refuse()'),(0,'return read(p)')):
    if n: rect(16,y-13,204,17,LG,LG,2); text(20,y,str(n),13,GRN,'bold')
    text(33 if y>71 else 20,y,s,12.6,INK,mono=True); y+=20
text(12,180,'Smallest ways back',14,INK,'bold'); text(12,197,'what gets in when a part is lost',14,MUT)
for i,(n,s) in enumerate((('1','../key'),('2','/etc/key'),('3','~root/key'))):
    yy=207+i*27; rect(12,yy,66,21,LR,RED,3); text(45,yy+15,'lose '+n,13.5,RED,'normal','middle'); line(80,yy+10.5,102,yy+10.5,MUT,True); text(108,yy+15,s,13,INK,mono=True)
text(12,310,'A check can also be weakened:',14,INK); text(12,329,'".." in p',12.6,INK,mono=True); line(86,324.5,103,324.5,MUT,True); text(109,329,'p[:2]==".."',12.6,RED,mono=True)
text(12,352,'then',14,MUT); text(46,352,'a/../../key',12.6,INK,mono=True); text(136,352,'gets in',14,MUT)
# (b)
b=240; panel(b,244,'(b) Entry and REC',['RQ2','RQ1']); 
text(b+10,46,'Later commits lose the parts one by',14,MUT); text(b+10,63,'one. The entry is the first state in',14,MUT); text(b+10,80,'which the vulnerability is back.',14,MUT)
text(b+10,106,'Fail-to-pass test with ',14,INK); text(b+148,106,'../key',12.6,INK,mono=True)
for i,(o,ok) in enumerate((('1',1),('2',0),('3',0))):
    yy=118+i*50; rect(b+10,yy+4,44,26,LG,GRN,3); text(b+32,yy+22,'fixed',13.5,GRN,'normal','middle'); line(b+56,yy+17,b+92,yy+17,MUT,True); text(b+73,yy+11,'−'+o,13,MUT,'normal','middle')
    rect(b+95,yy+4,56,26,LR,RED,3,1.8); text(b+123,yy+22,'entry',13.5,RED,'bold','middle')
    text(b+160,yy+15,'test fails' if ok else 'test passes',13.5,GRN if ok else RED); text(b+160,yy+31,'noticed' if ok else 'silent',13.5,GRN if ok else RED,'bold')
rect(b+10,276,224,84,LGY,'#e3e6ea',3); text(b+18,294,'Relapse Entry Coverage (REC)',14,INK,'bold'); text(b+18,312,'share of loss orders in which the',14); text(b+18,329,'tests fail at the entry',14); text(b+18,350,'here 1 of 3',14,RED,'bold')
# (c)
c=490; panel(c,290,'(c) Relapse-Complete Selection',['RQ3']) 
bx=c+30; bw=216
def step(y,h,ls,fill='#ffffff',st=INK):
    rect(bx,y,bw,h,fill,st,4)
    for j,l in enumerate(ls): text(bx+bw/2,y+17+j*16.5,l,14,INK,'normal','middle')
step(36,26,['Pool of fail-to-pass tests'],LGY,LINE); line(bx+bw/2,62,bx+bw/2,77,MUT,True)
step(79,26,['1  Draw a random loss order']); line(bx+bw/2,105,bx+bw/2,120,MUT,True)
step(122,26,['2  Find the entry by halving']); line(bx+bw/2,148,bx+bw/2,163,MUT,True)
step(165,26,['3  Do selected tests fail there?']); line(bx+bw/2,191,bx+bw/2,216,MUT,True); text(bx+bw/2+7,208,'no: silent entry',13.5,RED)
step(218,42,['4  Shrink the entry to a new','smallest way back'],LR,RED); line(bx+bw/2,260,bx+bw/2,273,MUT,True)
step(275,42,['5  Select few tests that catch','ways back and weaker checks'],LG,GRN)
xl=c+13; line(bx,298,xl,298,MUT); line(bx,345,xl,345,MUT); line(xl,345,xl,92,MUT); line(xl,92,bx-2,92,MUT,True)
xr=c+276; line(bx+bw,178,xr,178,MUT); line(xr,178,xr,345,MUT); line(xr,345,bx+bw+2,345,MUT,True); text(bx+bw+4,172,'yes',13.5,GRN)
step(326,38,['Clean order: stop after enough','in a row, else back to 1'],LGY,LINE)
# (d)
d=786; panel(d,244,'(d) Tests against all losses',['RQ4']); 
text(d+10,46,'Does a test fail when this part is',14,MUT); text(d+10,63,'lost or weakened?',14,MUT)
cx=[d+112,d+144,d+176,d+216]; 
for x,s in zip(cx[:3],'123'): text(x,92,'−'+s,13.5,INK,'normal','middle')
text(cx[3],84,'1',13.5,INK,'normal','middle'); text(cx[3],98,'weaker',13,INK,'normal','middle')
for i,(l1,l2,v,r) in enumerate((('One test','../key',(1,0,0,0),'1/3'),('Covers all','lines',(0,0,1,0),'1/3'),('Selected','by RCS-W',(1,1,1,1),'1'))):
    yy=108+i*50; text(d+10,yy+13,l1,13.5,INK,'bold' if i==2 else 'normal'); text(d+10,yy+29,l2,12.6 if i==0 else 13.5,INK,'bold' if i==2 else 'normal',mono=i==0)
    for x,k in zip(cx,v):
        rect(x-12,yy+4,24,24,GRN if k else '#ffffff',GRN if k else RED,3,1.5)
        if not k: line(x-6,yy+16,x+6,yy+16,RED,sw=1.8)
rect(d+10,264,13,13,GRN,GRN,2); text(d+28,275,'fails, noticed',13.5); rect(d+128,264,13,13,'#ffffff',RED,2,1.5); line(d+131,270.5,d+138,270.5,RED,sw=1.8); text(d+146,275,'passes, silent',13.5)
rect(d+10,288,224,72,LGY,'#e3e6ea',3); text(d+18,306,'Check on later changes',14,INK,'bold'); text(d+18,324,'later versions, edits by models,',14); text(d+18,341,'and fixes that were later bypassed',14)
svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><defs><marker id="a" markerWidth="7" markerHeight="7" refX="5.5" refY="3" orient="auto"><path d="M0,0 L6,3 L0,6 z" fill="{MUT}"/></marker></defs><rect width="{W}" height="{H}" fill="#fff"/>'+''.join(S)+'</svg>'
open('tex/figures/overview.svg','w').write(svg)
open('tex/figures/overview.drawio','w').write(f'<mxfile host="app.diagrams.net"><diagram name="overview"><mxGraphModel dx="1100" dy="500" grid="0" page="1" pageWidth="{W}" pageHeight="{H}" math="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'+''.join(C)+'</root></mxGraphModel></diagram></mxfile>')
subprocess.run(['rsvg-convert','-f','pdf','-o','tex/figures/overview.pdf','tex/figures/overview.svg'],check=True); subprocess.run(['rsvg-convert','-z','2','-o','tex/figures/overview.png','tex/figures/overview.svg'],check=True)
import xml.dom.minidom as m; m.parse('tex/figures/overview.drawio'); print('ok',len(C))
