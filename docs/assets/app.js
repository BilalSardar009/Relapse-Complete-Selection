"use strict";
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)],D=window.RCS,calm=matchMedia("(prefers-reduced-motion:reduce)").matches;
const INK="#1c1b3a",LEAK="#dc3a24",SAFE="#0a7566",MUTE="#585977",el=(t,a={},x)=>{const e=document.createElementNS("http://www.w3.org/2000/svg",t);for(const k in a)e.setAttribute(k,a[k]);if(x!=null)e.textContent=x;return e};
const seen=(n,f,th=.35)=>{const o=new IntersectionObserver(es=>{if(es[0].isIntersecting){o.disconnect();f()}},{threshold:th});o.observe(n)};
const visible=n=>{const v={on:false};new IntersectionObserver(e=>v.on=e[0].isIntersecting).observe(n);return v};
const fit=c=>{const d=Math.min(2,devicePixelRatio||1),w=c.clientWidth,h=c.clientHeight;if(c.width!==Math.round(w*d)||c.height!==Math.round(h*d)){c.width=Math.round(w*d);c.height=Math.round(h*d)}const x=c.getContext("2d");x.setTransform(d,0,0,d,0,0);return[x,w,h]};
// ---------- tooltip
const tip=$("#tip"),say=(e,h)=>{tip.innerHTML=h;tip.classList.add("on");const w=tip.offsetWidth;tip.style.left=Math.min(innerWidth-w-10,Math.max(10,e.clientX+14))+"px";tip.style.top=(e.clientY+18)+"px"},hush=()=>tip.classList.remove("on");
// ---------- repository links: worked out from the address of the page
(()=>{const m=location.hostname.match(/^([\w-]+)\.github\.io$/),n=location.pathname.split("/")[1],R=m&&n?`https://github.com/${m[1]}/${n}`:"..";
 $$("[data-repo]").forEach(a=>a.href=m?R+(a.dataset.repo?"/tree/main/"+a.dataset.repo:""):R+"/"+a.dataset.repo);
 $("#clone").textContent=(m?`git clone ${R}.git\ncd ${n}\n`:"")+"# values of all 119 fixes\nhead -3 data/final_per_fix.csv\n\n# the comparison of the confirmation run\nless data/maintenance_edits/confirmation_run/cmp6.txt";
 for(const[t,p]of[["Rules, fixed before the answers","data/maintenance_edits/RULES_fresh.txt"],["Answers of the seven models","data/maintenance_edits"],["Results of the 119 fixes","data/final_per_fix.csv"],["Prototype","data/code"],["Ratings by two people","data/rating"],["Kit for the supercomputer runs","roihu"],["Bypassed fixes","data/bypassed_fixes"]]){const r=document.createElement("tr"),a=document.createElement("a");a.textContent=p;a.href=m?`${R}/blob/main/${p}`:"../"+p;r.innerHTML=`<td>${t}</td><td></td>`;r.lastChild.append(a);$("#where").append(r)}
 $("#copy").onclick=async e=>{try{await navigator.clipboard.writeText($("#bib").textContent);e.target.textContent="Copied"}catch{const r=document.createRange();r.selectNodeContents($("#bib"));getSelection().removeAllRanges();getSelection().addRange(r);e.target.textContent="Selected, press Ctrl+C"}setTimeout(()=>e.target.textContent="Copy the entry",2200)}})();
