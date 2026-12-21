'use strict';
const $ = id => document.getElementById(id);
const gold = c => {
  if(c==null)return 'n/a';
  const x = Math.abs(c);
  return (c < 0 ? '−' : '') + Math.floor(x/10000)+'g '+Math.floor(x%10000/100)+'s '+x%100+'c';
};
const time = t => new Date(t).toLocaleString('en-GB',{day:'numeric', month:'short',hour:'2-digit',minute:'2-digit'});
const sum = (list,key) => list.reduce((s,d)=>s+d[key],0);
let model, tab='watch', busy=false, version, syncing=false, selectedTab=false;
const notice = s => { $('notice').textContent=s; $('notice').hidden=!s; };
function add(parent,tag,text,cls=''){
  const el=document.createElement(tag); el.textContent=text; el.className=cls; parent.append(el); return el;
}
const strategies=[['adaptive','Adaptive','#73deae'],['week-conservative','Conservative','#8fbdff'],['week-optimistic','Optimistic¹','#ffcc74'],['adaptive-v2','Adaptive V2','#dbacff'],['adaptive-v3','Adaptive V3','#76dbea'],['waylaid-crates','Waylaid Crates','#ffab88']];
function chart(history,c=$('chart')){
  const w=c.clientWidth,h=c.clientHeight,scale=window.devicePixelRatio||1;
  c.width=w*scale;c.height=h*scale;
  const g=c.getContext('2d');g.scale(scale,scale);g.font='11px sans-serif';g.fillStyle='#a1b1b5';
  if(!history.length){g.fillText('Waiting for the first shared snapshot…',10,65);return;}
  const end=history[0].stamp, rows=history.slice().reverse();
  const start=rows[0].stamp;
  const values=rows.filter(d=>d.equity!=null).map(d=>d.equity/10000);
  const lo=Math.min(99,...values),hi=Math.max(101,...values);
  const x=t=>58+(w-68)*(t-start)/Math.max(1,end-start);
  const y=v=>10+(h-40)*(hi-v)/(hi-lo);
  for(const v of [hi,(hi+lo)/2,lo]){
    g.fillText(v.toFixed(2)+'g',0,y(v)+4);g.strokeStyle='#314145';
    g.beginPath();g.moveTo(58,y(v));g.lineTo(w-10,y(v));g.stroke();
  }
  g.fillText(time(start),58,h-6);
  if(end>start)g.fillText(time(end),w-86,h-6);
  for(const [key,,color] of strategies){
    g.strokeStyle=g.fillStyle=color;g.lineWidth=2;
    let prev=null;
    for(const d of rows.filter(d=>d.scenario===key)){
      if(d.equity==null){prev=null;continue;}
      const a=x(d.stamp),b=y(d.equity/10000);
      if(prev && d.stamp-prev.stamp<5400000){
        g.beginPath();g.moveTo(x(prev.stamp),y(prev.equity/10000));g.lineTo(a,b);g.stroke();
      }
      g.beginPath();g.arc(a,b,d.stamp===end?3:1.3,0,Math.PI*2);g.fill();prev=d;
    }
  }
}
function drawSimulation(){
  if(model && !$('simulation').hidden)chart(model.automation.trial.history);
}
const pages=document.querySelectorAll('nav [data-page]');
for(const button of pages)button.onclick=()=>{
  for(const entry of pages){
    const active=entry===button;
    entry.setAttribute('aria-pressed',String(active));
    $(entry.dataset.page).hidden=!active;
  }
  drawSimulation();
};
window.addEventListener('resize',drawSimulation);
function render(){
  if(!model) return;
  const {preview:p,market:m,automation:a}=model;
  const auto=a.enabled;
  showChecks(model.ahSource,model.ahLatest);
  const ah=model.ahStatus;
  $('ah-action').textContent=ah?.title||'Price check unavailable';
  $('ah-action').className=ah?.state==='ready'?'up':'';
  if(ah?.state==='ready' && ah.source==='adaptive-v3')$('ah-label').textContent='Adaptive V3 · Check prices only. No purchase required.';
  showValidation(model.validation,model.validationError);
  const trial=a.trial, key=$('scenario').value, test=!!trial.accounts[key];
  const current=test?trial.accounts[key]:a.accounts[key];
  $('mode').textContent=auto?'● Auto paper trading · All portfolios':'Auto paused · Manual trades in original portfolios only';
  $('mode').className=auto?'up':'warn';
  $('last').textContent=(a.last?'Last run '+time(a.last):'No automatic runs yet')+
    (auto?' · Runs on fresh hourly snapshots with the app open.':' · Market imports continue.');
  $('toggle').textContent=auto?'Pause all':'Start all';
  $('toggle').disabled=busy;
  $('progress').textContent=trial.start?'Strategy comparison · Since '+time(trial.start)+' · '+trial.runs+' runs':
    'Strategy comparison · Waiting for the first automatic snapshot';
  const expanded=new Set(Array.from($('compare').querySelectorAll('details[open]'),el=>el.dataset.strategy));
  $('compare').replaceChildren();
  $('results').replaceChildren();
  for(const [id,title,color] of strategies){
    const d=trial.accounts[id], card=add($('compare'),'div','');
    const row=add($('results'),'tr','');
    add(row,'td',title).style.color=color;
    const start=d.start || (!d.exits && trial.start);
    add(row,'td',start?time(start):'Pending');
    for(const amount of [d.realized,d.unrealized,d.capped])add(row,'td',gold(amount));
    add(card,'strong',title);
    add(card,'span',gold(d.capped));
    if(d.exits){
      add(card,'small',d.start?'Own start '+time(d.start)+' · '+d.runs+' runs':'Starts on next fresh snapshot');
      if(d.model)add(card,'small','ETA ×'+(d.model.etaFactorPct/100).toFixed(2)+' · '+d.model.calibrationLots+' baseline lots');
      if(d.exits.length)add(card,'small','Full exits · '+d.exits.map(w=>w.hours+'h '+(w.total?w.sold+'/'+w.total:'pending')).join(' / '));
    }
    add(card,'small','Capped equity · At ask '+gold(d.equity));
    add(card,'small','Vendor exit '+gold(d.liquidation));
    add(card,'small',gold(d.realized)+' realized · '+gold(d.unrealized)+' open at ask');
    add(card,'small',(d.bought?(100*d.sold/d.bought).toFixed(1)+'%':'—')+' sold by unit · '+(d.holding==null?'—':d.holding+'h')+' avg. sold holding time');
    add(card,'small','Deposits · '+gold(d.locked)+' locked / '+gold(d.lost)+' lost');
    const stats=d.performance;
    if(stats){
      add(card,'small','Realized per gold-hour · '+(stats.copperPerGoldHour==null?'pending':stats.copperPerGoldHour+'c'));
      add(card,'small','Open ≥24h / 48h / 72h · '+stats.slow.map(gold).join(' / '));
      add(card,'small','No fills ≥24h · '+gold(stats.unsold));
      if(id==='adaptive'||d.exits){
        add(card,'small','Past ETA · '+stats.overdue+' lots · '+gold(stats.overdueCapital));
        if(stats.closed)add(card,'small','Mean ETA vs full exit · '+stats.forecastHours+'h / '+stats.actualHours+'h ('+stats.closed+' closed)');
      }
    }
    add(card,'small',(d.age==null?'—':d.age+'h')+' avg. open age'+(id==='week-optimistic'?' · ¹ Full fills at target':''));
    showCohorts(card,d.cohorts,id,expanded.has(id));
  }
  const exits=trial.exits.map(w=>w.hours+'h '+(w.total?w.percent+'% ('+w.sold+'/'+w.total+')':'pending')+
    (w.medianHours==null?'':' · median '+w.medianHours+'h'));
  $('exitstats').textContent='Adaptive · Full exits by horizon · Mature lots over 30 days · '+exits.join('   /   ');
  const sweep=model.sweep;
  $('sweep').textContent=!sweep?'':'Daily archive · '+sweep.done+'/'+sweep.eligible+' items · '+sweep.valid+' matched · '+sweep.missing+' unpriced · '+sweep.failed+' failed · Independent 7d replays, 0c deposit · Mean capped return (items traded) · '+
    strategies.map(([key,label])=>{const a=sweep.accounts[key];return label+' '+(a.meanPct==null?'n/a':a.meanPct+'%')+' ('+a.traded+')';}).join(' / ');
  const joint=model.portfolio;
  $('portfolio').textContent=joint?'Daily market replay · '+time(joint.start)+' → '+time(joint.end)+' · '+joint.count+' snapshots · '+joint.missing+' missing hours · Historical deposits · Capped equity from 100g per strategy · '+
    strategies.map(([key,label])=>label+' '+gold(joint.accounts[key].capped)).join(' / '):'Daily market replay · Requires 24 fresh archived snapshots and active simulation.';
  showSchedules(joint);
  showVisitSearch(model.visitSearch,model.searchError);
  showAudit(model.visitAudit,model.auditError);
  for(const id of ['rhythm','bestVisits','visitAudit']){
    const box=$(id);
    box.parentElement.classList.toggle('pending',box.hidden);
  }
  const study=model.study;
  $('study').textContent=!study?'':study.error||('API replay · #'+study.item+' · '+time(study.end)+' · '+study.count+
    ' snapshots · '+study.missing+' missing hours · 0c deposit · Capped equity from 100g · '+
    strategies.filter(([key])=>study.accounts[key]).map(([key,label])=>label+' '+gold(study.accounts[key].capped)+' ('+study.accounts[key].lots+' lots)').join(' / '));
  drawSimulation();
  if(!selectedTab && auto && p.positions.length) tab='held';
  for(const id of ['watch','held','lots','skip','cycles']) $(id).classList.toggle('active',tab===id);
  $('filter').hidden=tab==='cycles';
  const fresh=m.state==='fresh', sales=p.sales.length, n=p.deals.length;
  $('activity').textContent=auto
    ? 'Automatic simulation · '+(fresh?'No manual trades needed.':'Waiting for fresh prices.')
    : 'Simulation paused · '+(test?'Restart all portfolios in Settings.':'Review paper trades manually.');
  $('market-error').textContent=model.error||'';
  $('market-error').hidden=!model.error;
  $('status').replaceChildren();
  add($('status'),'span',model.working?'● Importing':fresh?'● Fresh':m.state==='empty'?'● Waiting for data':'● Stale',fresh?'up':'warn');
  add($('status'),'span',m.snapshot_utc?'   ·   '+time(m.snapshot_utc)+'   ·   '+m.age_minutes+' min old':'');
  $('sync').disabled=busy || syncing || model.working || model.nextCheck>Date.now();
  $('sync').textContent=model.working?'Importing…':model.nextCheck>Date.now()?'Next '+time(model.nextCheck).slice(-5):'Sync now';
  $('stats').replaceChildren();
  for(const [label,key,detail] of [['Available','available','After 20g reserve'],['Cash','cash',gold(p.locked)+' in deposits'],['Invested','tied',p.positions.length+' open positions'],['Realized P&L','realized',gold(p.lost)+' deposits lost']]){
    const card=add($('stats'),'div',label); add(card,'strong',gold(p[key]));add(card,'small',detail);
  }
  $('watch').textContent='Watchlist  '+n; $('held').textContent='Positions  '+p.positions.length;
  const headers={lots:['Item','Bought','Sold','Last ask','Realized','Open P&L','State'],cycles:['Snapshot','Buys','Sale fills','Cash','Invested','Realized P&L'],watch:['Item','Qty','Max / unit','Target / unit','Cost','Potential profit','ROI'],held:['Item','Qty','Cost','Target / unit',key==='adaptive'?'Exit from':'Review by','Action'],skip:['Exclusion reason','Items']};
  $('head').replaceChildren(); const tr=add($('head'),'tr',''); headers[tab].forEach(t=>add(tr,'th',t));
  $('rows').replaceChildren();
  const q=$('filter').value.toLowerCase().trim();
  const list=tab==='lots'?current.lots:tab==='cycles'?(test?trial.history:a.history).filter(d=>d.scenario===$('scenario').value):tab==='watch'?p.deals:tab==='held'?p.positions:Object.entries(p.skipped).sort((a,b)=>b[1]-a[1]);
  for(const d of list){
    if(tab==='cycles'){
      const row=add($('rows'),'tr','');
      for(const value of [time(d.stamp),d.buys,d.fills,gold(d.cash),gold(d.tied),gold(d.realized)])add(row,'td',value);
      continue;
    }
    if(!(d.name?d.name+' '+d.item:d[0]).toLowerCase().includes(q)) continue;
    const row=add($('rows'),'tr','');
    if(tab==='skip'){add(row,'td',d[0]);add(row,'td',d[1].toLocaleString());continue;}
    const name=add(row,'td','');
    const link=add(name,'button',d.name,'itemlink');
    link.onclick=()=>openLab(false,d.item,d.remaining||d.quantity,d.target);
    if(['lots','held'].includes(tab)&&d.remaining&&p.stamp-d.opened>=86400000)
      add(name,'small','Slow mover · '+Math.floor((p.stamp-d.opened)/3600000)+'h open','warn');
    add(name,'small','#'+d.item+(tab==='watch'?'   ·   '+d.samples+' hourly prices':''));
    if(tab==='lots'){
      add(name,'small',time(d.opened));
      for(const flag of d.flags)add(name,'small',flag,'warn');
      for(const value of [d.quantity,d.quantity-d.remaining,gold(d.ask),gold(d.realized),gold(d.unrealized),d.action])add(row,'td',value);
    }else if(tab==='watch'){
      if(d.windows)add(name,'small',d.group+' · 24h expected net '+gold(d.expectedNet)+' · expected deposit loss '+gold(d.expectedLoss)+' · full exit '+d.fullExitPct+'% ('+d.windows+' windows)');
      if(d.etaFactorPct)add(name,'small','ETA multiplier ×'+(d.etaFactorPct/100).toFixed(2)+(d.surge?' · Price surge, size reduced':d.eventRisk?' · Event size reduced':''));
      if(d.medians)add(name,'small','7d / 30d: '+gold(d.medians['7'])+' / '+gold(d.medians['30'])+' · Cap '+gold(d.limit)+' · ETA '+(d.etaHours?d.etaHours+'h':'unknown')+' · '+d.observations+' prices');
      for(const value of [d.quantity,gold(d.price),gold(d.target),gold(d.cost)])add(row,'td',value);
      add(row,'td','+'+gold(d.profit),'up'); add(row,'td',d.roi+'%','up');
    }else{
      for(const value of [d.remaining,gold(d.cost),gold(d.target),time(d.opened+72*3600000)])add(row,'td',value);
      add(row,'td',d.action,['REVIEW','EXIT','WAIT DEPOSIT'].includes(d.action)?'warn':'up');
    }
  }
  $('empty').hidden=!!$('rows').children.length;
  $('empty').textContent=tab==='cycles'?'No automatic runs yet.':q?'No matches.':['held','lots'].includes(tab)?'No positions in this portfolio.':p.reason?'Watchlist paused · '+p.reason:tab==='skip'?'No exclusions.':'No qualifying deals. See Excluded for details.';
  $('total').textContent=n+' proposed buys  ·  '+gold(sum(p.deals,'cost'))+' + '+gold(sum(p.deals,'deposit'))+' deposit';
  add($('total'),'small',sales?sales+' projected sale fills included in balances. Confirm to save.':'Preview only · Filters do not change the batch.');
  $('apply').hidden=auto || test || tab==='cycles';
  $('apply').disabled=auto || test || busy || !(sales+n+p.listings.length);
  if(auto || test || tab==='cycles'){
    $('total').textContent=tab==='cycles'?list.length+' recent automatic runs · Selected portfolio':p.positions.length+' open positions · '+gold(current.tied)+' invested';
    add($('total'),'small','Saved equity '+gold(current.equity)+' · Open P&L '+gold(current.unrealized)+' · '+current.review+' to review');
  }
  $('source').textContent=(m.items?m.items.toLocaleString()+' items · '+m.listings.toLocaleString()+' auctions · '+m.gaps.reduce((s,g)=>s+g.missing,0)+' missing hours. ':'')+(m.history?'API histories '+m.history.items+' · Last request '+m.history.last+' · ':'')+'Hourly overview. Times are local.';
  $('method').textContent=(key==='adaptive-v3'||key==='waylaid-crates'?'Experimental · V2 sizing, positive expected 24h net, 20g per recognized group. ':key==='adaptive-v2'?'Experimental V2 · 24h sizing, prior Adaptive outcomes and event exposure. ':key==='adaptive'?'Adaptive uses API and archived prices. Reprice after 24h, allow losses after 72h. ':'')+'5% fee. Unsold units lose their 24h deposit. '+(key.endsWith('optimistic')?'Full simulated sale at target.':'Fills capped at 10% of estimated hourly sales at target.')+' No guaranteed returns.';
}
async function load(confirm=false,action=null){
  if(busy) return;
  busy=true; $('toggle').disabled=true; $('scenario').disabled=true; $('apply').disabled=true;
  const scenario=$('scenario').value;
  try{
    if(action){
      const res=await fetch('/auto/'+action,{method:'POST',headers:{'X-GQ':'paper'}});
      if(!res.ok) throw Error(await res.json());
      notice(action==='start'?'All paper portfolios are active.':'Automatic simulation paused for all portfolios.');
    }
    const r=await fetch('/api/'+scenario,confirm?{method:'POST',headers:{'X-GQ':'paper','If-Match':version}}:{});
    if(!r.ok) throw Error(await r.json());
    model=await r.json();
    if(model.applied) notice('Simulation saved · '+model.applied[0]+' buys, '+model.applied[1]+' sale fills.');
  }catch(e){
    $('ah-action').textContent='Price check unavailable';
    model=null; $('chart').width=0; $('progress').textContent='';
    for(const id of ['results','activity','market-error','stats','rows','head','source','total','method','compare','exitstats','portfolio','rhythm','bestVisits','visitAudit','sweep','study','last','mode'])$(id).replaceChildren();
    $('empty').hidden=false;$('empty').textContent='Waiting for a new preview…';
    $('status').textContent='Refreshing…';notice(e.message);$('sync').disabled=true;
  }
  finally{busy=false;$('scenario').disabled=false;render();}
}
$('toggle').onclick=()=>{if(model && !busy)load(false,model.automation.enabled?'pause':'start');};
for(const t of ['watch','held','lots','cycles','skip']) $(t).onclick=()=>{
  selectedTab=true; $(tab).classList.remove('active');tab=t;$(tab).classList.add('active');$('filter').value='';render();
};
$('filter').oninput=render;
$('scenario').onchange=()=>{notice('');load();};
$('apply').onclick=()=>{
  if(!model || busy)return;
  version=model.version;const p=model.preview;
  $('review').textContent=$('scenario').selectedOptions[0].text+' portfolio · Save all '+p.deals.length+' buys for '+gold(sum(p.deals,'cost'))+' and '+p.sales.length+' simulated sale fills and '+p.listings.length+' listing events? This includes filtered rows.';
  $('dialog').returnValue='cancel';$('dialog').showModal();
};
$('dialog').onclose=()=>{if($('dialog').returnValue==='save')load(true);};
$('sync').onclick=async()=>{
  syncing=true; $('sync').disabled=true; $('sync').textContent='Importing…';
  try{await fetch('/sync',{method:'POST',headers:{'X-GQ':'paper'}});}catch(e){notice('Could not reach the local app.');}finally{syncing=false;load();}
};
load();
setInterval(()=>{if(!document.hidden && !$('dialog').open)load();},15000);

