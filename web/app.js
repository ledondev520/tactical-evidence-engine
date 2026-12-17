"use strict";
const $ = id => document.getElementById(id);
const paths = {
  scan:"M8 3H3v5m13-5h5v5M3 16v5h5m8 0h5v-5M5 12q7-10 14 0-7 10-14 0M12 11v2",
  mirror:"M10 4 3 8v8l7 4zm4 0 7 4v8l-7 4z",
  book:"M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
  map:"m3 5 6-2 6 3 6-2v15l-6 2-6-3-6 2zM9 3v15m6-12v15",
  side:"M12 3 4 6v6q0 5 8 9 8-4 8-9V6zM12 3v18",
  wallet:"M19 8V4L4 6q-1 0-1 3v9q0 2 2 2h16V8H3m18 5h-5v3h5",
  reset:"M4 4v6h6M4 10a8 8 0 1 1 2 8",
  down:"m6 9 6 6 6-6", layers:"m2 8 10-5 10 5-10 5zM2 12l10 5 10-5M2 16l10 5 10-5",
  heat:"M12 3c1 7-5 6-3 11l-3-3c-6 13 15 14 13 1-1-4-4-7-7-9Z",
  scope:"M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0M12 2v5m0 10v5M2 12h5m10 0h5",
  bolt:"m14 2-11 12h8l-1 8 11-13h-8z",
  db:"M3 6a9 3 0 1 0 18 0 9 3 0 1 0-18 0v12a9 3 0 1 0 18 0V6M3 12a9 3 0 1 0 18 0",
  close:"m6 6 12 12M6 18 18 6", arrow:"M5 19 19 5M6 5h13v13",
  info:"M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 11v6m0-10v.5",
  check:"m4 12 5 5L20 6", replay:"M4 4h16q2 0 2 2v12q0 2-2 2H4q-2 0-2-2V6q0-2 2-2Zm6 5 5 3-5 3z"
};
const icon = name => '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+paths[name]+'"/></svg>';
document.querySelectorAll("[data-icon]").forEach(i => i.innerHTML = icon(i.dataset.icon));
const pretty = s => s.replace(/[-_]/g," ").replace(/\b\w/g, v=>v.toUpperCase());
const pct = (k,n) => n ? Math.round(100*k/n)+"%" : "—";
const safe = s => String(s).replace(/[&<>"']/g, c => "&#"+c.charCodeAt(0)+";");
const pressed = (el, yes) => el.setAttribute("aria-pressed", yes);
const nameOf = i => String.fromCharCode(65+i%10)+(1+Math.floor(i/10));
const peakKey = obj => Object.keys(obj).sort((a,b)=> obj[b]-obj[a] || Number(a)-Number(b))[0];
const sum = obj => Object.values(obj).reduce((a,b)=>a+b,0);
const add = (obj,key,n) => obj[key]=(obj[key]||0)+n;
const families = {all:"All casts",setup:"Setup",smoke:"Smoke",recon:"Recon",other:"Other"};
let data, selfMode=false, layer="utility", family="all", pin=null, active, peer;
const cellButtons=[];

function interval(k,n) {
  if (!n) return null;
  const z=1.959963984540054, center=k+z*z/2, half=z*Math.sqrt(k*(1-k/n)+z*z/4);
  return [(center-half)/(n+z*z),(center+half)/(n+z*z)];
}

function profile(team,side=$("side").value,buyFilter=$("buy").value) {
  const p={n:0, hits:{}, events:{}, heights:{}, starts:{}, agents:Object.create(null),
    missing:0, observed:0, op:0, sources:{}, buys:{}};
  for (const row of data.rows) {
    if (team!==row.team || row.map!==$("map").value ||
      (side!=="all" && side!==row.side) ||
      (buyFilter!=="all" && buyFilter!==row.buy)) continue;
    p.n+=row.n;
    p.observed+=row.observed;
    p.op+=row.op;
    p.missing+=row.missing[family]||0;
    const buy=p.buys[row.buy]??={k:0,n:0};
    buy.k+=row.op;
    buy.n+=row.observed;
    for (const field of ["agents","starts","sources"]) {
      for (const [key,n] of Object.entries(row[field])) add(p[field],key,n);
    }
    for (const [id,k,count,z] of row.heat[family]||[]) {
      add(p.hits,id,k);
      add(p.events,id,count);
      const heights=p.heights[id]??={};
      for (const [level,n] of Object.entries(z)) add(heights,level,n);
    }
  }
  return p;
}

function initPlot() {
  $("xAxis").innerHTML="ABCDEFGHIJ".split("").map(x=>"<span>"+x+"</span>").join("");
  for(let i=0;i<100;i++) {
    if(i%10===0) $("yAxis").insertAdjacentHTML("beforeend","<span>"+(i/10+1)+"</span>");
    const b=document.createElement("button");
    b.onclick=()=>{pin=i; updateCell();};
    b.onkeydown=e=>{
      const offset={ArrowLeft:-1,ArrowRight:1,ArrowUp:-10,ArrowDown:10}[e.key];
      if (!offset) return;
      e.preventDefault();
      if ((i%10===0 && offset===-1) || (i%10===9 && offset===1)) return;
      cellButtons[i+offset]?.focus();
    };
    $("cells").append(b);
    cellButtons.push(b);
  }
  for (const [id,title] of Object.entries(families)) {
    const b=document.createElement("button");
    b.textContent=title;
    b.value=id;
    b.onclick=()=>{family=id; render();};
    $("families").append(b);
  }
}

// Smooth only the paint. Every printed count and interval uses the original cell.
function paint(counts,max) {
  const canvas=document.querySelector("canvas"), ctx=canvas.getContext("2d");
  const w=canvas.width=500, h=canvas.height=500;
  const colors=[[16,29,50],[24,58,95],[34,112,181],[18,167,197],[47,220,198],
                [176,232,155],[255,222,117],[255,140,73],[254,84,68]];
  const image=ctx.createImageData(w,h);
  for(let y=0;y<h;y++) {
    for(let x=0;x<w;x++) {
      const u=x/50, v=y/50, col=Math.floor(u), row=Math.floor(v);
      let value=0;
      for(let j=Math.max(0,row-1);j<=Math.min(9,row+1);j++) {
        for(let i=Math.max(0,col-1);i<=Math.min(9,col+1);i++) {
          const k=counts[j*10+i];
          if (!k) continue;
          const distance=(u-i-.5)**2+(v-j-.5)**2;
          value+=k/max*Math.exp(-distance*3.25);
        }
      }
      const intensity=Math.min(7.999,value*7.8), index=Math.floor(intensity);
      const p=(y*w+x)*4;
      for(let c=0;c<3;c++) {
        const base=colors[index][c];
        image.data[p+c]=base+(colors[index+1][c]-base)*(intensity-index);
      }
      image.data[p+3]=255;
    }
  }
  ctx.putImageData(image,0,0);
}

function renderMap(preferred) {
  const op=layer==="operator", counts=op?active.starts:active.hits;
  const max=Math.max(0,...Object.values(counts));
  $("plotTitle").textContent=op?"Starting cells":"Utility heatmap";
  $("families").hidden=op;
  $("opNote").hidden=!op;
  for (const b of $("families").children) pressed(b,b.value===family);
  for (const id of ["utility","operator"]) pressed($(id),layer===id);
  $("legendName").textContent=op?"Starts · rounds":"Cast origins · rounds";
  $("max").textContent=max;
  $("noData").hidden=!!max;
  $("noData").textContent=!active.n?"No rounds match these filters":op?"No Operator starts mapped":"No casts mapped for this family";
  paint(counts,max||1);
  cellButtons.forEach((b,i)=>{
    const n=counts[i]||0;
    b.innerHTML="<b>"+n+"</b>";
    b.classList.toggle("zero",!n);
    b.style.color=max && n/max>=.42?"#102443":"";
    b.style.textShadow=max && n/max>=.42?"none":"";
    b.setAttribute("aria-label",nameOf(i)+", "+n+" rounds");
    b.title=nameOf(i)+" · "+n+" rounds";
    b.disabled=!max && i!==preferred;
  });
  pin=preferred??(max?(currentBrief()?.cell??Number(peakKey(counts))):null);
  updateCell();
}

function updateCell() {
  invalidateCoachBrief();
  $("copyBrief").disabled=pin===null;
  const op=layer==="operator";
  cellButtons.forEach((b,i)=>{
    pressed(b,i===pin);
    b.tabIndex=i===pin?0:-1;
  });
  const brief=currentBrief();
  [...$("briefs").children].forEach((b,i)=>pressed(b,brief===data.briefs[i] && pin===brief?.cell));
  const k=(op?active.starts:active.hits)[pin]||0;
  const n=op?active.observed:active.n;
  const peak=peakKey(active.heights[pin]||{});
  const z=peak===undefined?"—":(peak*2)+" to "+(peak*2+2)+" m";
  const list=[["Cell",pin===null?"—":nameOf(pin)],["Rounds",n?k+" / "+n:"—"],
    [op?"Share":"Casts",op?pct(k,n):active.events[pin]||0],
    [op?"Peer share":"Top Z band",op?(pin===null?"—":pct(peer.starts[pin]||0,peer.observed)):z]];
  $("readout").innerHTML=list.map(([label,v])=>'<div><span class="label">'+label+
    '</span><strong>'+v+'</strong></div>').join("");
  finding(k,n);
}

function sideDetail(brief) {
  const sides=["attacker","defender"].map(side=>{
    const [a,b]=[brief.team,data.home].map(team=>profile(team,side));
    const k=a.hits[pin]||0, j=b.hits[pin]||0;
    if (!a.n || !b.n) return null;
    const name=side==="attacker"?"Attack":"Defense";
    return {gap:Math.abs(k/a.n-j/b.n),
      text:name+" · "+shortNames[brief.team]+" "+k+"/"+a.n+" vs C9 "+j+"/"+b.n};
  });
  return sides.filter(Boolean).sort((a,b)=>b.gap-a.gap)[0]?.text;
}

function finding(k,n) {
  const op=layer==="operator", small=n<data.small;
  const sample=$("sample");
  sample.classList.toggle("low",small);
  sample.innerHTML=icon(small?"info":"check")+(small?"Small sample":"Sample")+" · n="+n;
  $("cardTitle").textContent=selfMode?"Cloud9 self-scout":"Anti-Strat";
  $("quick").hidden=!n || pin===null;
  if (!n || pin===null) {
    $("finding").innerHTML='<p class="empty">'+(!active.n?"No matching rounds. Change a filter or reset.":
      op?"No mapped starts. Try Utility or a different economy.":"No mapped casts. Try another utility family.")+"</p>";
    return;
  }
  const percent=(k*100/n).toFixed(1)+"%";
  const [lo,hi]=interval(k,n).map(v=>Math.max(0,v*100));
  const otherName=data.teams[selfMode?$("team").value:data.home];
  const otherK=(op?peer.starts:peer.hits)[pin]||0;
  const otherN=op?peer.observed:peer.n;
  const label=nameOf(pin);
  $("quickTitle").textContent=$("cardTitle").textContent+" · "+label;
  $("quickStat").textContent=percent+(otherN?" vs "+(100*otherK/otherN).toFixed(1)+"%":"");
  const direction=otherN?" · "+gapText(100*(k/n-otherK/otherN)):"";
  const brief=currentBrief();
  const selected=brief?.cell===pin;
  const advice=selected && review[briefKey(brief)];
  const detail=advice && sideDetail(brief);
  const cue=advice || (!k?"No observations here. Select a populated cell before drawing a conclusion.":
    op?"Compare these starts with the first rotation in the VOD. The snapshot covers freeze-end only.":
    selfMode?"Review our first casts here. Test an alternate origin in practice and compare the timing.":
    family==="setup"?"Compare setup timing across these rounds. Flag repeated openings for the next scrim.":
    family==="smoke"?"Review smoke timing here against the first rotation. Test a delayed opening in a scrim.":
    family==="recon"?"Tag the first information cue in these rounds. Rehearse a different reveal timing.":
    "Check these "+k+" rounds for the same opening cue. Rehearse a delayed reply if it repeats.");
  const subject=op?"Operator starts":family==="all"?"Utility casts":families[family]+" casts";
  $("finding").innerHTML=`
    <div class="metric"><strong>${percent}</strong><span><b>${subject} in ${label}</b><br>${k} of ${n} rounds</span></div>
    <div class="interval"><span>Wilson 95% &nbsp;${ciText(k,n)}</span>
    <span class="range"><b style="left:${lo}%;width:${hi-lo}%"></b><em style="left:clamp(0px, calc(${percent} - 2px), 100% - 4px)"></em></span></div>
    <div class="cue"><i>${icon("replay")}</i><div><strong>${detail||((small?"Replay check":"Review")+" · "+label+direction)}</strong>${cue}</div></div>
    <div class="compare"><span>${safe(otherName||"Peer")} in ${label}${detail?direction:""}</span><b>${otherN?otherK+" / "+otherN+" · "+(100*otherK/otherN).toFixed(1)+"%":"No comparison"}</b></div>
    <div class="compare stats"><span>${selected?"Adjusted p "+brief.adjusted_p.toExponential(2):"Same filters"}</span>
    <span>${otherN?"Wilson 95% "+ciText(otherK,otherN):""}</span></div>`;
}

function distribution() {
  const p=active;
  const leader=peakKey(p.agents);
  const byBuy=$("buy").value==="all"?["eco","light","full","unknown"] : [$("buy").value];
  const hist=byBuy.filter(x=>x!=="unknown"||p.buys[x]).map(x=>{
    const {k,n}=p.buys[x]||{k:0,n:0};
    return `<div class="hist"><span>${pretty(x)}</span><span class="range"><b style="width:${n?pct(k,n):"0%"}"></b></span>
    <span>${n?k+" / "+n:"—"}</span><b>${pct(k,n)}</b></div>`;
  }).join("");
  const origin=peakKey(p.starts);
  const note=leader?`Lead agent <b>${safe(pretty(leader))}</b> · ${p.agents[leader]} holds`+
    (origin===undefined?"":" · Top cell <b>"+nameOf(origin)+"</b>"):
    p.observed?"No Operator held at freeze-end.":"No complete inventory snapshots.";
  $("distribution").innerHTML=`
    <div class="metric"><strong>${pct(p.op,p.observed)}</strong><span>${p.op} / ${p.observed} rounds held at freeze-end</span></div>
    ${hist}<p class="minor">${note}</p>`;
}

function render(preferred) {
  const opponent=$("team").value;
  const focus=selfMode?data.home:opponent;
  active=profile(focus);
  peer=profile(selfMode?opponent:data.home);
  $("teamLabel").textContent=selfMode?"Cloud9 compared with":data.home?"Opponent vs Cloud9":"Opponent";
  document.querySelector("h1").textContent=data.teams[opponent];
  $("badge").textContent=selfMode?"C9":shortNames[opponent]||data.teams[opponent].split(/\s+/).map(s=>s[0]).join("").slice(0,3).toUpperCase();
  pressed($("scout"),!selfMode);
  pressed($("self"),selfMode);
  $("plotTitle").title=data.teams[focus];
  $("basis").textContent=data.teams[focus]+" · "+pretty($("map").value)+" · "+active.n+" rounds";
  renderMap(preferred);
  distribution();
}

const shortNames={"96":"G2","1079":"SEN","337":"100T","97":"NRG","281":"EG"};
const review={
  "96/lotus/smoke/65":"Check when G2 first smoke from F7. If it precedes a rotation, wait for a second cue in practice.",
  "1079/pearl/setup/52":"Check whether C9 give away their setup from C6. Try a second origin. A zero count can miss rare plays.",
  "337/haven/smoke/26":"Compare the first smoke timings. Test a C9 attack with a different G3 rhythm against 100T.",
  "97/corrode/smoke/36":"Check whether G4 gives away the timing of a C9 attack. Try delaying that smoke against NRG.",
  "281/icebox/setup/72":"Check which agents EG use for C8 setups. Rehearse a later information check against that lineup."
};
const cache=new Map();
let generation=0;
const columns=document.querySelector(".columns");
const fmt=n=>n.toLocaleString("en-US");
const gapText=v=>(v>0?"+":"")+v.toFixed(1)+" pp";
const ciText=(k,n)=>interval(k,n).map(v=>(Math.max(0,v)*100).toFixed(1)).join("–")+"%";
const briefKey=b=>[b.team,b.map,b.layer,b.cell].join("/");
const briefLayer=()=>layer==="operator"?"operator":family;
let briefRevision=0;

function invalidateCoachBrief() {
  briefRevision++;
  if ($("helpDialog").open) $("briefPreview").hidden=true;
  $("copyFeedback").textContent="";
  $("copyFallback").hidden=true;
  $("copyFallback").value="";
}

function briefRate(p,op) {
  const k=(op?p.starts:p.hits)[pin]||0, n=op?p.observed:p.n;
  return k+" / "+n+(n?" ("+(100*k/n).toFixed(1)+"% · Wilson 95% "+ciText(k,n)+")":" (rate and Wilson 95% unavailable)");
}

function filmQuestion(name,cell,op) {
  const n=op?active.observed:active.n, hits=(op?active.starts:active.hits)[pin]||0;
  if (!n) return "No eligible sample. Which side or buy filter gives us footage to check for "+cell+"?";
  if (!hits) return "No mapped hits in "+cell+". Where does "+name+" open instead, and could missing positions hide a use here?";
  if (op) return "From "+cell+", does the Operator hold the first angle or move before the first rotation?";
  if (family==="smoke") return "Does the first smoke from "+cell+" precede a rotation, or does "+name+" hold the site?";
  if (family==="setup") return "Which agent sets up from "+cell+", and how early can the other team spot the setup?";
  if (family==="recon") return "What information does the first reveal from "+cell+" give before the next rotation?";
  return "Which ability comes first from "+cell+", and what does the team do immediately afterward?";
}

function buildCoachBrief() {
  const op=layer==="operator", opponent=$("team").value;
  const focus=selfMode?data.home:opponent, other=selfMode?opponent:data.home;
  const focusName=data.teams[focus]||"Team", otherName=data.teams[other]||"Comparison";
  const side=$("side").value, buy=$("buy").value, cell=nameOf(pin);
  const sides={all:"Both sides",attacker:"Attack",defender:"Defense",unknown:"Unknown side"};
  const economy=buy==="all"?"All buys":pretty(buy);
  const detail=(name,p)=>"- **"+name+"** · "+(op?"":(p.events[pin]||0)+" casts · ")+
    briefRate(p,op)+(op?" complete-snapshot rounds":" distinct rounds · "+p.missing+" unmapped casts across this slice");
  const split=["attacker","defender"].map(s=>{
    const a=profile(focus,s), b=profile(other,s);
    return "- "+sides[s]+" ("+economy+", "+(op?"complete-snapshot rounds":"distinct rounds")+"): "+focusName+" "+briefRate(a,op)+" · "+otherName+" "+briefRate(b,op)+".";
  });
  const a=profile(focus,side,"full"), b=profile(other,side,"full");
  const hold=p=>p.op+" / "+p.observed+(p.observed?" ("+(100*p.op/p.observed).toFixed(1)+"%)":" (rate unavailable)");
  return [
    "# Coach brief — "+focusName+" vs "+otherName,
    "",
    "**"+pretty($("map").value)+" · "+cell+"** · "+(op?"Operator starts":family==="all"?"All cast origins":families[family]+" cast origins")+
      " · "+(sides[side]||pretty(side))+" · "+economy,
    "",
    detail(focusName,active), detail(otherName,peer),
    ...(op?["- Casts are not applicable to Operator starts. Positions are freeze-end snapshots."]:[]),
    ...split,
    "- Operator full-buy holds ("+(sides[side]||pretty(side))+", complete freeze-end inventories across full buys only) · "+focusName+" "+hold(a)+" · "+otherName+" "+hold(b),
    "",
    "**VOD question** — "+filmQuestion(focusName,cell,op),
    "",
    "_Separate team schedules. "+(op?"A hold can be carried over.":"The grid shows origins. Check landing points and timing in replay.")+"_",
  ].join("\n");
}

async function copyCoachBrief() {
  if ($("copyBrief").disabled || !data || !active || !peer || pin===null) return;
  invalidateCoachBrief();
  const revision=briefRevision, text=buildCoachBrief();
  try {
    await navigator.clipboard.writeText(text);
    if (revision===briefRevision) $("copyFeedback").textContent="Coach brief copied.";
  } catch(error) {
    if (revision!==briefRevision) return;
    const fallback=$("copyFallback");
    fallback.value=text;
    fallback.hidden=false;
    $("copyFeedback").textContent="Clipboard unavailable. Select and copy the brief below.";
    fallback.focus();
    fallback.select();
  }
}

function handleShortcut(event) {
  if (event.defaultPrevented || event.repeat || event.isComposing || event.ctrlKey || event.metaKey || event.altKey ||
      (event.shiftKey && event.key!=="?") || event.target?.isContentEditable ||
      event.target?.closest?.("input, select, textarea, [contenteditable]:not([contenteditable='false']), [role='textbox']") ||
      document.querySelector("dialog[open]")) return;
  const key=event.key.toLowerCase();
  if (key==="?") { event.preventDefault(); $("help").click(); return; }
  if (!data) return;
  if (/^[1-5]$/.test(key) && data.briefs[Number(key)-1]) {
    event.preventDefault(); openBrief(data.briefs[Number(key)-1]);
  } else if (key==="s" && !$("self").disabled) {
    event.preventDefault(); $(selfMode?"scout":"self").click();
  } else if (key==="r") {
    event.preventDefault(); $("reset").click();
  } else if (key==="c" && !$("copyBrief").disabled) {
    event.preventDefault(); $("copyBrief").click();
  }
}

function currentBrief() {
  return data.briefs.find(b=>b.team===$("team").value && b.map===$("map").value &&
    b.layer===briefLayer() && $("side").value==="all" && $("buy").value===(layer==="operator"?"full":"all"));
}

function maps(preferred) {
  const own=selfMode && data.home ? Object.keys(data.index[data.home]) : [];
  const available=[...new Set([...Object.keys(data.index[$("team").value]),...own])].sort();
  $("map").replaceChildren(...available.map(name=>new Option(pretty(name),name)));
  if (available.includes(preferred)) $("map").value=preferred;
}

async function readJSON(url) {
  const response=await fetch(url);
  if (!response.ok) throw new Error("Report unavailable");
  return response.json();
}

function shard(team,map) {
  if (!data.index[team]?.[map]) return [];
  const key=team+"-"+map;
  if (!cache.has(key)) {
    const url="data/shards/"+encodeURIComponent(key)+".json?v="+data.sha256.slice(0,16);
    cache.set(key,readJSON(url).then(rows=>{
      if (!rows.length || rows.some(r=>r.team!==team || r.map!==map) ||
          rows.reduce((n,r)=>n+r.n,0)!==data.index[team][map]) throw new Error("Wrong slice");
      return rows;
    }).catch(error=>{cache.delete(key);throw error;}));
  }
  return cache.get(key);
}

async function refresh(preferred=null) {
  const run=++generation, map=$("map").value, team=$("team").value;
  invalidateCoachBrief();
  $("copyBrief").disabled=true;
  columns.setAttribute("aria-busy","true");
  columns.inert=true;
  $("evidence").disabled=true;
  $("issue").hidden=true;
  columns.hidden=false;
  try {
    if (data.sha256) {
      const groups=await Promise.all([shard(team,map),shard(data.home,map)]);
      if (run!==generation) return;
      data.rows=groups.flat();
    }
    render(preferred);
    $("evidence").disabled=false;
    $("loading").hidden=true;
    document.querySelector("main").hidden=false;
  } catch(error) {
    if (run!==generation) return;
    $("copyBrief").disabled=true;
    invalidateCoachBrief();
    columns.hidden=true;
    $("issue").hidden=false;
    $("basis").textContent="";
    $("loading").hidden=true;
    document.querySelector("main").hidden=false;
    console.error(error);
  } finally {
    if (run===generation) {
      columns.setAttribute("aria-busy","false");
      columns.inert=false;
    }
  }
}

function openBrief(b) {
  selfMode=false;
  layer=b.layer==="operator"?"operator":"utility";
  family=layer==="operator"?"all":b.layer||"all";
  $("team").value=b.team;
  $("side").value="all";
  $("buy").value=layer==="operator"?"full":"all";
  maps(b.map);
  return refresh();
}

function initBriefs() {
  $("featured").hidden=!data.briefs.length;
  for (const b of data.briefs) {
    const button=document.createElement("button");
    const name=data.teams[b.team], map=pretty(b.map), group=families[b.layer]||"Operator";
    const gap=gapText(b.delta_pp);
    button.setAttribute("aria-label",name+" vs Cloud9, "+map+", "+group+" "+b.label+", "+gap);
    button.innerHTML=`<span class="rival">${safe(name)}</span><span class="short">${safe(shortNames[b.team]||name)}</span>
      <span class="gap">${gap}</span><span class="detail">${safe(map)} · ${group} ${b.label}</span>`;
    button.onclick=()=>openBrief(b);
    $("briefs").append(button);
  }
}

function reset() {
  return openBrief(data.briefs[0]||data.initial);
}

function evidence() {
  const s=active.sources;
  const b=currentBrief();
  const screen=data.tests?`<h3>Featured Matchup Briefs</h3>
    <p>Five opponents, at least 50 rounds per team. We screened all, setup, smoke and recon origins across buys plus full-buy Operator starts. Each cell counts once per team round. Two-sided Fisher tests use a Bonferroni correction across ${fmt(data.tests)} comparisons. Cards require 20 hits on one side and adjusted p below 0.05. Lowest p first, one card per opponent and map.</p>
    <p>The cue highlights the side with the largest absolute rate difference. That split is descriptive. Adjusted p applies to both sides pooled.</p>
    <p>Gaps in the strip are opponent minus Cloud9. Intervals are pointwise. The test assumes independent rounds. Within-match clustering and composition can change the result. These are scouting leads.</p>
    ${b?.cell===pin?"<p>Selected cell "+b.label+" · adjusted p "+b.adjusted_p.toExponential(3)+"</p>":""}`:"";
  const mapped=sum(active.events), total=mapped+active.missing;
  const coverage=total ? fmt(mapped)+" of "+fmt(total)+" mapped · "+fmt(active.missing)+
    " unmapped · "+(100*mapped/total).toFixed(1)+"%" : "No casts recorded";
  const h=active.heights[pin]||{};
  const op=interval(active.op,active.observed);
  const heights=Object.entries(h).sort(([a],[b])=>a-b)
    .map(([bin,n])=>bin*2+" to "+(bin*2+2)+" m × "+n).join(" · ");
  $("method").innerHTML=`
    <h3>Current report</h3><p>${safe($("basis").textContent)}. The percentage-point difference compares this cell with the peer below it. The comparison applies the same map, side and economy to each team's available games. It is not restricted to head-to-head meetings.</p>
    ${screen}<h3>How to read the grid</h3><p>Each square spans 10% of each GRID map axis. X increases right, Y increases up. Color is smoothed within this view. Numbers count distinct team rounds per cell. Select a cell for details.</p>
    <h3>Cast origins</h3>
    ${layer==="utility"?"<p id='locationCoverage'><b>"+families[family]+"</b> · "+coverage+"</p>":""}
    <p>All families in this slice · ${s.interpolated||0} interpolated, ${s.nearby||0} nearby frames, ${s.feed||0} feed positions, ${s.missing||0} unmapped. No landing locations are inferred.</p>
    <p>${layer==="utility"&&pin!==null?safe(nameOf(pin))+" · "+(heights||"No Z observations")+" · "+((active.events[pin]||0)-sum(h))+" without height.":""}</p>
    <h3>Economy & Operator</h3><p>Freeze-end team loadout value in credits. Eco below 10,000, light below 20,000, full from 20,000. Ownership can include carryover. Only complete inventories enter the denominator. ${op?"95% hold interval "+op.map(v=>pct(v,1)).join("–")+".":""}</p>
    <h3>Uncertainty</h3><p>95% Wilson intervals use team rounds. Fewer than ${data.small} triggers a warning. Rounds share opponents and conditions. Treat a selected peak as a replay hypothesis.</p>
    <h3>GRID · v${data.version}</h3><p>${safe($("source").textContent)}.  ${data.audit.indexed-(data.audit.no_valid_games||0)} series with eligible games. ${Object.keys(data.teams).length} teams · ${new Set(Object.values(data.index).flatMap(Object.keys)).size} maps. Finished maps from valid feed sessions only. ${data.audit.eligible_games_unseen||0} eligible games unobserved.</p>`;
  const dialog=document.querySelector("dialog");
  dialog.showModal();
  dialog.scrollTop=0;
}

async function init() {
  $("help").onclick=()=>{
    const panel=$("briefPreview"), modal=$("helpDialog");
    panel.hidden=$("copyBrief").disabled;
    if (!panel.hidden) {
      const op=layer==="operator", name=data.teams[selfMode?data.home:$("team").value], cell=nameOf(pin);
      $("briefContext").textContent=pretty($("map").value)+" · "+cell+" · "+(op?"Operator":families[family]);
      $("briefTeam").textContent=name;
      $("briefMetric").textContent=op?(active.starts[pin]||0)+" starting rounds":(active.events[pin]||0)+" casts";
      $("briefSample").textContent=briefRate(active,op);
      $("briefQuestion").textContent=filmQuestion(name,cell,op);
    }
    modal.showModal();
    modal.scrollTop=0;
  };
  $("previewCopy").onclick=()=>{
    $("helpDialog").close();
    $("copyBrief").click();
  };
  $("copyBrief").onclick=copyCoachBrief;
  document.addEventListener("keydown",handleShortcut);
  const response=await fetch("data/manifest.json");
  if (response.status===404) {
    data=await readJSON("data/aggregated_scouting.json");
    data.index={};
    for (const r of data.rows) (data.index[r.team]??={})[r.map]=true;
    data.briefs=[];
    data.unknown=["side","buy"].filter(key=>data.rows.some(r=>r[key]==="unknown"));
  } else {
    if (!response.ok) throw new Error("Manifest unavailable");
    data=await response.json();
  }
  if (data.version!==1 || data.size!==10 || !Object.keys(data.index).length) throw new Error("Unsupported schema");
  initPlot();
  const options=Object.entries(data.teams).filter(([id])=>id!==data.home).sort((a,b)=>a[1].localeCompare(b[1]));
  $("team").replaceChildren(...options.map(([key,name])=>new Option(name,key)));
  $("team").onchange=()=>{maps($("map").value);refresh();};
  for (const id of ["side","buy"]) $(id).onchange=()=>refresh(pin);
  $("map").onchange=()=>refresh();
  for (const id of ["utility","operator"]) $(id).onclick=()=>{layer=id;render();};
  for (const id of ["scout","self"]) $(id).onclick=()=>{selfMode=id==="self";maps($("map").value);refresh(pin);};
  $("self").disabled=!data.home;
  for (const id of ["side","buy"]) {
    if (data.unknown.includes(id)) $(id).add(new Option("Unknown","unknown"));
  }
  $("locate").onclick=()=>{$("operator").click();$("operator").focus();};
  $("reset").onclick=reset;
  $("retry").onclick=()=>refresh();
  $("quick").onclick=()=>{
    const card=document.querySelector(".insight");
    card.focus({preventScroll:true});
    card.scrollIntoView({block:"start"});
  };
  $("evidence").onclick=evidence;
  $("close").onclick=()=>document.querySelector("dialog").close();
  const a=data.audit;
  const casts=["interpolated","nearby","feed","missing"].reduce((n,k)=>n+(a[k]||0),0);
  $("source").textContent=(data.mode==="sample"?"GRID sample":"GRID index")+" · "+a.indexed+" series · "+fmt(a.games)+" games · "+fmt(a.rounds)+" rounds";
  $("coverage").textContent="GRID · "+a.indexed+" series · "+fmt(a.games)+" games · "+fmt(casts)+" casts";
  initBriefs();
  await reset();
}
init().catch(error=>{
  $("loading").textContent="Unable to load scouting data. Serve the web directory over HTTP and check the JSON file.";
  console.error(error);
});