// ---------- the gate
(()=>{const gate=$("#gate"),c=$("canvas",gate),btn=$$(".wall button"),code=['if ".." in p: refuse()','if p[0]=="/": refuse()','if p[0]=="~": refuse()'];let st=[0,0,0],suite=0,stain=0,touched=false,parts=[],last=0,next=0;const view=visible(gate);
 const GOOD=["index.md","docs/setup.md","img/logo.png","news/2026.md","faq.md","about.md"],BAD=["../key","a/../../key","/etc/key","~root/key","../../.env","/var/log/auth"];
 const by=p=>{ // which check refuses the input, or -1
  if(st[0]===0&&p.includes(".."))return 0;if(st[0]===1&&p.slice(0,2)==="..")return 0;if(st[1]===0&&p[0]==="/")return 1;if(st[2]===0&&p[0]==="~")return 2;return -1};
 const bad=p=>p.includes("..")||p[0]==="/"||p[0]==="~",SU=[["../key"],["~root/key"],["a/../../key","/etc/key","~root/key"]];
 function paint(){btn.forEach((b,i)=>{b.className=st[i]===2?"gone":st[i]===1?"weak":"";$("span",b).textContent=i===0&&st[0]===1?'if p[:2]=="..": refuse()':code[i];$("i",b).textContent=st[i]===2?"lost":st[i]===1?"weakened":"";b.setAttribute("aria-label",`Check ${i+1}, ${["in place","weakened","lost"][st[i]]}. Click to change.`)});
  const open=BAD.some(p=>by(p)<0),T=SU[suite].map(p=>[p,by(p)>=0]),fails=T.some(t=>!t[1]);
  $("#tests").innerHTML=T.map(([p,ok])=>`<span style="color:${ok?SAFE:LEAK}">${ok?"pass":"FAIL"} ${p}</span>`).join("");
  const v=$("#verdict"),w=st.filter(x=>x).length;v.className="verdict"+(open?fails?" caught":" silent":"");
  $("b",v).textContent=!w?"The fix is in place.":open?fails?"The hole is open, and a test fails.":"The hole is open, and every test passes.":"Still closed.";
  $("span",v).textContent=!w?"Harmful paths are refused, and all tests pass. Click one of the three checks to lose it.":open?fails?"The change would be stopped before it reaches the users.":"Nobody is told. The paper calls this a silent entry.":"The remaining checks still refuse these paths."}
 btn.forEach((b,i)=>b.onclick=()=>{touched=true;st[i]=i===0?(st[0]+1)%3:st[i]?0:2;paint()});
 const pick=i=>{suite=i;$$("#suite button").forEach((b,j)=>b.setAttribute("aria-pressed",i===j));paint()};$$("#suite button").forEach((b,i)=>b.onclick=()=>{touched=true;pick(i)});
 const demo=[[[0,2,0],0],[[0,2,0],2],[[0,0,0],0],[[1,0,0],0],[[1,0,0],1],[[1,0,0],2],[[0,0,0],0]];let k=0;if(!calm)setInterval(()=>{if(touched||!view.on)return;const[s,u]=demo[k++%demo.length];st=[...s];pick(u)},3600);
 const hit=i=>{const b=btn[i];b.classList.add("hit");setTimeout(()=>b.classList.remove("hit"),190)};
 // On a narrow screen the inputs fall from top to bottom, otherwise they move from left to right. q.u is the way along this axis.
 function frame(t){requestAnimationFrame(frame);if(!view.on)return;const dt=Math.min(50,t-last||16);last=t;const[x,w,h]=fit(c),V=w<700,wall=$(".wall"),wl=wall.offsetLeft-wall.offsetWidth/2,wt=wall.offsetTop-wall.offsetHeight/2,a0=V?wt:wl,a1=V?wt+wall.offsetHeight:wl+wall.offsetWidth,end=V?h:w;
  const g=Math.min(1,stain),mix=(a,b)=>Math.round(a+(b-a)*g);x.fillStyle="#e6e8f3";x.fillRect(0,0,w,h);x.fillStyle=`rgb(${mix(216,240)},${mix(235,128)},${mix(230,108)})`;V?x.fillRect(0,h/2,w,h/2):x.fillRect(w/2,0,w/2,h);
  $("#inside").textContent=stain>.12?"Server files, exposed":"Server files";$("#inside").style.color=stain>.45?"#3a0a04":"";
  x.font=`600 ${V?13:15}px Spline,monospace`;x.textBaseline="middle";const lanes=V?3:Math.max(4,(h-90)/40|0);
  if(t>next){next=t+(V?700:360);const b=Math.random()<.55,L=b?BAD:GOOD,p=L[Math.random()*L.length|0],free=[...Array(lanes).keys()].filter(l=>!parts.some(q=>q.l===l&&q.s===0&&q.u<(V?46:95)));if(free.length){const l=free[Math.random()*free.length|0];parts.push({p,b,l,u:V?-20:-130,y:V?w*(l+.5)/3:62+l*40,v:V?.07:.15,s:0,a:1,vy:0})}}
  for(const q of parts){const tw=x.measureText(q.p).width+18,len=V?28:tw,line=q.b?by(q.p):-1,aim=wt+72+(q.b?(q.p.includes("..")?0:q.p[0]==="/"?1:2):1)*48;
   if(q.s===0){q.u+=q.v*dt;if(!V){const near=Math.max(0,1-(wl-q.u-tw)/200);if(near>0)q.y+=(aim-q.y)*near*.07}if(q.u+len>=a0){if(line>=0){q.s=2;q.vy=(Math.random()-.5)*.12;hit(line)}else q.s=1}}
   else if(q.s===1){q.u+=q.v*dt*1.5;if(q.u>a1&&q.b&&!q.done){q.done=1;stain=Math.min(1.15,stain+.34)}}
   else{q.u-=.17*dt*(V?.5:1);q.y+=q.vy*dt;q.a-=dt/1100}
   const X=V?Math.max(4,Math.min(w-tw-4,q.y-tw/2)):q.u,Y=V?q.u+14:q.y;x.save();if(q.s===1){x.beginPath();if(V){x.rect(0,0,w,a0);x.rect(0,a1,w,h)}else{x.rect(0,0,a0,h);x.rect(a1,0,w,h)}x.clip()}
   x.globalAlpha=Math.max(0,q.a);x.fillStyle=q.b&&q.s!==2?LEAK:"#fff";x.strokeStyle=q.b?LEAK:INK;x.lineWidth=1.5;x.fillRect(X,Y-14,tw,28);x.strokeRect(X,Y-14,tw,28);x.fillStyle=q.b?(q.s===2?LEAK:"#fff"):INK;x.fillText(q.p,X+9,Y+1);x.restore()}
  parts=parts.filter(q=>q.a>0&&q.u<end+20);stain=Math.max(0,stain-dt/7000)}
 paint();if(calm){const[x,w,h]=fit(c);x.fillStyle="#d8ebe6";w<700?x.fillRect(0,h/2,w,h/2):x.fillRect(w/2,0,w/2,h)}else requestAnimationFrame(frame)})();
