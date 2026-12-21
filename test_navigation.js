'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const read=file=>fs.readFileSync(__dirname+'/ui/'+file,'utf8');
test('Trading opens alone and switching views redraws the visible chart without resetting inputs',()=>{
  const html=read('index.html');
  const ids=[...html.matchAll(/ id="([^"]+)"/g)].map(m=>m[1]);
  assert.equal(new Set(ids).size,ids.length);
  const elements=Object.fromEntries(ids.map(id=>[id,{}]));
  const pages=[...html.matchAll(/data-page="(\w+)" aria-pressed="(\w+)"/g)].map(([,page,pressed])=>{
    elements[page].hidden=html.includes('<section id="'+page+'" hidden>');
    return {dataset:{page},pressed,setAttribute(k,v){assert.equal(k,'aria-pressed');this.pressed=v;}};
  });
  assert.equal(pages.length,4);
  function check(name){
    for(const entry of pages){
      const page=entry.dataset.page;
      assert.equal(elements[page].hidden,page!==name);
      assert.equal(entry.pressed,String(page===name));
    }
  }
  check('trading');
  let draws=0;
  const context={window:{addEventListener(){}},document:{getElementById:id=>elements[id],querySelectorAll:()=>pages}};
  const src=read('app.js');
  vm.runInNewContext(src.slice(0,src.indexOf('function render()'))+
    'model={automation:{trial:{history:[]}}};chart=draw;', {...context,draw:()=>draws++});
  elements.filter.value='Dreamfoil';
  for(const entry of pages){entry.onclick();check(entry.dataset.page);}
  pages[0].onclick();
  check('trading');
  assert.equal(elements.filter.value,'Dreamfoil');
  assert.equal(draws,1);
});
