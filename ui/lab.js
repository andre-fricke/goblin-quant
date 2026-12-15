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
  $('labtitle').textContent=replay?'Backtest strategies':'Market analysis';
  for(const id of ['lookup','units'])$(id).hidden=replay;
  for(const id of ['threshold','run'])$(id).hidden=!replay;
  $('quantity').value=qty; $('query').value='';
  resetLab(replay?'Replay saved snapshots with 100g per strategy. Your portfolios stay unchanged.':'Loading local prices…');
  lab.showModal();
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
function priceChart(points){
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
    hint.textContent=time(t)+' · Ask '+gold(p)+' · Estimated sales '+(v??'n/a')+' / h';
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
async function loadItem(){
  const item=Number($('matches').value);
  if(!item){resetLab('No matching items in local history.');return;}
  resetLab('Reading snapshots…');
  const token=requestId;
  try{
    const {points,spread,median,timing}=await readLab('item/'+item+'/'+$('range').value);
    if(token!==requestId)return;
    if(!median){resetLab('No asks observed during this period.');return;}
    const ask=points.at(-1)[1],target=item===focusItem.item&&focusItem.target||ask;
    const known=points.filter(p=>p[1]&&p[2]!=null);
    const fills=known.reduce((n,[t,p,v])=>n+(p>=target?Math.floor(v/10):0),0);
    const rate=known.length>=6&&target?fills/known.length:null;
    statusLine.textContent=points.length+' snapshots · '+known.length+' with price and sales · Last '+time(points.at(-1)[0]);
    const cards=add(output,'section','','stats');
    metric(cards,'Latest ask',gold(ask),'Median '+gold(median));
    metric(cards,'Price risk',spread==null?'Unknown':spread>30?'High':spread>=15?'Medium':'Low',spread==null?'Need 6 prices':'IQR / median '+spread+'%');
    metric(cards,'Liquidity',rate==null?'Unknown':rate.toFixed(2)+'/h','At target '+gold(target));
    const eta=add(cards,'div','Estimated sell time'),duration=add(eta,'strong','');
    add(eta,'small','At observed fill rate');
    $('quantity').oninput=()=>{
      const q=Number($('quantity').value);
      duration.textContent=!q||!$('quantity').validity.valid?'Invalid qty':rate==null?'Unknown':rate?Math.ceil(q/rate)+'h':'No fills';
    };
    $('quantity').oninput();
    priceChart(points);
    const timingBox=add(output,'section','','timing');
    for(const [key,label] of [['buy','Lowest median ask'],['sell','Highest median ask with sales']]){
      const cell=add(timingBox,'div',label);add(cell,'strong',timingText(timing,key));
    }
    add(output,'small','Local hours · Asking prices are not confirmed sales. Estimated fills use 10% of hourly volume, rounded down, when ask ≥ target. Missing observations are excluded. Estimates assume unchanged conditions.');
  }catch(e){if(token===requestId)resetLab(e.message);}
}
async function replayHistory(){
  if(!$('roi').reportValidity()||!$('roi').value)return;
  resetLab('Replaying local history… Longer periods may take a minute.');
  const token=requestId;
  $('run').disabled=true;
  try{
    const d=await readLab('replay/'+$('range').value+'/'+$('roi').value,true);
    if(token!==requestId)return;
    statusLine.textContent=time(d.start)+' → '+time(d.end)+' · '+d.count+' snapshots · '+d.missing+' missing hours · '+d.excluded+' excluded · Min ROI '+d.roi+'%';
    const cards=add(output,'section','','compare');
    for(const [key,label] of strategies){
      const a=d.accounts[key],card=add(cards,'div','');
      add(card,'strong',label);add(card,'span',gold(a.equity));
      add(card,'small','Realized '+gold(a.realized)+' · Open '+gold(a.unrealized));
      add(card,'small','Invested '+gold(a.tied)+' · Cash '+gold(a.cash));
      add(card,'small',a.sold+' / '+a.bought+' units sold · '+a.slow+' slow lots');
    }
    const canvas=add(output,'canvas','','labchart');
    redraw=()=>chart(d.curve,canvas);redraw();
    add(output,'small','Estimated equity · 100g each, 20g reserve, 5% fee, no lost deposits. Open stock valued at latest asks after fees. Slow lots have stock left after 24h. ¹ Optimistic assumes full sales at target. Prior prices can inform Adaptive. No changes to saved portfolios.');
  }catch(e){if(token===requestId)resetLab(e.message);}
  finally{$('run').disabled=false;}
}
$('analyze').onclick=()=>openLab(false);
$('backtest').onclick=()=>openLab(true);
$('run').onclick=replayHistory;
$('query').oninput=()=>matches(null);
$('matches').onchange=loadItem;
$('range').onchange=()=>replayMode?resetLab('Run backtest to update results.'):loadItem();
$('roi').oninput=()=>resetLab('Run backtest to update results.');
$('dismiss').onclick=()=>lab.close();
lab.onclose=()=>resetLab('');
window.addEventListener('resize',()=>{if(lab.open&&redraw)redraw();});