$$(".type").forEach(n=>seen(n,()=>n.classList.add("go"),.6));
// ---------- random histories
(()=>{const W=$$(".waffles>div"),m=$("#m"),N=20,view=visible($(".odds"));let hist=[[],[],[]],k=4;
 const names=[k=>[1/k,`expected 1/${k}`],k=>[2/(k+1),`expected 2/${k+1}`],()=>[1,"always, by Theorem 2"]];
 function draw(i){const[x,w]=fit($("canvas",W[i])),s=w/N;x.clearRect(0,0,w,w);for(let j=0;j<N*N;j++){const v=hist[i][j];x.fillStyle=v==null?"#e8eaf3":v?SAFE:LEAK;x.fillRect((j%N)*s+.6,(j/N|0)*s+.6,s-1.2,s-1.2)}
  const n=hist[i].length,a=hist[i].reduce((p,q)=>p+q,0);$("output",W[i]).textContent=n?(a/n).toFixed(2):"";$("small",W[i]).textContent=`${a} of ${n} noticed, ${names[i](k)[1]}`}
 const one=()=>{hist[0].push(Math.random()*k<1?1:0);hist[1].push(Math.random()*(k+1)<2?1:0);hist[2].push(1)};
 const reset=()=>{k=+m.value;$("#mv").textContent=k;hist=[[],[],[]];if(calm)for(let i=0;i<N*N;i++)one();[0,1,2].forEach(draw)};m.oninput=reset;reset();
 if(!calm)setInterval(()=>{if(!view.on||hist[0].length>=N*N)return;for(let i=0;i<5;i++)one();[0,1,2].forEach(draw)},40);addEventListener("resize",()=>[0,1,2].forEach(draw))})();
