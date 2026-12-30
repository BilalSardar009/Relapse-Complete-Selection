"""writes the maintenance part of the results section from the JSON files of the fresh test"""
import json,re
P='/home/claude/p10/'; T=json.load(open(P+'total6.json')); C=json.load(open(P+'cmp6.json')); D=json.load(open(P+'final.json')); L=json.load(open(P+'pool6.json'))
A,B=C['A without development fixes'],C['B without development fixes']; M,G=L['main3 nodev'],L['gptoss nodev']; f=lambda x:f'{x:.2f}'
neg=lambda s:re.sub(r'(?<![\d.])-(\d)',r'$-$\1',s)
def iv(c,k=2): return neg(f'{c[0]:.{k}f} [{c[1][0]:.{k}f}, {c[1][1]:.{k}f}]')
n=lambda x:f'{x:,}'.replace(',','{,}')
new=[('Qwen3.8-Flash-Next','qwen38-flash-next'),('Nemotron-3.5-30B','nemotron35-30b'),('Granite-3.3-8B','granite33-8b')]
rows='\n'.join(f"{t} & {n(d['valid'])} & {n(d['changed'])} & {d['auto']} & {d['read']} ({d['pct']}\\%) & {d['of_changed']}\\% & {d['fixes']}\\\\" for t,k in new for d in [T[k]])
ch=[('gpt-oss-120b','gptoss-120b-chain'),('Qwen3.8-27B','qwen38-27b-chain'),('DeepSeek-V4-Flash','dsv4-flash-chain'),('GLM-5.3-Flash','glm53-flash-chain')]
crow='\n'.join(f"{t} & "+' & '.join(f"{d[r]['read']} ({d[r]['pct']}\\%)" for r in('r2','r4','r6'))+f" & {d['fixes_ever']}\\\\" for t,k in ch for d in [T[k]])
tot='Together & '+' & '.join(f"{T['all '+r]['read']} ({T['all '+r]['pct']}\\%)" for r in('r2','r4','r6'))+f" & {T['any']['chainfixes']}\\\\"
meth=[('One fail-to-pass test','one'),('Line coverage','coverage'),('One-part removal','one_part'),('RCS (lost parts only)','rcs'),None,('Random set','random'),('One-part removal, coverage','comb'),('Standard mutation','mut'),('RCS-W','rcsw'),None,('RCS-W, learned versions','learn'),('Whole pool','pool')]
trow='\n'.join('\\midrule' if m is None else m[0]+' & '+' & '.join(f(x[m[1]][0]) for x in(M,G,A,B))+'\\\\' for m in meth)
a2,a4,a6=(T['all '+r] for r in('r2','r4','r6')); X=T['A']
s=r'''\subsubsection{Maintenance Edits by Language Models}\label{sec:edits}
Table~\ref{tab:edits} shows how often an ordinary edit lost a part of the protection. In the main run, the judge counted 91 of 5,360 valid edits as lost, and 75 (1.4\%) remained after reading, of which 59 have a clear effect on security. They concern 24 of the 113 fixes. Among the edits that changed the code, the four models lost the protection at similar rates of 1.7 to 2.6\%. In the new test, the three new models lost it in @xread@ of @xvalid@ valid edits, mostly in those of Granite, the smallest model. In the first run, in which the models did not see the constants of the file, 37 of 117 losses came from invented constants.

\begin{table}[t]\centering\caption{Maintenance Edits That Lose a Part of the Protection (113 Fixes, Three Seeds), and Chains of Edits in Which It Is Lost After Two, Four and Six Rounds (339 for Each Model)}\label{tab:edits}
\footnotesize\setlength{\tabcolsep}{2.2pt}\begin{tabular}{@{}lrrrlrr@{}}\toprule
 & Valid & Changed & Lost, & Lost after & Of & Fixes\\
Single edits & edits & edits & autom. & reading & changed & hit\\\midrule
gpt-oss-120b & 1{,}342 & 1{,}331 & 25 & 22 (1.6\%) & 1.7\% & 10\\
Qwen3.8-27B & 1{,}338 & 984 & 31 & 26 (1.9\%) & 2.6\% & 16\\
DeepSeek-V4-Flash & 1{,}332 & 302 & 7 & 5 (0.4\%) & 1.7\% & 3\\
GLM-5.3-Flash & 1{,}348 & 1{,}241 & 28 & 22 (1.6\%) & 1.8\% & 9\\\midrule
@rows@\bottomrule
\end{tabular}

\smallskip\setlength{\tabcolsep}{5pt}\begin{tabular}{@{}lrrrr@{}}\toprule
Chains of edits & 2 rounds & 4 rounds & 6 rounds & Fixes hit\\\midrule
@crow@\midrule
@tot@\bottomrule
\end{tabular}\end{table}

The losses add up when maintenance continues. After two rounds on the same code, a part of the protection was missing in @r2@\% of the chains, after four rounds in @r4@\% and after six rounds in @r6@\% [@r6lo@, @r6hi@]. Later rounds restored it in only @back@ of @ever@ chains. Over six rounds and four models, @cf@ of the 113 fixes lost protection at least once. A low rate for a single edit thus becomes relevant within a few rounds.

\begin{table}[t]\centering\caption{Share of the Lost Edits That the Selected Tests Notice, Mean over Pairs of Model and Fix, Without the Development Fixes. Methods in the Second Block Have the Same Number of Tests}\label{tab:notice}
\footnotesize\setlength{\tabcolsep}{4pt}\begin{tabular}{@{}lcccc@{}}\toprule
 & \multicolumn{2}{c}{Main run} & \multicolumn{2}{c}{New test}\\\cmidrule(lr){2-3}\cmidrule(l){4-5}
 & Three & gpt- & Three new & Six\\
Method & models & oss & models & rounds\\\midrule
@trow@\midrule
Lost edits / pairs & @cnt@\\
Fixes / projects & @fix@\\\bottomrule
\end{tabular}\end{table}

Which tests notice these losses? Table~\ref{tab:notice} compares the methods on the fixes with recorded inputs. In the main run, RCS-W notices 0.80 of the losses for the three models that were not used for its development, whereas the combination of one-part removal and coverage notices 0.55 with as many tests. The difference is 0.25 [0.06, 0.46], and with the four development fixes 0.21 [0.06, 0.39]. For gpt-oss, it was only @gdiff@. The new test, whose rules were fixed in advance, confirms the result. For the three new models, RCS-W notices @Arcsw@ and the combination @Acomb@, with a difference of @Adiff@. In the chains, the values are @Brcsw@ and @Bcomb@, with a difference of @Bdiff@, and here gpt-oss shows an advantage as well, with @Bg@. With the development fixes, the differences are @Adev@ and @Bdev@. RCS-W with the stopping rule gives similar shares of 0.78, @Adesc@ and @Bdesc@.

The ablation shows where the gain comes from. The weaker versions alone reach 0.82 in the main run, so the ways back add nothing on these edits, and RCS for lost parts alone is not better than line coverage. The choice of the operators matters less. With the operators of standard mutation~\cite{mutsurvey}, the same selection comes close to RCS-W, with a difference of @Amut@ for the new models and @Bmut@ for the chains. Over the @pp@ pairs of all columns except gpt-oss, RCS-W is better by @Pmut@. The main step is thus to cover the versions of the fix that let a harmful input through.

Lost edits are themselves such versions. We therefore added to the family all edits of the main run that let an input of the first pool through. In the main run, the judged model never contributed. These learned versions raise the share to @Alearn@ for the new models and to @Blearn@ for the chains. The differences to the combination with as many tests are @ALc@ and @BLc@. Compared with RCS-W, they are @ALr@ and @BLr@, so an additional gain is likely but not certain. Models thus tend to lose a fix in similar ways, and the edits of one model can prepare the tests for others.

The own tests of the projects noticed 0.66 of the losses of the main run and 0.77 of those of the new models. Together with the tests of RCS-W, the shares rise to 0.86 and 0.96, and with the combination to 0.83 and 0.92. RCS-W is therefore a complement and not a replacement.

Theorem~\ref{t:transfer} describes the remaining misses. In the main run with the development fixes, its condition held for 31 of the 37 different losses of the three test models, and without the weaker versions it would have held for only 18. For gpt-oss, it held for only 8 of 20 losses, mostly because the model replaced a careful comparison in PyJWT by a plain text search, which none of our operators does.

Finally, the weak-version share of Section~\ref{sec:weak} tells in advance which tests will notice such losses. Its rank correlation with the share of losses that a test notices was 0.68 in the main run. On the new data, it is @cA@ for the new models and @cB@ for the chains. For $\REC_1$, the values are only @rA@ and @rB@. The weak-version share is thus the better guide for maintenance.

'''
cnt=' & '.join(f"{x['edits']} / {x['pairs']}" for x in(M,G,A,B)); fx=' & '.join(f"{x['fixes']} / {x['projects']}" for x in(M,G,A,B)); ever=sum(T[k]['ever'] for _,k in ch); back=sum(T[k]['back'] for _,k in ch)
v=dict(xread=X['read'],xvalid=n(X['valid']),rows=rows,crow=crow,tot=tot,r2=a2['pct'],r4=a4['pct'],r6=a6['pct'],r6lo=a6['ci'][0],r6hi=a6['ci'][1],back=back,ever=ever,cf=T['any']['chainfixes'],trow=trow,cnt=cnt,fix=fx,gdiff=iv(G['rcsw-comb']),Arcsw=f(A['rcsw'][0]),Acomb=f(A['comb'][0]),Adiff=iv(A['rcsw-comb']),Brcsw=f(B['rcsw'][0]),Bcomb=f(B['comb'][0]),Bdiff=iv(B['rcsw-comb']),Bg=iv(C['B gptoss-120b-chain']['rcsw-comb']),Adev=iv(C['A']['rcsw-comb']),Bdev=iv(C['B']['rcsw-comb']),Adesc=f(A['desc'][0]),Bdesc=f(B['desc'][0]),Amut=iv(A['rcsw-mut'],3),Bmut=iv(B['rcsw-mut'],3),pp=83,Pmut=iv(L['pooled rcsw-mut'],3),Alearn=f(A['learn'][0]),Blearn=f(B['learn'][0]),ALc=iv(A['learn-comb_l']),BLc=iv(B['learn-comb_l']),ALr=iv(A['learn-rcsw_l']),BLr=iv(B['learn-rcsw_l']),cA=iv(C['corr nodev A']['weak']),cB=iv(C['corr nodev B']['weak']),rA=iv(C['corr nodev A']['rec1']),rB=iv(C['corr nodev B']['rec1']))
for k,x in v.items(): s=s.replace(f'@{k}@',str(x))
assert not re.findall(r'@\w+@',s),re.findall(r'@\w+@',s)
q='/home/claude/paper/tex/sections/results.tex'; r=open(q).read(); i=r.index('\\subsubsection{Maintenance Edits by Language Models}'); j=r.index('\\subsubsection{Fixes That Were Later Bypassed}'); open(q,'w').write(r[:i]+s+r[j:]); print('written',len(s.split()))
