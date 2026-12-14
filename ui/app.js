'use strict';
const $ = id => document.getElementById(id);
const gold = c => {
  const x = Math.abs(c);
  return (c < 0 ? '−' : '') + Math.floor(x/10000)+'g '+Math.floor(x%10000/100)+'s '+x%100+'c';
};
const time = t => new Date(t).toLocaleString('en-GB',{day:'numeric', month:'short',hour:'2-digit',minute:'2-digit'});
const sum = (list,key) => list.reduce((s,d)=>s+d[key],0);
let model, tab='watch', busy=false, version, syncing=false;
const notice = s => { $('notice').textContent=s; $('notice').hidden=!s; };
function add(parent,tag,text,cls=''){
  const el=document.createElement(tag); el.textContent=text; el.className=cls; parent.append(el); return el;
}
function render(){
  if(!model) return;
  const {preview:p,market:m}=model;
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
  const headers={watch:['Item','Qty','Max / unit','Target / unit','Cost','Potential profit','ROI'],held:['Item','Qty','Cost','Target / unit','Review by','Action'],skip:['Exclusion reason','Items']};
  $('head').replaceChildren(); const tr=add($('head'),'tr',''); headers[tab].forEach(t=>add(tr,'th',t));
  $('rows').replaceChildren();
  const q=$('filter').value.toLowerCase().trim();
  const list=tab==='watch'?p.deals:tab==='held'?p.positions:Object.entries(p.skipped).sort((a,b)=>b[1]-a[1]);
  for(const d of list){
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
  $('empty').textContent=q?'No matches.':tab==='held'?'No positions in this portfolio.':p.reason?'Watchlist paused · '+p.reason:tab==='skip'?'No exclusions.':'No qualifying deals. See Excluded for details.';
  $('total').textContent=n+' proposed buys  ·  '+gold(sum(p.deals,'cost'))+' total';
  add($('total'),'small',sales?sales+' projected sale fills included in balances. Confirm to save.':'Preview only · Filters do not change the batch.');
  $('apply').disabled=busy || !(sales+n);
  $('source').textContent=(model.error||'')+' '+(m.items?m.items.toLocaleString()+' items · '+m.listings.toLocaleString()+' auctions · '+m.gaps.reduce((s,g)=>s+g.missing,0)+' missing hours. ':'')+'Hourly checks while the app is running. Times are local.';
  $('method').textContent='Target is the lower of the recent and current medians. Assumes 5% fee, no lost deposits. '+($('scenario').value==='optimistic'?'Full simulated sale at target.':'Fills capped at 10% of estimated hourly sales at target.')+' No guaranteed returns.';
}
async function load(confirm=false){
  if(busy) return;
  busy=true; $('scenario').disabled=true; $('apply').disabled=true;
  const scenario=$('scenario').value;
  try{
    const r=await fetch('/api/'+scenario,confirm?{method:'POST',headers:{'X-GQ':'paper','If-Match':version}}:{});
    if(!r.ok) throw Error(await r.json());
    model=await r.json();
    if(model.applied) notice('Simulation saved · '+model.applied[0]+' buys, '+model.applied[1]+' sale fills.');
  }catch(e){
    model=null;
    for(const id of ['stats','rows','head','source','total','method'])$(id).replaceChildren();
    $('empty').hidden=false;$('empty').textContent='Waiting for a new preview…';
    $('status').textContent='Refreshing…';notice(e.message);$('sync').disabled=true;
  }
  finally{busy=false;$('scenario').disabled=false;render();}
}
for(const t of ['watch','held','skip']) $(t).onclick=()=>{
  $(tab).classList.remove('active');tab=t;$(tab).classList.add('active');$('filter').value='';render();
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
