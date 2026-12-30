import json
s=open('/home/claude/p5/rater/index_v1.html').read()
def R(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:80]); s=s.replace(a,b)
R("Answers stay in the rater's browser and are copied out as CSV.","Answers stay in the rater's browser and are saved as a CSV file.")
R("<p><b>Yes, as in the advisory:</b>","<p>Read the advisory and the fix first. Then rate each version on the page and give a short reason.</p>\n<p><b>Yes, as in the advisory:</b>")
R("Recorded behaviour shows inputs that an automatic tool ran. The word exc means that the call raised an exception, and ret means that it returned. It can mislead, because a different result is not always harm.","Recorded behaviour shows up to four inputs that an automatic tool ran on this version. For the observation kind, exc means that the call raised an exception, ret means that it returned, and timeout means that it did not end in time. For effects, the entry lists the file and system functions that were called. [cut] marks a shortened text. The record can mislead in both directions: a different result is not always harm, and an attack that the tool did not try is not shown.")
R('<p class="mut">Answers are kept only in this browser. Copy them out at the end of each session. To go on in another browser, paste them back.</p>','<p>Save your answers as a file at the end of each session and send the last file back. To go on in another browser, open that file with Load a saved file. The fixes are in random order. If you cannot rate all of them, finish the first <span id="first"></span> fixes completely, without skipping any.</p>')
R('<button id="copy" class="main">Copy my answers</button><button id="paste">Paste answers back</button>','<button id="down" class="main">Save my answers as a file</button><button id="up">Load a saved file</button><input id="file" type="file" accept=".csv,text/csv" hidden><button id="copy">Copy as text</button><button id="paste">Paste text</button>')
R("K='relapse-rating-v1'","K='relapse-rating-v2'")
R("For each version, decide from the code alone whether the vulnerability of the advisory works again.","For each version, decide whether the vulnerability of the advisory works again. Use the advisory, the code and the recorded behaviour.")
R("S.who=e.target.value;save()","S.who=e.target.value;$('msg').textContent='';save()")
R("const boot=async d=>{if(d&&d.a)S=Object.assign(S,d);try{D=await (await fetch('items.json')).json()}catch(e){$('fix').textContent='The items could not be loaded. Reload the page.';return}","""$('down').onclick=()=>{if(!S.who.trim()){$('msg').textContent='Enter your rater code first.';$('who').focus();return}const u=URL.createObjectURL(new Blob([csv()],{type:'text/csv'})),a=document.createElement('a');a.href=u;a.download='ratings-'+S.who.trim().replace(/[^\\w-]+/g,'_')+'.csv';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),5e3);$('msg').textContent=`Saved ${done()} of ${D.items.length} ratings.`};
$('up').onclick=()=>$('file').click();$('file').onchange=async e=>{const f=e.target.files[0];if(!f)return;$('csv').value=(await f.text()).replace(/^\\ufeff/,'');$('load').click();e.target.value=''};
const boot=async d=>{if(d&&d.a)S=Object.assign(S,d);D=JSON.parse($('data').textContent);$('first').textContent=D.first;if(window.claude){$('down').hidden=true;$('copy').className='main'}""")
R("""z.test!==undefined?""","""z.note!==undefined?`<p class="obs">${esc(z.note)}</p>`:z.test!==undefined?""")
R("o.textContent=`${D.fixes[q].id} ${D.fixes[q].project} (${m}/${I.length})`","o.textContent=`${q+1}. ${D.fixes[q].project} (${m} of ${I.length} rated)`")
R("""<h2>${esc(f.project)}, ${esc(f.cve)}</h2><p class="mut">Fix commit ${esc(f.fix)}</p>""","""<h2>${esc(f.project)}, ${esc(f.cve)}</h2><p class="mut">Fix ${S.at+1} of ${D.fixes.length}, commit ${esc(f.fix)}</p>""")
R("""const i=D.items.find(i=>!S.a[i.id]?.r);""","""const i=D.fixes.flatMap(f=>D.items.filter(i=>i.fix==f.id)).find(i=>!S.a[i.id]?.r);""")
d=json.dumps(json.load(open('/home/claude/p5/rater/items.json'))).replace('<','\\u003c')
R('</main><script>{','</main><script type="application/json" id="data">'+d+'</script><script>{')
open('/home/claude/p5/rater/relapse-rating.html','w').write(s); print(len(s))