$('copy').onclick=async()=>{
  const button=$('copy');
  button.disabled=true;
  const report=fetch('/report',{cache:'no-store'}).then(response=>{
    if(!response.ok) throw Error('Report unavailable');
    return response.text();
  });
  try{
    // Safari requires clipboard.write to start within the click gesture.
    if(navigator.clipboard?.write && window.ClipboardItem){
      const blob=report.then(text=>new Blob([text],{type:'text/plain'}));
      await navigator.clipboard.write([new ClipboardItem({'text/plain':blob})]);
    }else{
      await navigator.clipboard.writeText(await report);
    }
    notice('Report copied · All saved portfolios and automatic history. Paste with ⌘V.');
  }catch{
    try{
      const text=$('report-text');
      text.value=await report;
      $('report-dialog').showModal();
      text.focus();
      text.select();
    }catch{
      notice('Could not load the report. Check that GoblinQuant is running.');
    }
  }finally{
    button.disabled=false;
  }
};
$('report-dialog').onclose=()=>{$('report-text').value='';};

let changingSource=false;
function showChecks(source,last){
  const v3=source==='adaptive-v3';
  const selector=$('ah-source');
  if(!changingSource){selector.value=source||'general';selector.disabled=false;}
  $('ah-label').textContent=v3?'Adaptive V3 · Saved paper purchases only. No real orders.':'General list, independent of this portfolio. No purchases.';
  $('ah-result').hidden=!last;
  if(!last)return;
  const c=last.counts;
  $('ah-summary').textContent='Last V3 scan · '+time(last.checked*1000)+' · '+c.full+' full, '+c.partial+' partial, '+c.unavailable+' unavailable, '+c.unchecked+' unchecked';
  $('ah-info').textContent='Build '+(last.build||'unknown')+' · '+last.market+' · '+last.ruleVersion+' · Paper budget '+gold(last.paperAvailable)+' · '+last.mode;
  $('ah-rows').replaceChildren();
  for(const d of last.deals)add($('ah-rows'),'small',d.name+' · '+(d.matched??'—')+' / '+d.quantity+' up to '+gold(d.price)+' · '+d.result+(d.reason?' ('+d.reason+')':''));
}
$('ah-source').onchange=async()=>{
  const selector=$('ah-source');
  selector.disabled=changingSource=true;
  try{
    const r=await fetch('/ah-source/'+selector.value,{method:'POST',headers:{'X-GQ':'paper'}});
    if(!r.ok)throw Error();
    const data=await r.json();
    if(model){model.ahSource=data.source;model.ahStatus={title:'Updating AH list…'};}
    load();
    notice('AH list saved. Wait for Mac sync, then reload WoW for automatic checks.');
  }catch{notice('Could not save the AH list. Check the local app.');}
  finally{changingSource=false;selector.disabled=false;render();}
};
let checks=[], checkTimer, batchCode;
function chooseCheck(){
  const all=$('game-item').selectedIndex===0;
  const d=checks[Math.max(0,$('game-item').selectedIndex-1)];
  if(!d)return;
  $('game-price').textContent=all?checks.length+' commodities · Set budget, limits and fee in game':'Snapshot '+gold(d.ask)+' · Max '+gold(d.price)+' · Target '+gold(d.target);
  $('game-code').value=all?batchCode:d.check;
  $('game-copy').textContent='Copy code';
  clearInterval(checkTimer);
  const tick=()=>{
    const left=Math.ceil((d.expires*1000-Date.now())/1000);
    $('game-copy').disabled=left<=0;
    $('game-expiry').textContent=left>0?'Code valid for '+Math.floor(left/60)+'m '+left%60+'s':'Expired · Refresh codes to check again.';
  };
  tick();checkTimer=setInterval(tick,1000);
}
async function loadChecks(){
  clearInterval(checkTimer);
  $('game-fields').hidden=true;
  $('game-note').textContent='Checking the latest local snapshot…';
  $('game-refresh').disabled=true;
  try{
    const r=await fetch('/check-code',{cache:'no-store'});
    const data=await r.json();
    if(!$('game-dialog').open)return;
    if(!r.ok)throw Error(data);
    checks=data.deals;batchCode=data.batch;
    const v3=data.strategy==='adaptive-v3';
    $('ah-title').textContent=v3?'Adaptive V3 · Saved decision':'General list · Full list or one commodity';
    $('ah-help').textContent=v3?'Requires addon 0.5.9+. Only the full batch is checked. '+(data.omitted?data.omitted+' beyond the 24-item limit.':''):'Requires addon 0.4.2+. Up to 24 candidates ranked by gross opportunity.';
    $('game-item').hidden=v3;
    $('game-note').textContent='Snapshot '+time(data.stamp)+(checks.length?'':' · No qualifying commodities. Try after the next import.');
    if(v3&&!checks.length)$('game-note').textContent=data.pending?'Waiting for the automatic V3 run.':'No V3 purchases at '+time(data.stamp)+'. No check needed.';
    $('game-item').replaceChildren();
    add($('game-item'),'option','Full list · '+checks.length+' items');
    if(!v3)for(const d of checks)add($('game-item'),'option',d.name+' #'+d.item);
    $('game-fields').hidden=!checks.length;
    if(checks.length)chooseCheck();
  }catch(e){$('game-note').textContent=e.message;}
  finally{$('game-refresh').disabled=false;}
}
$('game').onclick=()=>{$('game-dialog').showModal();loadChecks();};
$('game-close').onclick=()=>$('game-dialog').close();
$('game-dialog').onclose=()=>clearInterval(checkTimer);
$('game-refresh').onclick=loadChecks;
$('game-item').onchange=chooseCheck;
$('game-copy').onclick=async()=>{
  const field=$('game-code');
  field.select();
  try{await navigator.clipboard.writeText(field.value);$('game-copy').textContent='Copied ✓';}
  catch{$('game-copy').textContent='Press ⌘C';}
};
$('copy-list').onclick=async()=>{
  const button=$('copy-list');
  button.disabled=true;
  const request=fetch('/check-code',{cache:'no-store'}).then(async response=>{
    const data=await response.json();
    if(!response.ok)throw Error(data);
    if(!data.batch&&data.strategy==='adaptive-v3')throw Error(data.pending?'Waiting for the automatic V3 run.':'No V3 purchases in the latest run.');
    if(!data.batch)throw Error('No qualifying commodities. Try after the next import.');
    return data;
  });
  try{
    if(navigator.clipboard?.write && window.ClipboardItem){
      const blob=request.then(data=>new Blob([data.batch],{type:'text/plain'}));
      await navigator.clipboard.write([new ClipboardItem({'text/plain':blob})]);
    }else{
      const data=await request;
      await navigator.clipboard.writeText(data.batch);
    }
    const data=await request;
    notice('Copied '+data.deals.length+(data.strategy==='adaptive-v3'?' V3 items · /gq (addon 0.5.9+)':' items · /gq (addon 0.4.2+)')+' · Expires '+time(data.deals[0].expires*1000));
  }catch{
    try{
      await request;
      if(!$('game-dialog').open)$('game').click();
      notice('Clipboard unavailable. Select the full list and copy the code manually.');
    }catch(e){notice(e.message);}
  }finally{button.disabled=false;}
};

