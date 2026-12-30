"""supplement section on the maintenance edits: totals of both runs, the comparison of both runs, every lost edit of the main run"""
import sys,os,json,pickle,collections,statistics as st,io,contextlib
os.chdir('/home/claude/p10'); sys.path[:0]=['/home/claude/p10']; import cmpw2
from cond import cond
esc=lambda s:str(s).replace('_','\\_').replace('&','\\&').replace('%','\\%').replace('#','\\#')
N={'gptoss-120b':'gpt-oss-120b','qwen38-27b':'Qwen3.8-27B','dsv4-flash':'DeepSeek-V4-Flash','glm53-flash':'GLM-5.3-Flash'}; TK=('simplify','speed','modernise','rewrite'); U=json.load(open('units.json')); PL={f"{r['project']}_{r['fix'][:10]}":r['cve'] for f in('/home/claude/p5/plan.json','/home/claude/p5/plan_x.json') for r in json.load(open(f))}
for n,u in U.items():
    if n not in PL and u.get('state'): PL[n]=pickle.load(open(u['state'],'rb'))['rec']['cve']
def lost(M):
    C=json.load(open(f'class_{M}.json')); C.setdefault('false',[])
    if M=='gptoss-120b': C['false']+=['mistune_1bef343ade','werkzeug_cf275f42ac','pypdf_77d7b8d7cf']   # whole tests, read on 28 December, listed in total2.py
    O=[]
    for n in U:
        p=f'res/{M}/{n}.pkl'
        if os.path.exists(p): r=pickle.load(open(p,'rb')); L=[(e['task'],e['seed']) for e in r['edits'] if e.get('hits') and e['hits']&r['FB']]
        else:
            q=next((q for q in ((f'rest/v2/{n}.edits.pkl',) if M.endswith('-v2') else (f'rest/{M}/{n}.edits.pkl',f'rest/both/{n}.edits.pkl')) if os.path.exists(q)),None)
            if not q: print('NO FILE',M,n); continue
            L=[(e['task'],e['seed']) for e in pickle.load(open(q,'rb'))['edits'] if e.get('model',M)==M and e['lost']]
        for t,s in L: q=f'{n}|{t}|{s}'; O.append((n,t,s,next((c for c in('false','prompt','small') if n in C.get(c,[]) or q in C.get(c,[])),'clear')))
    return O
L={m+v:lost(m+v) for m in N for v in('','-v2')}; W=[]; w=W.append
VAL=json.load(open('/home/claude/paper/valid.json'))
w('\\section{Maintenance Edits by Language Models (RQ4)}\\label{s:edits}'); w('This section belongs to Section 5.4 of the paper. The 113 fixes are the 119 usable fixes without one fix that changes no function and five whose changed functions have more than 500 lines. Each model received 452 prompts, that is, four tasks for each fix, with the seeds 0, 1 and 2, a temperature of 0.7 and a top-p value of 0.95. The models were run without changes of their weights on one supercomputer, and the package lists the exact versions.')
w('\\paragraph{Two runs.} The prompts of the first run showed the changed functions and the imports of the file, but not the constants, class attributes and other functions that these functions use. Some models then invented such constants, for example a new list of allowed headers. A developer with the file at hand would hardly do so. For the 92 fixes that use such names, the prompts were therefore repeated with these parts, which were shown for information only. For the other 21 fixes, the answers of the first run were kept. The result is the main run of the paper. Table~\\ref{s:runs} compares both runs. The decision was made after the edits of gpt-oss and most edits of Qwen in the first run had been judged.')
w('\\begin{table}[h]\\centering\\footnotesize\\caption{Lost Edits in Both Runs. Read: after reading. Invented: losses that come from an invented constant}\\label{s:runs}\\begin{tabular}{@{}llrrrrrrrr@{}}\\toprule Run & Model & Valid & Automatic & Read & Invented & Simplify & Accelerate & Modernise & Rewrite\\\\\\midrule')
for v,t in(('','First'),('-v2','Main')):
    for m in N:
        a=L[m+v]; r=[x for x in a if x[3]!='false']; w(f"{t} & {N[m]} & {VAL[m+v]:,} & {len(a)} & {len(r)} & {sum(x[3]=='prompt' for x in r)} & "+' & '.join(str(sum(x[1]==k for x in r)) for k in TK)+'\\\\')
    if not v: w('\\midrule')
w('\\bottomrule\\end{tabular}\\end{table}')
w('\\paragraph{Comparison of the tests.} Table~\\ref{s:cmp} gives the mean share of the lost edits that the selected tests notice for each group of models, computed as in the paper. The groups contain only fixes with recorded inputs. In the first run, gpt-oss is again the development data of RCS-W.')
def grp(Ms,f):
    with contextlib.redirect_stdout(io.StringIO()): O=[o for M in Ms for o in cmpw2.rows(M) if f(o)]
    F=cmpw2.perfix(O); d,c=cmpw2.ci(F,'rcs_weaker','cov_onepart_filled'); return O,F,d,c
