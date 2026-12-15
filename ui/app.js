'use strict';
const $ = id => document.getElementById(id);
const gold = c => {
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
function render(){
  if(!model) return;
  const {preview:p,market:m,automation:a}=model;
  const auto=a.enabled;
  const current=a.accounts[$('scenario').value];
  $('mode').textContent=auto?'● Auto paper trading · Both portfolios':'Auto paper trading paused · Manual mode';
  $('mode').className=auto?'up':'warn';
  $('last').textContent=(a.last?'Last run '+time(a.last):'No automatic runs yet')+
    (auto?' · Runs on fresh hourly snapshots, even with this tab closed.':' · Market imports continue.');
  $('toggle').textContent=auto?'Pause both':'Start both';
  $('toggle').disabled=busy;
  $('compare').replaceChildren();
  for(const [key,title] of [['conservative','Conservative'],['optimistic','Optimistic']]){
    const account=a.accounts[key], card=add($('compare'),'div','');
    add(card,'strong',title);
    add(card,'span',gold(account.realized)+' realized',account.realized>=0?'up':'warn');
    add(card,'small',gold(account.tied)+' invested · '+account.review+' to review');
  }
  if(!selectedTab && auto && p.positions.length) tab='held';
  for(const id of ['watch','held','skip','cycles']) $(id).classList.toggle('active',tab===id);
  $('filter').hidden=tab==='cycles';
  const fresh=m.state==='fresh', sales=p.sales.length, n=p.deals.length;
  $('status').replaceChildren();
  add($('status'),'span',model.working?'● Importing':fresh?'● Fresh':m.state==='empty'?'● Waiting for data':'● Stale',fresh?'up':'warn');
  add($('status'),'span',m.snapshot_utc?'   ·   '+time(m.snapshot_utc)+'   ·   '+m.age_minutes+' min old':'');
  $('sync').disabled=busy || syncing || model.working || model.nextCheck>Date.now();
  $('sync').textContent=model.working?'Importing…':model.nextCheck>Date.now()?'Next '+time(model.nextCheck).slice(-5):'Sync now';
  $('stats').replaceChildren();
  for(const [label,key,detail] of [['Available','available','After 20g reserve'],['Cash','cash','100g starting balance'],['Invested','tied',p.positions.length+' open positions'],['Realized P&L','realized','Simulated sales only']]){
    const card=add($('stats'),'div',label); add(card,'strong',gold(p[key]));add(card,'small',detail);
  }
  $('watch').textContent='Watchlist  '+n; $('held').textContent='Positions  '+p.positions.length;
  const headers={cycles:['Snapshot','Buys','Sale fills','Cash','Invested','Realized P&L'],watch:['Item','Qty','Max / unit','Target / unit','Cost','Potential profit','ROI'],held:['Item','Qty','Cost','Target / unit','Review by','Action'],skip:['Exclusion reason','Items']};
  $('head').replaceChildren(); const tr=add($('head'),'tr',''); headers[tab].forEach(t=>add(tr,'th',t));
  $('rows').replaceChildren();
  const q=$('filter').value.toLowerCase().trim();
  const list=tab==='cycles'?a.history.filter(d=>d.scenario===$('scenario').value):tab==='watch'?p.deals:tab==='held'?p.positions:Object.entries(p.skipped).sort((a,b)=>b[1]-a[1]);
  for(const d of list){
    if(tab==='cycles'){
      const row=add($('rows'),'tr','');
      for(const value of [time(d.stamp),d.buys,d.fills,gold(d.cash),gold(d.tied),gold(d.realized)])add(row,'td',value);
      continue;
    }
    if(!(d.name?d.name+' '+d.item:d[0]).toLowerCase().includes(q)) continue;
    const row=add($('rows'),'tr','');
    if(tab==='skip'){add(row,'td',d[0]);add(row,'td',d[1].toLocaleString());continue;}
    const name=add(row,'td',d.name);
    add(name,'small','#'+d.item+(tab==='watch'?'   ·   '+d.samples+' hourly prices':''));
    if(tab==='watch'){
      for(const value of [d.quantity,gold(d.price),gold(d.target),gold(d.cost)])add(row,'td',value);
      add(row,'td','+'+gold(d.profit),'up'); add(row,'td',d.roi+'%','up');
    }else{
      for(const value of [d.remaining,gold(d.cost),gold(d.target),time(d.opened+72*3600000)])add(row,'td',value);
      add(row,'td',d.action,d.action==='REVIEW'?'warn':'up');
    }
  }
  $('empty').hidden=!!$('rows').children.length;
  $('empty').textContent=tab==='cycles'?'No automatic runs yet.':q?'No matches.':tab==='held'?'No positions in this portfolio.':p.reason?'Watchlist paused · '+p.reason:tab==='skip'?'No exclusions.':'No qualifying deals. See Excluded for details.';
  $('total').textContent=n+' proposed buys  ·  '+gold(sum(p.deals,'cost'))+' total';
  add($('total'),'small',sales?sales+' projected sale fills included in balances. Confirm to save.':'Preview only · Filters do not change the batch.');
  $('apply').hidden=auto || tab==='cycles';
  $('apply').disabled=auto || busy || !(sales+n);
  if(auto || tab==='cycles'){
    $('total').textContent=tab==='cycles'?'Last 168 automatic runs · Selected portfolio':p.positions.length+' open positions · '+gold(current.tied)+' invested';
    add($('total'),'small',current.review?'Positions older than 72h remain invested. Review them under Positions.':'Realized P&L excludes unsold inventory. No in-game transactions.');
  }
  $('source').textContent=(model.error||'')+' '+(m.items?m.items.toLocaleString()+' items · '+m.listings.toLocaleString()+' auctions · '+m.gaps.reduce((s,g)=>s+g.missing,0)+' missing hours. ':'')+'Hourly checks while the app is running. Times are local.';
  $('method').textContent='Target is the lower of the recent and current medians. Assumes 5% fee, no lost deposits. '+($('scenario').value==='optimistic'?'Full simulated sale at target.':'Fills capped at 10% of estimated hourly sales at target.')+' No guaranteed returns.';
}
async function load(confirm=false,action=null){
  if(busy) return;
  busy=true; $('toggle').disabled=true; $('scenario').disabled=true; $('apply').disabled=true;
  const scenario=$('scenario').value;
  try{
    if(action){
      const res=await fetch('/auto/'+action,{method:'POST',headers:{'X-GQ':'paper'}});
      if(!res.ok) throw Error(await res.json());
      notice(action==='start'?'Both paper portfolios are active.':'Automatic simulation paused for both portfolios.');
    }
    const r=await fetch('/api/'+scenario,confirm?{method:'POST',headers:{'X-GQ':'paper','If-Match':version}}:{});
    if(!r.ok) throw Error(await r.json());
    model=await r.json();
    if(model.applied) notice('Simulation saved · '+model.applied[0]+' buys, '+model.applied[1]+' sale fills.');
  }catch(e){
    model=null;
    for(const id of ['stats','rows','head','source','total','method','compare','last','mode'])$(id).replaceChildren();
    $('empty').hidden=false;$('empty').textContent='Waiting for a new preview…';
    $('status').textContent='Refreshing…';notice(e.message);$('sync').disabled=true;
  }
  finally{busy=false;$('scenario').disabled=false;render();}
}
$('toggle').onclick=()=>{if(model && !busy)load(false,model.automation.enabled?'pause':'start');};
for(const t of ['watch','held','cycles','skip']) $(t).onclick=()=>{
  selectedTab=true; $(tab).classList.remove('active');tab=t;$(tab).classList.add('active');$('filter').value='';render();
};
$('filter').oninput=render;
$('scenario').onchange=()=>{notice('');load();};
$('apply').onclick=()=>{
  if(!model || busy)return;
  version=model.version;const p=model.preview;
  $('review').textContent=$('scenario').selectedOptions[0].text+' portfolio · Save all '+p.deals.length+' buys for '+gold(sum(p.deals,'cost'))+' and '+p.sales.length+' simulated sale fills? This includes filtered rows.';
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
    notice('Report copied · Both saved portfolios and automatic history. Paste with ⌘V.');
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