function showCohorts(card,cohorts,id,open){
  if(!cohorts||!Object.keys(cohorts.group).length)return;
  const panel=add(card,'details','');
  panel.dataset.strategy=id;panel.open=open;
  add(panel,'summary','P&L by group and purchase time');
  add(panel,'small','Berlin time · Realized includes lost deposits. Open inventory capped at target.');
  for(const [key,title] of [['group','Item group'],['weekday','Weekday'],['hour','Hour']]){
    add(panel,'b',title);
    for(const [label,b] of Object.entries(cohorts[key]).sort())
      add(panel,'small',label+' · '+b.lots+' lots · '+gold(b.realized)+' realized · '+gold(b.lost)+' lost · '+gold(b.cost)+' tied · '+gold(b.capped)+' capped P&L');
  }
}

function visitHours(hours){
  return hours.map(h=>String(h).padStart(2,'0')+':00').join(' + ');
}

function showSchedules(joint){
  const box=$('rhythm');
  box.replaceChildren();
  box.hidden=!joint?.schedules?.length;
  if(box.hidden)return;
  add(box,'strong','How often to visit the AH?');
  add(box,'small','Same market and 100g per strategy · Berlin time · Capped equity and realized profit · Sales continue offline.');
  const table=add(box,'table','');
  const head=add(add(table,'thead',''),'tr','');
  add(head,'th','Strategy');
  add(head,'th','Every snapshot');
  for(const plan of joint.schedules){
    const cell=add(head,'th',visitHours(plan.hours));
    add(cell,'small',plan.visits+' visits · '+plan.missed+' missed');
  }
  const body=add(table,'tbody','');
  for(const [key,label] of strategies){
    const row=add(body,'tr','');
    add(row,'th',label);
    for(const run of [joint,...joint.schedules]){
      const a=run.accounts[key];
      const td=add(row,'td',run.visits===0?'No visits':gold(a.capped));
      if(run.visits===0)continue;
      add(td,'small',gold(a.realized)+' realized · '+a.lots+' buys'+(a.reposts==null?'':' · '+a.reposts+' reposts'));
    }
  }
}

