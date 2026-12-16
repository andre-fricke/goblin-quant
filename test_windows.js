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