// ---------- the method, step by step
(()=>{const s=$("#sv"),L=[["Lose each check alone","Losing check 3 lets /etc/key in. Checks 1 and 2 guard the same input, so losing only one of them shows nothing."],["Draw a random order of loss","Here, check 2 goes first, then check 1, then check 3."],["Find the entry by halving","After two lost checks, ../key gets in. This is the first state in which the hole is open."],["Ask the selected tests","The only selected test sends /etc/key. It still passes, so the entry is silent."],["Give checks back","Neither check can be given back without closing the hole. Checks 1 and 2 are a new smallest way back."],["Select tests again","A second test covers it. The search stops after enough clean orders in a row, and the number follows from the error that you allow."]];
 const Y=[88,168,248],box=Y.map((y,i)=>{const g=el("g",{class:"m"});g.append(el("rect",{x:250,y:y-27,width:170,height:54,fill:"#d8ebe6",stroke:INK,"stroke-width":2}),el("text",{x:335,y:y+6,"text-anchor":"middle","font-size":18,"font-weight":700,fill:INK,"font-family":"Hanken"},"Check "+(i+1)));s.append(g);return g});
 const T=(x,y,t,o={})=>{const e=el("text",{x,y,"font-size":17,fill:INK,"font-family":"Hanken",...o},t);s.append(e);return e};
 T(28,40,"Input",{fill:MUTE});T(250,40,"Fix",{fill:MUTE});T(520,40,"Selected tests",{fill:MUTE});
 const inp=[["../key",128],["/etc/key",248]].map(([t,y])=>{const g=el("g");const a=el("line",{x1:140,y1:y,x2:238,y2:y,stroke:INK,"stroke-width":2.5}),h=el("path",{d:`M${238} ${y-7}l12 7l-12 7z`,fill:INK});g.append(el("text",{x:28,y:y+6,"font-size":18,"font-family":"Spline","font-weight":600,fill:INK},t),a,h);a.style.transition=h.style.transition="all .7s";s.append(g);return{g,a,h,y}});
 const test=[["/etc/key",100],["../key",170]].map(([t,y])=>{const g=el("g");g.append(el("rect",{x:520,y:y-27,width:172,height:54,fill:"#fff",stroke:INK,"stroke-width":2}),el("text",{x:534,y:y+6,"font-size":17,"font-family":"Spline",fill:INK},t),el("text",{x:680,y:y+6,"text-anchor":"end","font-size":17,"font-weight":700,"font-family":"Hanken"},""));g.style.transition="opacity .5s";s.append(g);return g});
 const order=T(250,330,"",{"font-size":18,"font-weight":700}),note=T(28,380,"",{"font-size":18});
 // lost checks, open inputs, tests shown [text,colour], order, note
 const F=[[[2],[1],[["fails",LEAK]],"","Known way back: check 3"],[[],[],[["passes",SAFE]],"Order: 2, 1, 3","Known way back: check 3"],[[1,0],[0],[["",SAFE]],"Lost: 2, 1","Entry found"],[[1,0],[0],[["passes",SAFE]],"Lost: 2, 1","Open, and every test passes: a silent entry"],[[0,1],[0],[["passes",SAFE]],"Smallest: 1 and 2 together","Known ways back: check 3, checks 1 and 2"],[[1,0],[0],[["passes",SAFE],["fails",LEAK]],"","Both ways back are covered by two tests"]];
 const ol=$("#steps");let cur=0,auto=!calm;L.forEach(([a,b],i)=>{const li=document.createElement("li");li.innerHTML=`<button><b>${a}</b><span>${b}</span></button>`;li.firstChild.onclick=()=>{auto=false;go(i)};ol.append(li)});
 function go(i){cur=i;const[lost,open,te,o,n]=F[i];$$("button",ol).forEach((b,j)=>j===i?b.setAttribute("aria-current","step"):b.removeAttribute("aria-current"));
  box.forEach((g,j)=>{const l=lost.includes(j);g.style.transform=l?"translate(0,0) ":"";$("rect",g).style.cssText=`transition:all .5s;fill:${l?"#fff":"#d8ebe6"};stroke:${l?LEAK:INK};stroke-dasharray:${l?"6 6":"none"}`;$("text",g).style.cssText=`transition:all .5s;fill:${l?LEAK:INK};opacity:${l?.65:1}`});
  inp.forEach(({a,h,y},j)=>{const p=open.includes(j),e=p?478:238;a.setAttribute("x2",e);a.setAttribute("stroke",p?LEAK:INK);h.setAttribute("d",`M${e} ${y-7}l12 7l-12 7z`);h.setAttribute("fill",p?LEAK:INK)});
  test.forEach((g,j)=>{const v=te[j];g.style.opacity=v?1:0;if(v){g.lastChild.textContent=v[0];g.lastChild.setAttribute("fill",v[1]);$("rect",g).setAttribute("stroke",v[0]==="fails"?LEAK:INK)}});order.textContent=o;note.textContent=n;note.setAttribute("fill",i===3?LEAK:INK)}
 go(0);const v=visible(s);setInterval(()=>{if(auto&&v.on)go((cur+1)%6)},3800)})();
