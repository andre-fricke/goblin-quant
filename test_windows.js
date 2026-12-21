'use strict';
// Run with node --test test_windows.js. Exercise the exact function served by the dashboard.
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const context={window:{addEventListener(){}}, $:()=>({})};
vm.runInNewContext(fs.readFileSync(__dirname+'/ui/lab.js','utf8'),context);

test('Separate complete windows, weighted sales, no fills above trade high',()=>{
  const points=Array.from({length:72},(_,i)=>[i*3600000,2000,20]);
  const evidence=points.map(()=>[0,2000]);
  const run=()=>context.windowExits(points,evidence,2000,24,24);
  assert.equal(run().median,24);
  assert.equal(run().hits,3);
  evidence[0][1]=1000;
  assert.equal(run().hits,2);
  points[25][2]=null;
  assert.equal(run().total,2);
  points[49][1]=1500;
  assert.equal(run().hits,0);
  assert.equal(run().median,undefined);
  assert.equal(context.windowExits(points,evidence,null,24,24),null);
});

test('Missing hour invalidates the block even if enough units sold',()=>{
  const points=Array.from({length:48},(_,i)=>[i*3600000,500,40]);
  points.splice(20,1);
  const w=context.windowExits(points,points.map(()=>[null,null]),500,5,24);
  assert.equal(w.total,1);
  assert.equal(w.median,2);
});

test('AH visit controls select the historical market route and isolate item tests',async()=>{
  const elements={};
  const get=id=>elements[id]??={value:'',replaceChildren(){},reportValidity(){return true;},open:true};
  let url;
  const env={window:{addEventListener(){}},$:get,fetch:async path=>{
    url=path;
    return {ok:false,json:async()=>'No market history yet.'};
  }};
  vm.runInNewContext(fs.readFileSync(__dirname+'/ui/lab.js','utf8'),env);
  get('cadence').value='2';get('morning').value='9';get('evening').value='20';
  get('range').value='168';get('roi').value='20';get('deposit').value='0';
  await env.openLab(true);
  assert.equal(get('visits').hidden,false);
  await env.replayHistory();
  assert.equal(url,'/lab/portfolio/168/20/0/0/9/20');
  get('cadence').value='3';get('midday').value='14';get('cadence').onchange();
  assert.equal(get('middleVisit').hidden,false);
  await env.replayHistory();
  assert.equal(url,'/lab/portfolio/168/20/0/0/9/14/20');
  get('cadence').value='1';get('cadence').onchange();
  assert.equal(get('middleVisit').hidden,true);
  assert.equal(get('firstVisit').hidden,true);
  await env.replayHistory();
  assert.equal(url,'/lab/portfolio/168/20/0/0/20');
  await env.openLab(true,123);
  assert.equal(get('visits').hidden,true);
  await env.replayHistory();
  assert.equal(url,'/lab/replay/168/20/123/0');
});
