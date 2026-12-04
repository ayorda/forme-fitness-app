const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const fixture=require('./qa/day-batch-fixtures.js'),copyFixture=require('./qa/journal-copy-fixtures.js'),sizeFixture=require('./qa/journal-size-fixtures.js');
const key='forme-nutrition-v1',day='2026-12-01',tomorrow='2026-12-02';
function boot(mode,change=()=>{}){
 const document=fixture(mode,copyFixture,sizeFixture);change(document);
 const data={[key]:JSON.stringify(document),'forme-favorites':'{"exercises":["Plank","Handstand_Pushups"],"workouts":["cal-start"],"foods":["rice"]}','forme-current-meal':'[{"id":"rice","grams":"125"}]','forme-saved-meals':'[{"name":"Keep lunch","tag":"lunch","items":[{"id":"rice","grams":"125"}]}]'},writes=[],nodes={},handlers={};let fail=false;
 const storage={getItem:k=>data[k]??null,setItem(k,v){writes.push(k);if(fail&&k===key){fail=false;throw Error('quota');}data[k]=v;},removeItem(k){delete data[k];}};
 const element=()=>({innerHTML:'',textContent:'',style:{},classList:{add(){},remove(){},toggle(){}},addEventListener(){},querySelector(){return element();}});
 const c={window:{addEventListener(){},scrollTo(){}},document:{body:{style:{}},hidden:false,getElementById(id){return nodes[id]||(nodes[id]=element());},addEventListener(t,fn){handlers[t]=fn;}},localStorage:storage,location:{hash:'#nutrition'},setTimeout:()=>0,clearTimeout(){},setInterval(){},clearInterval(){},console};vm.createContext(c);
 for(const f of ['exercise-art.js','data.js','core.js','food-art.js','storage-schema.js','state-normalizer.js','nutrition-journal.js','backup.js','app.js'])vm.runInContext(fs.readFileSync(f,'utf8'),c,{filename:f});
 const select=date=>handlers.change({target:{id:'journal-date',value:date,dataset:{}}});select(day);writes.length=0;
 return {mode,data,writes,nodes,select,failOnce(){fail=true;},click(factor='2'){handlers.click({target:{closest:()=>({dataset:{action:mode.startsWith('copy-')?'journal-copy-next-day':'journal-scale-day',factor}})}});},validate(){const a=JSON.parse(c.window.FORME_BACKUP.exportData(storage));assert.equal(c.window.FORME_BACKUP.validate(a),true);assert.equal(a.data[key],data[key]);}};
}
function complete(f,before,{factor=2,from=day,to=tomorrow}={}){
 const original=JSON.parse(before[key]),after=JSON.parse(f.data[key]);
 if(f.mode.startsWith('copy-')){
  const ids=new Set(original.entries.map(e=>e.id)),added=after.entries.filter(e=>!ids.has(e.id)),source=original.entries.filter(e=>e.date===from).reverse();
  assert.equal(added.length,source.length);assert.equal(new Set(after.entries.map(e=>e.id)).size,after.entries.length);assert.deepEqual(after.entries.filter(e=>ids.has(e.id)),original.entries);
  assert.deepEqual(added.map(({date,name,items})=>({date,name,items})),source.map(({name,items})=>({date:to,name,items})));
 }else{
  const wanted=JSON.parse(before[key]);for(const e of wanted.entries)if(e.date===from)for(const item of e.items){const n=Number(item.grams)*factor;if(n>0&&n<=10000)item.grams=String(n);}
  assert.deepEqual(after,wanted);
 }
 assert.deepEqual(after.goal,original.goal);for(const k of Object.keys(before))if(k!==key)assert.equal(f.data[k],before[k]);f.validate();
}
for(const mode of ['copy-count','copy-size','copy-quota','scale-size','scale-quota'])test(mode+' refuses the entire change and retries completely in one write',()=>{
 const f=boot(mode),before={...f.data};if(mode.endsWith('quota'))f.failOnce();f.click();assert.deepEqual(f.data,before);assert.equal(f.writes.length,mode.endsWith('quota')?1:0);assert.match(f.nodes.toast.textContent,/Неуспешно локално запазване/);
 if(mode.endsWith('quota')){f.writes.length=0;f.click();complete(f,before);assert.equal(f.writes.length,1);}
 else{const corrected=JSON.parse(before[key]);corrected.entries=corrected.entries.filter(e=>e.id!=='free-room');const retry=boot(mode,d=>Object.assign(d,corrected)),prior={...retry.data};retry.click();complete(retry,prior);assert.equal(retry.writes.length,1);if(mode==='copy-count')assert.equal(JSON.parse(retry.data[key]).entries.length,5000);}
});
test('ordinary next-day copy preserves complete meals, order, original IDs, goals and other dates',()=>{const f=boot('copy-quota'),before={...f.data};f.click();complete(f,before);});
test('complete next-day copy accepts exactly5000 records',()=>{const f=boot('copy-count',d=>{d.entries=d.entries.filter(e=>e.id!=='free-room');}),before={...f.data};f.click();complete(f,before);assert.equal(JSON.parse(f.data[key]).entries.length,5000);});
test('an occupied next day remains protected without writes',()=>{const f=boot('copy-quota',d=>d.entries.push({id:'target-existing',date:tomorrow,name:'Keep target',items:[{id:'rice',grams:'99'}]})),before={...f.data};f.click();assert.deepEqual(f.data,before);assert.deepEqual(f.writes,[]);assert.match(f.nodes.toast.textContent,/Следващият ден вече/);});
test('single-meal next-day copy keeps existing behavior',()=>{const f=boot('copy-quota',d=>{d.entries=d.entries.filter(e=>e.id!=='copy-lunch');}),before={...f.data};f.click();complete(f,before);});
test('next-day copy keeps year-boundary calendar arithmetic',()=>{const f=boot('copy-quota',d=>{for(const e of d.entries)if(e.date===day)e.date='2026-12-31';}),before={...f.data};f.select('2026-12-31');f.click();complete(f,before,{from:'2026-12-31',to:'2027-01-01'});});
test('whole-day double keeps IDs, names, order, other dates and valid JSON',()=>{const f=boot('scale-quota'),before={...f.data};f.click();complete(f,before);});
test('whole-day half retains existing fractional gram behavior',()=>{const f=boot('scale-quota'),before={...f.data};f.click('0.5');complete(f,before,{factor:0.5});});
test('scaling retains the existing core per-row10000g policy',()=>{const f=boot('scale-quota',d=>{d.entries.find(e=>e.id==='copy-breakfast').items=[{id:'rice',grams:'5000'},{id:'rice',grams:'10000'}];}),before={...f.data};f.click();complete(f,before);});
test('invalid factors and a single-meal day retain their no-op behavior',()=>{const f=boot('scale-quota'),before={...f.data};for(const factor of ['0','-1','NaN','Infinity'])f.click(factor);assert.deepEqual(f.data,before);assert.deepEqual(f.writes,[]);const one=boot('scale-quota',d=>{d.entries=d.entries.filter(e=>e.id!=='copy-lunch');}),prior={...one.data};one.click();assert.deepEqual(one.data,prior);assert.deepEqual(one.writes,[]);});