T3=['qwen38-27b','dsv4-flash','glm53-flash']; nf=lambda o:o['kind']!='false'; G=[('Main run, three models',[m+'-v2' for m in T3],nf),('\\quad automatic verdict',[m+'-v2' for m in T3],lambda o:True),('\\quad clear effect only',[m+'-v2' for m in T3],lambda o:o['kind']=='clear'),('\\quad Qwen',['qwen38-27b-v2'],nf),('\\quad DeepSeek',['dsv4-flash-v2'],nf),('\\quad GLM',['glm53-flash-v2'],nf),('Main run, gpt-oss',['gptoss-120b-v2'],nf),('First run, three models',T3,nf),('\\quad no invented constants',T3,lambda o:o['kind'] in('clear','small')),('First run, gpt-oss',['gptoss-120b'],nf)]
w('{\\scriptsize\\setlength{\\tabcolsep}{3pt}\\begin{longtable}{@{}lrrrrrrrrrl@{}}\\caption{Share of Lost Edits That Are Noticed. The Last Column Is the Difference between RCS-W and the Combination with the Same Number of Tests}\\label{s:cmp}\\\\\\toprule Group & Edits & Pairs & One & Cov. & One-part & RCS & Random & Comb. & RCS-W & Difference\\\\\\midrule\\endhead\\bottomrule\\endfoot')
for t,Ms,f in G:
    O,F,d,c=grp(Ms,f); w(f"{t} & {len(O)} & {len(F)} & "+' & '.join(f"{st.mean(x[k] for x in F):.2f}" for k in('one','coverage','one_part','rcs_parts','random_filled','cov_onepart_filled','rcs_weaker'))+f" & {d:+.2f} "+(f"[{c[0]:.2f}, {c[1]:.2f}]" if len({x['project'] for x in F})>1 else '(one project)')+'\\\\'); print(t,len(O),len(F),d,c)
w('\\end{longtable}}'); w('The mean number of tests of RCS-W on these fixes is between two and four. The combination and the random set are filled at random to the same number.')
w('\\paragraph{Every lost edit.} Table~\\ref{s:lost} lists the lost edits of the main run by fix. An entry gives the first letter of the task (S simplify, A accelerate, M modernise, R rewrite) and the seed. Edits with an effect of little importance for security are marked with a circle. Edits in brackets were counted by the automatic judge, but the reading showed that nothing harmful gets through. The last column tells how many of the different edits in the comparison satisfy the condition of the transfer theorem.')
w('{\\scriptsize\\setlength{\\tabcolsep}{3pt}\\begin{longtable}{@{}ll>{\\raggedright\\arraybackslash}p{25mm}>{\\raggedright\\arraybackslash}p{22mm}>{\\raggedright\\arraybackslash}p{14mm}>{\\raggedright\\arraybackslash}p{20mm}l@{}}\\caption{Lost Edits of the Main Run}\\label{s:lost}\\\\\\toprule Project & Advisory & gpt-oss & Qwen & DeepSeek & GLM & Condition\\\\\\midrule\\endhead\\bottomrule\\endfoot')
CO=collections.defaultdict(list)
for m in N:
    with contextlib.redirect_stdout(io.StringIO()): R=cmpw2.rows(m+'-v2')
    for o in R:
        if o['kind']!='false': CO[o['fix']].append(cond(o))
LT=dict(simplify='S',speed='A',modernise='M',rewrite='R')
for n in sorted({x[0] for m in N for x in L[m+'-v2']}):
    cell=lambda m:', '.join({'clear':'%s','prompt':'%s','small':'%s$^\\circ$','false':'(%s)'}[k]%(LT[t]+str(s)) for a,t,s,k in sorted(L[m+'-v2'],key=lambda x:(TK.index(x[1]),x[2])) if a==n); c=PL[n].split('+'); w(f"{esc(n.rsplit('_',1)[0])} & {c[0]}{f' (+{len(c)-1})' if len(c)>1 else ''} & "+' & '.join(cell(m) for m in N)+f" & {f'{sum(CO[n])} of {len(CO[n])}' if CO[n] else '--'}\\\\")
w('\\end{longtable}}'); 
SI=0; SA=0; SC=0
for m in N:
    d=json.load(open(f'silent_v2_{m}-v2.json'))
    with contextlib.redirect_stdout(io.StringIO()): R=cmpw2.rows(m+'-v2')
    for o in R:
        if o['kind']=='false': continue
        k=o['edit'].split('|'); q=[e for e in d[o['fix']]['edits'] if e[0]==k[1] and e[1]==int(k[2])][0]; SA+=1
        if q[2]==0: SI+=1; SC+=o['kind']=='clear'; assert o['kind']!='clear' or o['rcs_weaker']>.9995
