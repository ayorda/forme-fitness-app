const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const fixture=require('./qa/journal-copy-fixtures.js');
const sizeFixture=require('./qa/journal-size-fixtures.js');
const key='forme-nutrition-v1',day='2026-12-02',previous='2026-12-01';
function boot(mode,change=()=>{}){
 const document=fixture(mode,sizeFixture);change(document);
 const data={[key]:JSON.stringify(document),'forme-favorites':'{"exercises":["Plank","Handstand_Pushups"],"workouts":["cal-start"],"foods":["rice"]}','forme-current-meal':'[{"id":"rice","grams":"125"}]'},writes=[],nodes={},handlers={};let fail=false;
 const storage={getItem:k=>data[k]??null,setItem(k,v){writes.push(k);if(fail&&k===key){fail=false;throw Error('quota');}data[k]=v;},removeItem(k){delete data[k];}};
 const element=()=>({innerHTML:'',textContent:'',style:{},classList:{add(){},remove(){},toggle(){}},addEventListener(){},querySelector(){return element();}});
 const c={window:{addEventListener(){},scrollTo(){}},document:{body:{style:{}},hidden:false,getElementById(id){return nodes[id]||(nodes[id]=element());},addEventListener(type,fn){handlers[type]=fn;}},localStorage:storage,location:{hash:'#nutrition'},setTimeout:()=>0,clearTimeout(){},setInterval(){},clearInterval(){},console};vm.createContext(c);
 for(const f of ['exercise-art.js','data.js','core.js','food-art.js','storage-schema.js','state-normalizer.js','nutrition-journal.js','backup.js','app.js'])vm.runInContext(fs.readFileSync(f,'utf8'),c,{filename:f});
 const select=date=>handlers.change({target:{id:'journal-date',value:date,dataset:{}}});select(day);writes.length=0;
 return {data,writes,nodes,c,document,storage,select,failOnce(){fail=true;},click(){handlers.click({target:{closest:()=>({dataset:{action:'journal-copy-prev'}})}});}};
}
function complete(f,before){
 const original=JSON.parse(before[key]),after=JSON.parse(f.data[key]),old=new Set(original.entries.map(e=>e.id)),added=after.entries.filter(e=>!old.has(e.id));
 assert.equal(added.length,2);assert.equal(new Set(after.entries.map(e=>e.id)).size,after.entries.length);
 assert.deepEqual(after.entries.filter(e=>old.has(e.id)),original.entries);assert.deepEqual(after.goal,original.goal);
 assert.deepEqual(added.map(({date,name,items})=>({date,name,items})),original.entries.filter(e=>e.date===previous).reverse().map(({name,items})=>({date:day,name,items})));
 for(const k of Object.keys(before))if(k!==key)assert.equal(f.data[k],before[k]);
 const archive=JSON.parse(f.c.window.FORME_BACKUP.exportData(f.storage));assert.equal(f.c.window.FORME_BACKUP.validate(archive),true);assert.equal(archive.data[key],f.data[key]);
}
for(const mode of ['count','size','quota'])test('previous-day copy refuses the complete '+mode+' failure and retries all meals once',()=>{
 const f=boot(mode),before={...f.data};if(mode==='quota')f.failOnce();f.click();
 assert.deepEqual(f.data,before);assert.equal(f.writes.length,mode==='quota'?1:0);assert.match(f.nodes.toast.textContent,/Неуспешно локално запазване/);
 if(mode!=='quota'){
  const api=f.c.window.FORME_NUTRITION_JOURNAL.create(f.storage,f.c.window.FORME_DATA.foods,f.c.window.FORME_CORE);assert.equal(api.remove('free-room'),true);
  // Reload the app so the retry uses the corrected persisted document.
  const value=JSON.parse(f.data[key]);const retry=boot('quota',d=>Object.assign(d,value)),prior={...retry.data};retry.click();complete(retry,prior);assert.equal(retry.writes.length,1);
  if(mode==='count')assert.equal(JSON.parse(retry.data[key]).entries.length,5000);
 }else{f.writes.length=0;f.click();complete(f,before);assert.equal(f.writes.length,1);}
});
test('ordinary copy preserves names, all products, source ordering, goals, other dates and valid JSON',()=>{const f=boot('quota'),before={...f.data};f.click();complete(f,before);});
test('a complete copy reaches the existing exact5000 boundary',()=>{const f=boot('count',d=>{d.entries=d.entries.filter(e=>e.id!=='free-room');}),before={...f.data};f.click();complete(f,before);assert.equal(JSON.parse(f.data[key]).entries.length,5000);});
test('rejected cleared date keeps the selected day for a whole copy',()=>{const f=boot('quota'),before={...f.data};f.select('');assert.deepEqual(f.data,before);assert.deepEqual(f.writes,[]);f.click();complete(f,before);});
test('an empty source day is a no-op',()=>{const f=boot('quota'),before={...f.data};f.select('2026-12-04');f.writes.length=0;f.click();assert.deepEqual(f.data,before);assert.deepEqual(f.writes,[]);});
test('existing handler append semantics keep a target record when invoked again',()=>{const f=boot('quota');f.click();const before={...f.data};f.click();complete(f,before);});