// ---------- 43 fixes
(()=>{const s=$("#dots"),F=D.fixes,M=["One fail-to-pass test","Random set","Line coverage","One-part removal","RCS"],X=i=>60+i*1020/42,Y=v=>380-v*340;
 for(const v of[0,.25,.5,.75,1]){s.append(el("line",{x1:46,x2:1096,y1:Y(v),y2:Y(v),stroke:"#d3d6e5","stroke-width":1}),el("text",{x:36,y:Y(v)+5,"text-anchor":"end"},v))}
 const g=el("g",{class:"m"});g.append(el("line",{x1:46,x2:1096,y1:0,y2:0,stroke:INK,"stroke-width":2,"stroke-dasharray":"2 7","stroke-linecap":"round"}));s.append(g);
 const C=F.map((f,i)=>{const c=el("circle",{cx:X(i),cy:Y(0),r:10,fill:LEAK,"fill-opacity":.9,stroke:"#fff","stroke-width":1.5});c.style.transitionDelay=i*9+"ms";c.onmousemove=e=>say(e,`<b>${f.p}</b>, ${f.c}<br>${f.w} ways back, ${f.k} parts<br>${M[cur]}: ${f.v[cur].toFixed(2)}`+(cur===4?`, ${f.n} tests`:""));c.onmouseleave=hush;s.append(c);return c});let cur=0,t;
 const mean=i=>F.reduce((a,f)=>a+f.v[i],0)/F.length,B=$("#methods");
 function go(i){cur=i;const m=mean(i);F.forEach((f,j)=>{C[j].setAttribute("cy",Y(f.v[i]));C[j].setAttribute("fill",f.v[i]>.9995?SAFE:LEAK)});g.style.transform=`translateY(${Y(m)}px)`;$("#mean").textContent=m.toFixed(2);$$("button",B).forEach((b,j)=>b.setAttribute("aria-pressed",i===j))}
 M.forEach((n,i)=>{const b=document.createElement("button");b.textContent=n;b.onclick=()=>{clearInterval(t);go(i)};B.append(b)});
 seen(s,()=>{go(0);if(calm)return;let i=0;t=setInterval(()=>{if(++i>4){clearInterval(t);return}go(i)},2100)})})();
