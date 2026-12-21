'use strict';
let catalog=[], requestId=0, focusItem, replayMode, redraw;
const output=$('output'), lab=$('lab'), statusLine=$('labstatus');
async function readLab(path,post=false){
  const res=await fetch('/lab/'+path,post?{method:'POST',headers:{'X-GQ':'paper'}}:{});
  const data=await res.json();
  if(!res.ok)throw Error(data);
  return data;
}
function resetLab(message){
  ++requestId; redraw=null; output.replaceChildren(); statusLine.textContent=message;
}
function matches(item){
  const query=$('query').value.toLowerCase().trim();
  const select=$('matches'); select.replaceChildren();
  const results=catalog.filter(([id,name])=>!query||String(id).includes(query)||(name||'').toLowerCase().includes(query));
  const exact=results.find(([id])=>id===item||String(id)===query);
  for(const [id,name] of (exact?[exact,...results.filter(d=>d!==exact)]:results).slice(0,100)){
    add(select,'option',(name||'Unknown')+' #'+id).value=id;
  }
  loadItem();
}
async function openLab(replay,item=null,qty=1,target=null){
  replayMode=replay; focusItem={item,target};
  $('labtitle').textContent=replay?(item?'Item backtest · #'+item:'Market backtest'):'Market analysis';
  for(const id of ['lookup','units','enrich','itemReplay'])$(id).hidden=replay;
  for(const id of ['threshold','run','expiry'])$(id).hidden=!replay;
  $('quantity').value=qty; $('query').value='';
  $('historical').hidden=!replay||!!item;
  $('vendor').checked=!item;
  $('expiry').hidden=!replay||!item;
  updateVisits();
  resetLab(replay?(item?'Reconstruct one selected commodity from cached hourly API data. Selection bias applies.':'Replay the archived market as received. Each strategy starts with 100g.'):'Loading API and archived prices…');
  if(!lab.open)lab.showModal();
  if(replay)return;
  const token=requestId;
  try{
    catalog=await readLab('items');
    if(token===requestId)matches(item);
  }catch(e){if(token===requestId)resetLab(e.message);}
}
function metric(parent,label,value,detail){
  const box=add(parent,'div',label);add(box,'strong',value);add(box,'small',detail);
}
function priceChart(points, labels){
  const canvas=add(output,'canvas','','labchart');
  canvas.tabIndex=0;canvas.setAttribute('aria-label','Ask price history. Use left and right arrows to inspect snapshots.');
  const hint=add(output,'div','','chartread');
  const prices=points.map(p=>p[1]).filter(Boolean);
  const low=Math.min(...prices), high=Math.max(...prices);
  const start=points[0][0], end=points.at(-1)[0];
  let index=points.length-1;
  redraw=()=>{
    const w=canvas.clientWidth,h=canvas.clientHeight,r=window.devicePixelRatio||1;
    canvas.width=w*r;canvas.height=h*r;
    const ctx=canvas.getContext('2d');ctx.scale(r,r);
    const x=t=>10+(w-20)*(t-start)/Math.max(end-start,1);
    const y=p=>low===high?h/2:22+(h-62)*(high-p)/(high-low);
    ctx.font='12px sans-serif';ctx.fillStyle='#a1b1b5';
    ctx.fillText(time(start),10,h-8);ctx.fillText(time(end),w-98,h-8);
    ctx.strokeStyle='#293638';
    for(let i=0;i<5;i++){const a=22+i*(h-62)/4;ctx.beginPath();ctx.moveTo(10,a);ctx.lineTo(w-10,a);ctx.stroke();}
    ctx.fillText('High '+gold(high),10,13);ctx.fillText('Low '+gold(low),10,h-24);
    ctx.strokeStyle=ctx.fillStyle='#73deae';ctx.lineWidth=2;
    let last;
    for(const [t,p] of points){
      if(!p){last=null;continue;}
      if(last&&t-last[0]<5400000){
        ctx.beginPath();ctx.moveTo(x(last[0]),y(last[1]));ctx.lineTo(x(t),y(p));ctx.stroke();
      }
      ctx.beginPath();ctx.arc(x(t),y(p),1.6,0,Math.PI*2);ctx.fill();last=[t,p];
    }
    const [t,p,v]=points[index];
    ctx.strokeStyle=ctx.fillStyle='#ffcc74';ctx.beginPath();ctx.moveTo(x(t),17);ctx.lineTo(x(t),h-36);ctx.stroke();
    if(p){ctx.beginPath();ctx.arc(x(t),y(p),5,0,Math.PI*2);ctx.fill();}
    hint.textContent=time(t)+' · '+labels[index]+' · Ask '+gold(p)+' · Estimated sales '+(v??'n/a')+' / h';
  };
  canvas.onpointermove=canvas.onpointerdown=e=>{
    const t=start+(end-start)*(e.clientX-canvas.getBoundingClientRect().left-10)/(canvas.clientWidth-20);
    index=points.reduce((best,p,i)=>Math.abs(p[0]-t)<Math.abs(points[best][0]-t)?i:best,0);redraw();
  };
  canvas.onkeydown=e=>{
    if(!['ArrowLeft','ArrowRight'].includes(e.key))return;
    e.preventDefault();index=Math.min(points.length-1,Math.max(0,index+(e.key==='ArrowRight'?1:-1)));redraw();
  };
  redraw();
}
function timingText(rows,key){
  const eligible=rows.filter(d=>d[key]!=null);
  if(eligible.length<2)return 'Need ≥ 3 days for each of two hours';
  const sorted=eligible.sort((a,b)=>a[key]-b[key]);
  if(sorted[0][key]===sorted.at(-1)[key])return 'No price difference observed';
  const d=key==='buy'?sorted[0]:sorted.at(-1);
  const ties=sorted.filter(x=>x[key]===d[key]).length;
  return String(d.hour).padStart(2,'0')+':00 · '+gold(d[key])+' · '+(key==='buy'?d.days:d.active)+' days'+(ties>1?' · '+ties+' tied hours':'');
}
// Disjoint, completely observed windows, aligned to the latest observation.
function windowExits(points,evidence,target,quantity,hours){
  const slots=new Map();
  if(!target||!points.length)return null;
  for(const [i,[t,ask,volume]] of points.entries()){
    if(!ask||volume==null)continue;
    const [sure,high]=evidence[i];
    const flow=sure==null?volume:Math.floor((volume+Math.min(volume,sure))/2);
    slots.set(Math.floor(t/3600000),ask>=target&&(high==null||high>=target)?Math.floor(flow/10):0);
  }
  const end=Math.floor(points.at(-1)[0]/3600000),first=Math.floor(points[0][0]/3600000);
  let total=0;
  const exits=[];
  for(let last=end;last-hours+1>=first;last-=hours){
    let filled=0,exit=0,complete=true;
    for(let i=1;i<=hours;i++){
      const n=slots.get(last-hours+i);
      if(n==null){complete=false;break;}
      filled+=n;
      if(!exit&&filled>=quantity)exit=i;
    }
    if(complete){total++;if(exit)exits.push(exit);}
  }
  exits.sort((a,b)=>a-b);
  return {total,hits:exits.length,median:total?exits[Math.ceil(total/2)-1]:null};
}
async function loadItem(){
  const item=Number($('matches').value);
  if(!item){resetLab('No matching items in local history.');return;}
  resetLab('Reading snapshots…');
  const token=requestId;
  try{
    const data=await readLab('item/'+item+'/'+$('range').value);
    if(token!==requestId)return;
    const {points,spread,median,timing,labels,calendar,splitHours,sure,inferred,patterns}=data;
    if(!median){resetLab('No asks observed during this period.');return;}
    const ask=points.at(-1)[1],target=item===focusItem.item&&focusItem.target||ask;
    const known=points.filter(p=>p[1]&&p[2]!=null);
    const fills=points.reduce((n,[t,p,v],i)=>{
      const [certain,high]=data.evidence[i];
      const flow=certain==null?v:Math.floor((v+Math.min(v,certain))/2);
      return n+(p&&p>=target&&(high==null||high>=target)?Math.floor(flow/10):0);
    },0);
    const rate=known.length>=6&&target?fills/known.length:null;
    statusLine.textContent=data.coverage+'/'+$('range').value+' hours with asks · '+data.sources['overview slot']+' overview slots · '+data.sources['item API']+' API detail · '+known.length+' with price and sales · Last '+time(points.at(-1)[0]);
    const cards=add(output,'section','','stats');
    metric(cards,'Latest ask',gold(ask),'Median '+gold(median));
    metric(cards,'Price risk',spread==null?'Unknown':spread>30?'High':spread>=15?'Medium':'Low',spread==null?'Need 6 prices':'IQR / median '+spread+'%');
    metric(cards,'Liquidity',rate==null?'Unknown':rate.toFixed(2)+'/h','At target '+gold(target));
    const eta=add(cards,'div','Estimated sell time'),duration=add(eta,'strong','');
    add(eta,'small','At observed fill rate');
    const chances=add(output,'div','','quality');
    $('quantity').oninput=()=>{
      const q=Number($('quantity').value);
      chances.textContent=!q||!$('quantity').validity.valid||!target?'':'Historical full exits · '+[24,48,72].map(h=>{
        const w=windowExits(points,data.evidence,target,q,h);
        return h+'h '+(w.total<3?'need 3 complete windows':Math.round(100*w.hits/w.total)+'% ('+w.hits+'/'+w.total+')'+
          (w.median?' · median '+w.median+'h':''));
      }).join(' / ');
      duration.textContent=!q||!$('quantity').validity.valid?'Invalid qty':rate==null?'Unknown':rate?Math.ceil(q/rate)+'h':'No fills';
    };
    $('quantity').oninput();
    priceChart(points,labels);
    const history=add(output,'section','','stats');
    metric(history,'Daily close median',gold(data.dailyMedian),data.daily+' completed UTC days · up to 1 year');
    metric(history,'Weekday / weekend',gold(calendar.weekday)+' / '+gold(calendar.weekend),'Median ask · Berlin time');
    metric(history,'Provider-confirmed',splitHours?sure+' units':'Unknown',splitHours?inferred+' additional inferred · '+splitHours+' comparable hours':'No split in overview');
    const typical=patterns.sort((a,b)=>a.median-b.median)[0];
    metric(history,'Lowest recurring ask',typical?gold(typical.median):'Unknown',typical?['Mon','Tue','Wed','Thu','Fri','Sat','Sun'][typical.day]+' '+typical.hour+':00 Berlin · '+typical.samples+' weeks':'Need 3 matching weeks');
    const timingBox=add(output,'section','','timing');
    for(const [key,label] of [['buy','Lowest median ask'],['sell','Highest median ask with sales']]){
      const cell=add(timingBox,'div',label);add(cell,'strong',timingText(timing,key));
    }
    add(output,'small','Local hours · Asking prices are not confirmed sales. Estimated fills use 10% of volume at qualifying asks, with half weight for inferred sales when split. Known trade highs below target block fills. Historical exits use separate complete windows at a fixed target. Estimates assume unchanged conditions.');
  }catch(e){if(token===requestId)resetLab(e.message);}
}
function updateVisits(){
  $('visits').hidden=!replayMode||!$('vendor').checked;
  $('firstVisit').hidden=Number($('cadence').value)<2;
  $('middleVisit').hidden=$('cadence').value!=='3';
  $('lastVisit').hidden=$('cadence').value==='0';
}
async function replayHistory(){
  if(!$('roi').reportValidity()||!$('roi').value)return;
  const vendor=$('vendor').checked;
  if(!vendor&&(!$('deposit').reportValidity()||!$('deposit').value))return;
  const inputs=vendor?[[],['evening'],['morning','evening'],['morning','midday','evening']][Number($('cadence').value)]:[];
  if(inputs.some(id=>!$(id).reportValidity()))return;
  const hours=inputs.map(id=>Number($(id).value));
  if(hours.some((h,i)=>i>0&&hours[i-1]>=h))return resetLab('Enter distinct hours in ascending order.');
  resetLab('Replaying archived observations… Longer periods may take a minute.');
  const token=requestId;
  $('run').disabled=true;
  try{
    const d=await readLab((vendor?'portfolio/':'replay/')+$('range').value+'/'+$('roi').value+'/'+(focusItem.item||0)+'/'+(vendor?0:$('deposit').value)+hours.map(h=>'/'+h).join(''),true);
    if(token!==requestId)return;
    statusLine.textContent=(d.item?'Selected item #'+d.item+' · Reconstructed · ':'Market as received · ')+time(d.start)+' → '+time(d.end)+' · '+d.count+' snapshots · '+d.missing+' missing hours · '+d.excluded+' excluded · Min ROI '+d.roi+'%';
    if(hours.length){
      statusLine.textContent+=' · '+visitHours(d.schedule.hours)+' Berlin · '+d.schedule.visits+' visits · '+d.schedule.missed+' missed';
      add(output,'small',d.schedule.visits?'Buy and list during visits only. Active auctions can sell offline. Expired stock waits for the next visit.':'No fresh quotes at scheduled visits. Unchanged balances are not evidence of performance.');
    }
    const cards=add(output,'section','','compare');
    for(const [key,label] of strategies){
      const a=d.accounts[key],card=add(cards,'div','');
      add(card,'strong',label);add(card,'span',gold(a.capped));
      add(card,'small','Capped equity · At ask '+gold(a.equity));
      add(card,'small','Realized '+gold(a.realized)+' · Open '+gold(a.unrealized));
      add(card,'small','Invested '+gold(a.tied)+' · Cash '+gold(a.cash));
      if(hours.length)add(card,'small',a.lots+' buys · '+a.reposts+' reposts');
      if(d.vendor)add(card,'small','Deposits · '+gold(a.locked)+' locked / '+gold(a.lost)+' lost');
      showCohorts(card,a.cohorts);
      add(card,'small',a.sold+' / '+a.bought+' units sold · '+a.slow+' slow lots');
    }
    const canvas=add(output,'canvas','','labchart');
    redraw=()=>chart(d.curve,canvas);redraw();
    add(output,'small','Estimated equity · 100g each, 20g reserve, 5% fee. '+(d.vendor?'Historical vendor deposits per 24h listing. Unknown vendor values excluded.':'Flat loss '+d.deposit+'c per unsold unit per full 24h while listed.')+' When detail is known, inferred volume has half weight and trades below target alone cannot trigger a conservative fill. Chart and open P&L use asks after fees. Cards cap asks at target. Slow lots have stock left after 24h. ¹ Optimistic assumes full sales at target. Prior prices can inform Adaptive. No changes to saved portfolios. Audit '+d.audit.slice(0,12));
  }catch(e){if(token===requestId)resetLab(e.message);}
  finally{$('run').disabled=false;}
}
$('analyze').onclick=()=>openLab(false);
$('backtest').onclick=()=>openLab(true);
for(const id of ['vendor','cadence','morning','midday','evening'])$(id).onchange=()=>{
  $('expiry').hidden=$('vendor').checked;
  updateVisits();
  resetLab('Run backtest to update results.');
};
$('run').onclick=replayHistory;
$('itemReplay').onclick=()=>{const id=Number($('matches').value); if(id)openLab(true,id);};
$('enrich').onclick=async()=>{
  const id=Number($('matches').value),token=requestId;
  if(!id)return;
  try{
    const msg=await readLab('request/'+id,true);
    if(token===requestId)statusLine.textContent=msg+' Reopen analysis to refresh.';
  }catch(e){if(token===requestId)statusLine.textContent=e.message;}
};
$('deposit').oninput=()=>resetLab('Run backtest to update results.');
$('query').oninput=()=>matches(null);
$('matches').onchange=loadItem;
$('range').onchange=()=>replayMode?resetLab('Run backtest to update results.'):loadItem();
$('roi').oninput=()=>resetLab('Run backtest to update results.');
$('dismiss').onclick=()=>lab.close();
lab.onclose=()=>resetLab('');
window.addEventListener('resize',()=>{if(lab.open&&redraw)redraw();});
