exec(open('/home/claude/p5/confirm/head2.py').read().split("g('reset','-q','--hard'); g('checkout','-qf','origin/HEAD')")[0])
for c,h in (('28802','b87c32ed'),('28490','48b345f2'),('27962','a5d4b2d4'),('62706','e0863d51')):
    g('reset','-q','--hard'); g('clean','-fdq','-e','*.egg-info'); g('checkout','-qf',h); B,n=suite()
    fs=[f for f in g('diff','--name-only',h+'^',h,'--','authlib').stdout.split() if f.endswith('.py')]; g('checkout','-q',h+'^','--',*fs); F,m=suite(); print(c,'fix time: passed',n,'already failing',len(B),'| removed: passed',m,'new failures',len(F-B),sorted(F-B)[:4],'|',prop(c),flush=True)
g('reset','-q','--hard')