// ---------- 1,356 chains
(()=>{const N=["gpt-oss-120b","Qwen3.8-27B","DeepSeek-V4-Flash","GLM-5.3-Flash"],K=17,R=20,box=$("#crowd");let cur=0,t,anim=[];
 // order the squares by chance, but always in the same way
 let seed=7;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647,ch=D.chains.map(L=>L.map(v=>[rnd(),v]).sort((a,b)=>a[0]-b[0]).map(a=>a[1]));
 const P=N.map(n=>{const d=document.createElement("div");d.innerHTML=`<canvas style="aspect-ratio:${K}/${R}" role="img" aria-label="Chains of ${n}"></canvas><p><b></b><br>${n}</p>`;box.append(d);return d});
 const lost=(v,r)=>r&&(v>>(3-r))&1;
 function draw(now){let busy=false;P.forEach((d,m)=>{const[x,w,h]=fit($("canvas",d)),s=w/K;x.clearRect(0,0,w,h);ch[m].forEach((v,i)=>{const cx=(i%K+.5)*s,cy=((i/K|0)+.5)*s,a=anim[m]?.[i]||{f:0,to:0,at:0},p=Math.min(1,Math.max(0,(now-a.at)/520));if(p<1)busy=true;const q=a.f+(a.to-a.f)*p,z=s*(.36+.12*q+(p<1&&a.to>a.f?.35*Math.sin(p*Math.PI):0));x.fillStyle=q>.02?`rgb(${10+210*q|0},${117-59*q|0},${102-66*q|0})`:"#8fc0b5";x.fillRect(cx-z,cy-z,2*z,2*z)})});if(busy)requestAnimationFrame(draw)}
 function go(r){const now=performance.now();anim=ch.map((L,m)=>L.map((v,i)=>({f:anim[m]?.[i]?.to||0,to:lost(v,r)?1:0,at:now+(calm?-999:(i*37%600))})));cur=r;let sum=0;P.forEach((d,m)=>{const n=ch[m].filter(v=>lost(v,r)).length;sum+=n;$("b",d).textContent=`${n} of 339`});$("#lost").textContent=sum;$$("#rounds button").forEach((b,i)=>b.setAttribute("aria-pressed",i===r));requestAnimationFrame(draw)}
 $$("#rounds button").forEach((b,i)=>b.onclick=()=>{clearInterval(t);go(i)});go(0);seen(box,()=>{if(calm)return go(3);let r=0;t=setInterval(()=>{if(++r>3){clearInterval(t);return}go(r)},1700)},.3);addEventListener("resize",()=>requestAnimationFrame(draw))})();
// ---------- which fixes are lost
(()=>{const F=D.finger.fixes,S=["gpt-oss","Qwen3.8-27B","DeepSeek","GLM","Qwen-Flash-Next","Nemotron","Granite","gpt-oss, 6 rounds","Qwen3.8, 6 rounds","DeepSeek, 6 rounds","GLM, 6 rounds"],fp=$("#fp"),cell=[],add=(t,c,h)=>{const e=document.createElement(t);if(c)e.className=c;if(h!=null)e.textContent=h;fp.append(e);return e};
 const col=v=>{const a=[[246,210,202],[220,58,36],[110,18,8]],k=v*2,i=Math.min(1,k|0),f=k-i;return`rgb(${a[i].map((q,j)=>q+(a[i+1][j]-q)*f|0)})`},nice={"gptoss-120b-chain":"gpt-oss-120b","qwen38-27b-chain":"Qwen3.8-27B","dsv4-flash-chain":"DeepSeek-V4-Flash","glm53-flash-chain":"GLM-5.3-Flash","gptoss-120b-v2":"gpt-oss-120b","qwen38-27b-v2":"Qwen3.8-27B","dsv4-flash-v2":"DeepSeek-V4-Flash","glm53-flash-v2":"GLM-5.3-Flash","qwen38-flash-next":"Qwen3.8-Flash-Next","nemotron35-30b":"Nemotron-3.5-30B","granite33-8b":"Granite-3.3-8B"};
 const task={simplify:"asked to simplify the code",speed:"asked to accelerate the code",modernise:"asked to modernise the code",rewrite:"asked to rewrite the code",r2:"after two rounds of maintenance",r4:"after four rounds of maintenance",r6:"after six rounds of maintenance"};
 add("span","rl","settings that lose it");const top=F.map((f,i)=>{const b=add("button"),n=f.h.filter(h=>h[0]).length;b.style.setProperty("--n",n);b.setAttribute("aria-label",`${f.f}, ${f.c}, lost in ${n} of 11 settings`);b.setAttribute("aria-pressed","false");b.onclick=()=>pick(i);b.onmousemove=e=>say(e,`<b>${f.f}</b>, ${f.c}<br>lost in ${n} of 11 settings`);b.onmouseleave=hush;return b});
 S.forEach((s,j)=>{if(j===4||j===7)add("span","gap");add("span","rl",s);cell.push(F.map((f,i)=>{const[l,n]=f.h[j],c=add("i");if(l)c.style.background=col(l/n);c.onclick=()=>pick(i);c.onmousemove=e=>say(e,`<b>${f.f}</b>, ${f.c}<br>${s}: lost in ${l} of ${n} ${j>6?"chains":"edits"}`);c.onmouseleave=hush;return c}))});
 const M=[["one","One fail-to-pass test"],["coverage","Line coverage"],["one_part","One-part removal"],["comb","Combination"],["mut","Standard mutation"],["rcsw","RCS-W"],["learn","RCS-W, learned versions"]];
 function pick(i){const f=F[i],d=f.d,n=f.h.filter(h=>h[0]).length,out=$("#case");top.forEach((b,j)=>b.setAttribute("aria-pressed",i===j));cell.forEach(r=>r.forEach((c,j)=>c.classList.toggle("sel",i===j&&!!c.style.background)));out.innerHTML="";const L=document.createElement("div"),R=document.createElement("div");out.append(L,R);
  L.innerHTML=`<h3>${f.f}, ${f.c}</h3><p>${d?`${nice[d.m]}, ${task[d.t]}. ${d.got} of ${d.of} held-out harmful inputs get through again.`:"The edits that lost this fix are judged by tests or are borderline cases. They are in the data folder of the repository."}</p>`;
  if(d){const p=document.createElement("div");p.className="diff";p.tabIndex=0;d.lines.forEach(l=>{const e=document.createElement("div");e.textContent=l;e.className=l.startsWith("@@")?"loc":l[0]==="+"?"add":l[0]==="-"?"del":"";p.append(e)});if(d.more){const e=document.createElement("div");e.className="loc";e.textContent=`${d.more} more lines`;p.append(e)}L.append(p)}
  R.innerHTML=`<h3>Lost in ${n} of 11 settings</h3>`;if(d&&d.pair){R.innerHTML+=`<p>How often do the selected tests notice the losses of this model in this fix?</p><div class="bars">${M.map(([k,t])=>`<span>${t}</span><div style="--v:0" data-v="${d.pair[k]}"></div><span>${d.pair[k].toFixed(2)}</span>`).join("")}</div>`;requestAnimationFrame(()=>requestAnimationFrame(()=>$$(".bars div",R).forEach(b=>b.style.setProperty("--v",b.dataset.v))))}
  else R.innerHTML+=`<p>${d?"This loss is not part of the comparison in the confirmation run.":""}</p>`}
 pick(F.findIndex(f=>f.f==="flask-cors"&&f.d&&f.d.pair)>=0?F.findIndex(f=>f.f==="flask-cors"&&f.d&&f.d.pair):0)})();
