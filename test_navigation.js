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

test('Weekly results keep unknown values and both cohorts visible',()=>{
  const texts=[];
  function element(){return {dataset:{},replaceChildren(){texts.length=0;},append(el){texts.push(el.textContent);}};}
  const box=element();
  const context={document:{createElement:element,getElementById:()=>box}};
  const src=read('app.js');
  vm.runInNewContext(src.slice(0,src.indexOf('const strategies='))+src.slice(src.indexOf('function showValidation(')),context);
  const a={capped:null,exits:{24:[1,3],48:[1,2],72:[0,1]}};
  const week={start:123,hours:168,missing:1,accounts:{'adaptive-v2':a,'adaptive-v3':a}};
  context.showValidation({start:123,hours:336,weeks:[week,week],verdict:'Provisional'});
  assert.ok(texts.includes('n/a'));
  assert.equal(texts.filter(v=>v==='Adaptive V3').length,2);
  assert.ok(texts.includes('0 / 1'));
});
