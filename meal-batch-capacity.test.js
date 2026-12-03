const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const day='2026-12-01',flows=['append-saved-meal','journal-append-meal','favorites-to-meal','journal-load-day-meal','journal-save-day-meal'];
const rice=n=>Array.from({length:n},()=>({id:'rice',grams:'10000'}));
function fixture(flow,fit=false){
 const favorite=flow==='favorites-to-meal',dayFlow=flow.includes('day-meal');
 const plate=dayFlow?[{id:'rice',grams:'100'}]:[...rice((favorite?98:99)-(fit?1:0)),{id:'oats',grams:'50'}];
 const base=[...rice(99-(fit?1:0)),{id:'oats',grams:'50'}],extra=[{id:'oats',grams:'20'},{id:'chicken',grams:'100'}];
 const data={'forme-current-meal':JSON.stringify(plate),'forme-saved-meals':JSON.stringify([{name:'Batch',tag:'lunch',items:extra}]),'forme-favorites':JSON.stringify({exercises:['Plank'],workouts:['cal-start'],foods:['apple','chicken']}),'forme-nutrition-v1':JSON.stringify({version:1,goal:{kcal:2200,protein:130},entries:[{id:'batch-base',date:day,name:'Base',items:base},{id:'batch-extra',date:day,name:'Extra',items:extra}]})},writes=[];
 const storage={getItem:k=>data[k]??null,setItem(k,v){writes.push(k);data[k]=v;},removeItem(k){delete data[k];}};
 const handlers={},nodes={},element=()=>({innerHTML:'',textContent:'',style:{},classList:{add(){},remove(){},toggle(){}},addEventListener(){},querySelector(){return element();}});
 const c={window:{addEventListener(){},scrollTo(){}},document:{body:{style:{}},hidden:false,getElementById(id){return nodes[id]||(nodes[id]=element());},addEventListener(t,fn){handlers[t]=fn;}},localStorage:storage,location:{hash:'#nutrition'},setTimeout:()=>0,clearTimeout(){},setInterval(){},clearInterval(){},console};vm.createContext(c);
 for(const f of ['exercise-art.js','data.js','core.js','food-art.js','storage-schema.js','state-normalizer.js','nutrition-journal.js','backup.js','app.js'])vm.runInContext(fs.readFileSync(f,'utf8'),c,{filename:f});
 const click=action=>handlers.click({target:{closest:()=>({dataset:{action,index:'0',id:'batch-extra'}})}});
 handlers.change({target:{id:'journal-date',value:day,dataset:{}}});writes.length=0;
 return {data,writes,storage,nodes,c,click,plate,base,extra};
}
const totals=items=>items.reduce((out,x)=>(out[x.id]=(out[x.id]||0)+Number(x.grams),out),{});
for(const flow of flows){
 test(flow+' refuses the entire overflowing batch without writes, partial quantities or a success toast',()=>{
  const f=fixture(flow),before=JSON.stringify(f.data);f.click(flow);
  assert.equal(JSON.stringify(f.data),before);assert.deepEqual(f.writes,[]);assert.match(f.nodes.toast.textContent,/Неуспешно локално запазване/);
 });
 test(flow+' accepts exactly100 complete products and preserves unrelated data and valid JSON',()=>{
  const f=fixture(flow,true),before={...f.data};f.click(flow);
  const items=flow==='journal-save-day-meal'?JSON.parse(f.data['forme-saved-meals']).at(-1).items:JSON.parse(f.data['forme-current-meal']);
  assert.equal(items.length,100);
  assert.deepEqual(totals(items),flow==='favorites-to-meal'?{rice:970000,oats:50,apple:100,chicken:100}:{rice:980000,oats:70,chicken:100});
  for(const key of ['forme-favorites','forme-nutrition-v1'])assert.equal(f.data[key],before[key]);
  if(flow==='journal-save-day-meal')assert.equal(f.data['forme-current-meal'],before['forme-current-meal']);
  else assert.equal(f.data['forme-saved-meals'],before['forme-saved-meals']);
  const archive=JSON.parse(f.c.window.FORME_BACKUP.exportData(f.storage));assert.equal(f.c.window.FORME_BACKUP.validate(archive),true);
  assert.equal(archive.data[flow==='journal-save-day-meal'?'forme-saved-meals':'forme-current-meal'],f.data[flow==='journal-save-day-meal'?'forme-saved-meals':'forme-current-meal']);
 });
}
test('a saved meal cannot accept item101 before envelope or mirror writes',()=>{
 const f=fixture('append-saved-meal'),api=f.c.window.FORME_STORAGE_SCHEMA.create(f.storage),before=JSON.stringify(f.data);f.writes.length=0;
 assert.equal(api.save('saved-meals',[{name:'Overflow',items:Array.from({length:101},()=>({id:'rice',grams:'100'}))}]),false);
 assert.deepEqual(f.writes,[]);assert.equal(JSON.stringify(f.data),before);
});
test('saved meals retain existing exact200/100 limits, editing and mirror quota rollback',()=>{
 const f=fixture('append-saved-meal'),api=f.c.window.FORME_STORAGE_SCHEMA.create(f.storage),full=Array.from({length:200},(_,i)=>({name:'Meal '+i,items:Array.from({length:100},()=>({id:'rice',grams:'100'}))}));
 assert.equal(api.save('saved-meals',full),true);full[0].name='Edited';assert.equal(api.save('saved-meals',full),true);
 const before=JSON.stringify(f.data),set=f.storage.setItem;let fail=true;f.storage.setItem=(k,v)=>{if(k==='forme-saved-meals'&&fail){fail=false;throw Error('quota');}set(k,v);};
 assert.equal(api.save('saved-meals',full.slice(1)),false);assert.equal(JSON.stringify(f.data),before);assert.equal(api.load('saved-meals',[]).length,200);
});