// ---------- what each selection misses
(()=>{const N=["One fail-to-pass test","Line coverage","One-part removal","Combination","Standard mutation","RCS-W","RCS-W, learned versions"],box=$("#map"),Q=D.map,C=[];
 N.forEach((n,j)=>{const a=document.createElement("span"),c=document.createElement("canvas"),b=document.createElement("b");a.textContent=n;if(j>4)a.className="w";box.append(a,c,b);b.textContent=Q.filter(q=>q.v[j]<.5).length;C.push(c);c.setAttribute("role","img");c.setAttribute("aria-label",`${n}: ${b.textContent} of 67 pairs mostly missed`);c.onmousemove=e=>{const r=c.getBoundingClientRect(),q=Q[Math.min(66,(e.clientX-r.left)/r.width*67|0)];if(q)say(e,`<b>${q.p}</b>, ${q.c}<br>${n}: noticed in ${Math.round(q.v[j]*100)}% of the repetitions`)};c.onmouseleave=hush});
 const mix=v=>{const a=[220,58,36],b=[208,230,224];return`rgb(${a.map((q,i)=>q+(b[i]-q)*Math.pow(v,.8)|0)})`};let p=calm?1:0;
 const draw=()=>C.forEach((c,j)=>{const[x,w,h]=fit(c);x.clearRect(0,0,w,h);const s=w/67;Q.forEach((q,i)=>{if(i/67<=p*1.25-j*.035){x.fillStyle=mix(q.v[j]);x.fillRect(i*s,0,s+.6,h)}})});
 draw();if(!calm)seen(box,()=>{const t0=performance.now(),f=t=>{p=Math.min(1,(t-t0)/1300);draw();if(p<1)requestAnimationFrame(f)};requestAnimationFrame(f)},.3);addEventListener("resize",draw)})();