function showVisitSearch(search,error){
  const box=$('bestVisits');
  box.replaceChildren();
  box.hidden=!search&&!error;
  if(box.hidden)return;
  add(box,'strong','Best historical visit times · Berlin');
  if(error)add(box,'small',error,'warn');
  if(!search)return;
  add(box,'small',time(search.start)+' → '+time(search.end)+' · '+search.count+' snapshots · '+search.missing+' missing hours · '+search.done+' / '+search.total+' schedules');
  add(box,'small','Highest capped equity from 100g in this window. These hours were selected on the same data. Future results may differ.');
  const table=add(box,'table','');
  const head=add(add(table,'thead',''),'tr','');
  for(const label of ['Strategy','Once daily','Twice daily','Three times daily'])add(head,'th',label);
  const body=add(table,'tbody','');
  for(const [key,label] of strategies){
    const row=add(body,'tr','');
    add(row,'th',label);
    for(const [i,b] of search.leaders[key].entries()){
      const cell=add(row,'td','');
      if(!b){cell.textContent=search.done<[24,300,2324][i]?'Pending':'No priced result';continue;}
      add(cell,'strong',visitHours(b.hours));
      add(cell,'small',gold(b.capped)+' capped · '+gold(b.realized)+' realized');
      add(cell,'small',gold(b.tied)+' invested · '+gold(b.lost)+' deposits lost');
      add(cell,'small',b.visits+' visits · '+b.missed+' missed · '+b.lots+' buys · '+b.reposts+' reposts');
      if(b.ties>1)add(cell,'small',b.ties+' schedules tied for first');
      const ext=b.extension;
      if(ext)add(cell,'small','Keeping prior hours: '+visitHours(ext.hours)+' · '+(ext.delta>0?'+':'')+gold(ext.delta)+' across '+ext.extra+' extra visits');
    }
  }
  add(box,'small','Ties favor higher realized profit, then fewer missed visits and earlier hours. Extra visits are measured against the best shorter schedule. Optimistic assumes full sales.');
}