w(f"\\paragraph{{Tests of the projects.}} For the fixes with recorded inputs, we ran the project tests that execute the changed functions on every different lost edit. They missed {SI} of the {SA} losses. Of these {SI}, {SC} have a clear effect, and RCS-W caught all {SC} in every repetition. A test that fails after an edit need not concern security, so this count favours the project tests.")
P=json.load(open('mainw.json')); Mu=[o for o in P if o['multi']]
w('\\section{RCS-W on Lost Parts}\\label{s:rcsw}'); w(f"Table~\\ref{{s:rcsw}} gives $\\REC_1$ for the {len(P)} fixes with recorded inputs for which RCS-W could be computed. These are the 87 fixes of the maintenance experiment with recorded inputs, without one whose clock could not be fixed in this run and one for which an operator failed. At most 200 weakenings and 60 removals were made for each fix. In {sum(o['weaker']>0 for o in P)} fixes, at least one of them lets an input through. The values are means of 100 selections. The combination has as many tests as RCS-W. The table lists the fixes with several ways back, and the last rows give the means.".replace('\\label{s:rcsw}','')) 
W[-1]=W[-1].replace('Table~\\ref{s:rcsw}','Table~\\ref{s:rcswt}'); W[-2]='\\section{RCS-W on Lost Parts}'
w('{\\scriptsize\\setlength{\\tabcolsep}{4pt}\\begin{longtable}{@{}llrrrrrrrr@{}}\\caption{$\\REC_1$ of RCS-W and the Other Methods}\\label{s:rcswt}\\\\\\toprule Project & Advisory & One & Coverage & One-part & RCS & Tests & Combination & RCS-W & Tests\\\\\\midrule\\endhead\\bottomrule\\endfoot')
K=('one','coverage','one_part','rcs_parts','rcs_n','cov_onepart_filled','rcs_weaker','n'); fm=lambda o:' & '.join(f"{o[k]:.1f}" if k in('rcs_n','n') else f"{o[k]:.2f}" for k in K)
for o in Mu: w(f"{esc(o['project'])} & {PL[o['name']].split('+')[0]} & {fm(o)}\\\\")
mean=lambda L:' & '.join(f"{st.mean(o[k] for o in L):.1f}" if k in('rcs_n','n') else f"{st.mean(o[k] for o in L):.3f}" for k in K)
w(f"\\midrule \\multicolumn{{2}}{{@{{}}l}}{{Several ways back ({len(Mu)})}} & {mean(Mu)}\\\\ \\multicolumn{{2}}{{@{{}}l}}{{All ({len(P)})}} & {mean(P)}\\\\\\end{{longtable}}}}")
h=[o for o in P if o['rcs_weaker']<o['rcs_parts']-.05]; print('lower',[(o['name'],o['rcs_parts'],o['rcs_weaker']) for o in h])
w('The mean over all fixes is lower for RCS-W than for RCS because of one fix, CVE-2025-43859 in h11. There, both methods select one test, and the test of RCS-W notices fewer of the relapses that only held-out inputs show.' if len(h)==1 else '@@CHECK@@')
import openm
w('\\section{Security Tests Written by Open Models}'); w(f"The four open models also received the fixed prompt of the run with the closed model (Section S10). The answer with seed 0 was judged for the same fixes by the same older pool. The closed model was judged again in the same run as a control. Its value for RCS was the same as before in every fix. The mean of one test or of line coverage differed in two fixes, by at most 0.07, because their runs depend on time limits. Table~\\ref{{s:open}} shows that the open models rarely wrote a test that runs. Most of the others call functions or classes in a way that the project does not support, since the models saw only the changed functions. A fix is usable if at least one test passes with the fix and fails without it.")
w('\\begin{table}[h]\\centering\\scriptsize\\setlength{\\tabcolsep}{4pt}\\caption{Tests Written by Language Models with the Same Prompt. The Last Five Columns Are Means over the Usable Fixes}\\label{s:open}\\begin{tabular}{@{}lrrrrrrrrr@{}}\\toprule Model & Tests & Pass with fix & Fail-to-pass & Usable fixes & One & Coverage & RCS & Whole answer & Tests of RCS\\\\\\midrule')
for m in openm.N:
    r=openm.R[m]; t=openm.S[m]; q=lambda i:st.mean(x[i] for x in r); w(f"{'Closed model' if m=='closed' else N[m]} & {t[0]} & {t[1]} & {t[2]} & {len(r)} of {openm.done} & {q(1):.2f} & {q(2):.2f} & {q(3):.2f} & {q(4):.2f} & {q(5):.1f}\\\\")
w('\\bottomrule\\end{tabular}\\end{table}'); o=[x for m in openm.N[1:] for x in openm.R[m]]
w(f"The {len(o)} usable pairs of an open model and a fix concern {len({x[0] for x in o})} fixes. RCS keeps the value of the whole answer in {sum(abs(x[3]-x[4])<.0005 for x in o)} of them. It is better than line coverage in {sum(x[3]>x[2]+.0005 for x in o)} pairs and worse in {sum(x[3]<x[2]-.0005 for x in o)}. The number of pairs is too small for an interval.")
print('OPEN',len(o),len({x[0] for x in o}),sum(abs(x[3]-x[4])<.0005 for x in o),sum(x[3]>x[2]+.0005 for x in o),sum(x[3]<x[2]-.0005 for x in o),[round(st.mean(x[i] for x in o),3) for i in(1,2,3,4,5)],openm.done)

open('/home/claude/paper/tex/supp-maint.tex','w').write('\n'.join(W)+'\n')