function showAudit(study,error){
  const box=$('visitAudit');
  box.hidden=!study&&!error;
  if(box.hidden)return;
  // Polling should not collapse an open breakdown or move the scroll position.
  const key=JSON.stringify([study?.frozen,study?.forward?.hours,error]);
  if(box.dataset.key===key&&box.childElementCount)return;
  box.dataset.key=key;
  const opened=new Set([...box.querySelectorAll('details[open]')].map(e=>e.dataset.plan));
  box.replaceChildren();
  add(box,'strong','Conservative · What drove the result?');
  if(error)add(box,'small',error,'warn');
  if(!study)return;
  add(box,'small',time(study.start)+' → '+time(study.end)+' · Fixed selection · 100g per replay · Market sales are estimates.');
  function table(parent,headers){
    const t=add(parent,'table','');
    const head=add(add(t,'thead',''),'tr','');
    for(const text of headers)add(head,'th',text);
    return add(t,'tbody','');
  }
  function line(body,values){
    const row=add(body,'tr','');
    for(const value of values)add(row,'td',value);
  }
  const peers=[['adaptive','Adaptive'],['adaptive-v2','V2'],['adaptive-v3','V3']];
  const summary=table(box,['Berlin visits','Capped equity','Realized','Without top 3','5% sales cap','Adaptive V3']);
  for(const p of study.plans){
    const base=p.accounts['week-conservative'];
    line(summary,[visitHours(p.hours),gold(base.capped),gold(base.realized),gold(p.without.capped),gold(p.stress.capped),gold(p.accounts['adaptive-v3'].capped)]);
  }
  add(box,'small','Each test starts over. Without top 3 excludes up to three positive item contributors and reallocates the budget. The 5% test halves the hourly fill cap. Both show ending equity.');
  for(const p of study.plans){
    const panel=add(box,'details','');
    panel.dataset.plan=p.hours.join('-');
    panel.open=opened.has(panel.dataset.plan);
    add(panel,'summary',visitHours(p.hours)+' · '+p.visits+' visits · '+p.missed+' missed · Items, days and decisions');
    add(panel,'small','Full exits by age · '+p.exits.map(w=>w.hours+'h '+(w.total?w.closed+'/'+w.total:'pending')).join(' · '));
    add(panel,'small',p.splitUnits+' / '+p.sold+' simulated units sold with a volume breakdown. This does not confirm a player sale.');
    const items=table(panel,['Item','Bought / sold','Realized','Capped P&L','Lost deposits','Open cost']);
    for(const b of p.items)line(items,[(p.excluded.includes(b.item)?'★ ':'')+b.name+' #'+b.item,b.bought+' / '+b.sold,gold(b.realized),gold(b.capped),gold(b.lost),gold(b.tied)]);
    add(panel,'small','★ Excluded in the separate replay. Realized profit already includes lost deposits.');
    const days=table(panel,['Berlin day','Buys','Units sold','Lost deposits','Realized']);
    for(const [date,d] of Object.entries(p.days).sort())line(days,[date,d.buys,d.sold,gold(d.lost),gold(d.realized)]);
    add(panel,'b','Same visit times · Adaptive purchases and exclusions');
    add(panel,'small','Amounts in parentheses are the Conservative capped profit on those orders. Peer only means an Adaptive purchase without a matching Conservative order.');
    for(const [id,title] of peers){
      const a=p.accounts[id];
      add(panel,'small',title+' · '+gold(a.capped)+' capped · '+gold(a.realized)+' realized · '+Object.entries(p.matching[id]).map(([why,n])=>why+' '+n+(why==='peer only'?'':' ('+gold(p.contributions[id][why])+')')).join(' · '));
    }
    const orders=table(panel,['Berlin','Item','Qty','Unit cost → target','Capped P&L','Adaptive','V2','V3']);
    for(const b of p.items)for(const o of b.orders){
      const date=new Date(o.tick).toLocaleString('en-GB',{timeZone:'Europe/Berlin',day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'});
      line(orders,[date,b.name,o.qty,gold(o.price)+' → '+gold(o.target),gold(o.capped),...peers.map(([id])=>o.peers[id])]);
    }
  }
  const f=study.forward;
  add(box,'strong','Later data · Fixed schedules from '+time(study.frozen));
  if(!f){add(box,'small','First comparison after 24 hours. Original times stay fixed for seven days.');return;}
  add(box,'small',f.hours+'h checkpoint · '+f.count+' fresh snapshots · 100g each · Includes 20:00 and 09:00 + 20:00 as references.');
  const forward=table(box,['Berlin visits','Visits / missed','Capped equity','Realized','Open cost']);
  for(const p of f.plans)line(forward,[visitHours(p.hours),p.visits+' / '+p.missed,p.visits?gold(p.capped):'No visits',gold(p.realized),gold(p.tied)]);
}

function showValidation(data,error){
  const box=$('validation');
  if(!box)return;
  const key=JSON.stringify([data,error]);
  if(box.dataset.key===key)return;
  box.dataset.key=key;
  box.replaceChildren();
  if(error)add(box,'small',error,'warn');
  if(!data){add(box,'small','Waiting for a shared V2 and V3 market snapshot.');return;}
  add(box,'p',data.verdict+' · '+data.hours+' of 336 hours evaluated · Daily checkpoints from '+time(data.start));
  add(box,'small','Each week starts with 100g per strategy. Both weeks need 90% coverage and each strategy needs 30 lots aged 72h across both weeks.');
  if(!data.hours)add(box,'p','First results after a fresh import from '+time(data.start+86400000)+'.');
  for(const [i,w] of data.weeks.entries()){
    add(box,'h3','Week '+(i+1)+' · '+time(w.start)+' · '+w.hours+'h · '+w.missing+' missing');
    const a=w.accounts['adaptive-v2'], b=w.accounts['adaptive-v3'];
    if(!a||!b){add(box,'small','No usable observations.');continue;}
    const table=add(box,'table','');
    const header=add(table,'tr','');
    for(const label of ['Paper trading','Adaptive V2','Adaptive V3'])add(header,'th',label);
    function row(label,fmt){
      const tr=add(table,'tr','');
      for(const value of [label,fmt(a),fmt(b)])add(tr,'td',value);
    }
    for(const [label,k] of [['Capped equity','capped'],['Realized P&L','realized'],['Largest drawdown','drawdown'],['Open cost at 72h','residual'],['Deposits lost','lost'],['Deposits locked','locked']])row(label,x=>gold(x[k]));
    row('Purchases',x=>x.buys);
    for(const h of [24,48,72])row('Full exits by '+h+'h',x=>x.exits[h].join(' / '));
    row('Younger than 72h / still open',x=>x.late+' / '+x.openLate);
    row('Missed / due forecasts',x=>x.missed+' / '+x.due);
    row('Unknown sale time estimates',x=>x.unknown);
    row('Mean absolute error · closed lots',x=>x.errorHours==null?'—':x.errorHours+'h ('+x.matched+')');
    if(w.largest)row('Equity without '+w.largest,x=>gold(x.without));
  }
}
