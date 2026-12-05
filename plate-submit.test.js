const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const sizeFixture=require('./qa/journal-size-fixtures.js');
const key='forme-nutrition-v1',day='2026-12-01',name='Тестов обяд · Mittagessen';
function boot({editing=false,count=2,size=null,absent=false,empty=false}={}){
 const entries=Array.from({length:count},(_,i)=>({id:'keep-'+i,date:'2026-11-29',name:'Keep '+i,items:[{id:'rice',grams:'75'}]}));
 if(editing)entries[count-1]={id:'edit-target',date:day,name:'Original meal',items:[{id:'rice',grams:'100'},{id:'chicken',grams:'150'}]};
 const journal=size?sizeFixture('nutrition',size):{version:1,goal:{kcal:2200,protein:130},entries};
 const data={'forme-current-meal':JSON.stringify(empty?[]:[{id:'rice',grams:'125'},{id:'chicken',grams:'175'}]),'forme-favorites':'{"exercises":["Plank","Handstand_Pushups"],"workouts":["cal-start"],"foods":["rice"]}','forme-saved-meals':'[{"name":"Keep lunch","tag":"lunch","items":[{"id":"rice","grams":"125"}]}]'},writes=[],removes=[],nodes={},handlers={};
 if(!absent)data[key]=JSON.stringify(journal,null,1);
 let fault=null,persistent=false;
 const storage={getItem:k=>data[k]??null,setItem(k,v){writes.push(k);if(fault===k){if(!persistent)fault=null;throw Error('quota');}data[k]=v;},removeItem(k){removes.push(k);delete data[k];}};
 const element=()=>({innerHTML:'',textContent:'',style:{},classList:{add(){},remove(){},toggle(){}},addEventListener(){},querySelector(){return element();}});
 const c={window:{addEventListener(){},scrollTo(){}},document:{body:{style:{}},hidden:false,getElementById(id){return nodes[id]||(nodes[id]=element());},addEventListener(t,fn){handlers[t]=fn;}},localStorage:storage,location:{hash:'#nutrition'},setTimeout:()=>0,clearTimeout(){},setInterval(){},clearInterval(){},console};vm.createContext(c);
 for(const f of ['exercise-art.js','data.js','core.js','food-art.js','storage-schema.js','state-normalizer.js','nutrition-journal.js','backup.js','app.js'])vm.runInContext(fs.readFileSync(f,'utf8'),c,{filename:f});
 const click=(action,dataset={})=>handlers.click({target:{closest:()=>({dataset:{action,...dataset}})}});
 const input=(id,value,dataset={})=>handlers.input({target:{id,value,dataset,classList:{toggle(){}}}});
 if(editing)click('journal-edit',{id:'edit-target'});
 input('meal-name',name);input('meal-date',day);click('food-tab',{tab:'meal'});writes.length=0;removes.length=0;
 return {data,writes,removes,nodes,click,input,fail(k,always=false){fault=k;persistent=always;},clearFault(){fault=null;persistent=false;},submit(){click('save-plate');},validate(){const a=JSON.parse(c.window.FORME_BACKUP.exportData(storage));assert.equal(c.window.FORME_BACKUP.validate(a),true);assert.equal(a.data[key],data[key]);}};
}
function retained(f,before){
 assert.deepEqual(f.data,before);f.click('food-tab',{tab:'saved'});f.click('food-tab',{tab:'meal'});
 assert.equal((f.nodes.app.innerHTML.match(/data-action="meal-grams"/g)||[]).length,2);assert.equal(f.nodes['meal-name'].value,name);assert.equal(f.nodes['meal-date'].value,day);
}
function completed(f,before,editing=false){
 const old=before[key]?JSON.parse(before[key]):{version:1,goal:{kcal:2000,protein:100},entries:[]},after=JSON.parse(f.data[key]),plate=JSON.parse(before['forme-current-meal']);
 assert.deepEqual(after.goal,old.goal);assert.equal(f.data['forme-current-meal'],'[]');assert.equal(JSON.parse(f.data['forme-user-v1']).records['current-meal'],'[]');
 if(editing){const expected=structuredClone(old);Object.assign(expected.entries.find(e=>e.id==='edit-target'),{date:day,name,items:plate});assert.deepEqual(after,expected);}
 else {const ids=new Set(old.entries.map(e=>e.id)),added=after.entries.filter(e=>!ids.has(e.id));assert.equal(added.length,1);assert.deepEqual(after.entries.filter(e=>ids.has(e.id)),old.entries);assert.deepEqual(added.map(({date,name,items})=>({date,name,items})),[{date:day,name,items:plate}]);assert.equal(new Set(after.entries.map(e=>e.id)).size,after.entries.length);}
 for(const k of Object.keys(before))if(![key,'forme-current-meal','forme-user-v1'].includes(k))assert.equal(f.data[k],before[k]);
 f.validate();
}
for(const editing of [false,true])for(const failedKey of ['forme-user-v1','forme-current-meal'])test((editing?'edit':'create')+' restores exact journal and plate after '+failedKey+' failure, then retries once',()=>{
 const f=boot({editing}),before={...f.data};f.fail(failedKey);f.submit();retained(f,before);assert.match(f.nodes.toast.textContent,/Неуспешно локално запазване/);f.writes.length=0;f.submit();completed(f,before,editing);assert.equal(f.writes.length,3);
});
test('a failed first plate submission restores an absent journal key',()=>{const f=boot({absent:true}),before={...f.data};f.fail('forme-user-v1');f.submit();retained(f,before);assert.ok(!Object.hasOwn(f.data,key));assert.ok(f.removes.includes(key));f.submit();completed(f,before);});
for(const [editing,failedKey]of [[false,'forme-user-v1'],[true,'forme-current-meal']])test((editing?'edit':'create')+' retains draft and original records through persistent clear failure',()=>{const f=boot({editing}),before={...f.data};f.fail(failedKey,true);for(let n=0;n<3;n++){f.submit();retained(f,before);}f.clearFault();f.submit();completed(f,before,editing);});
test('journal first-write failure keeps draft and never starts clearing the plate',()=>{const f=boot(),before={...f.data};f.fail(key);f.submit();retained(f,before);assert.deepEqual(f.writes,[key]);assert.match(f.nodes.toast.textContent,/Провери датата/);});
test('the existing5000 journal limit refuses a new meal before any write',()=>{const f=boot({count:5000}),before={...f.data};f.submit();retained(f,before);assert.deepEqual(f.writes,[]);});
test('the existing2M limit refuses a growing candidate before clearing the plate',()=>{const f=boot({size:1999950}),before={...f.data};f.submit();retained(f,before);assert.deepEqual(f.writes,[]);});
test('ordinary plate submission saves once and clears both plate representations',()=>{const f=boot(),before={...f.data};f.submit();completed(f,before);assert.deepEqual(f.writes,[key,'forme-user-v1','forme-current-meal']);});
test('ordinary plate edit keeps its target ID, other dates and goals',()=>{const f=boot({editing:true}),before={...f.data};f.submit();completed(f,before,true);assert.equal(f.writes.length,3);});
test('a complete plate submission accepts exactly5000 entries',()=>{const f=boot({count:4999}),before={...f.data};f.submit();completed(f,before);assert.equal(JSON.parse(f.data[key]).entries.length,5000);});
test('invalid grams or a too-long name retain the draft without writes',()=>{const f=boot();f.input('meal-name','X'.repeat(71));const before={...f.data};f.submit();assert.deepEqual(f.data,before);assert.deepEqual(f.writes,[]);f.input('meal-name',name);f.input('meal-grams-0','0',{action:'meal-grams',index:'0'});const invalid={...f.data};f.writes.length=0;f.submit();assert.deepEqual(f.data,invalid);assert.deepEqual(f.writes,[]);});
test('an empty plate remains a no-op',()=>{const f=boot({empty:true}),before={...f.data};f.submit();assert.deepEqual(f.data,before);assert.deepEqual(f.writes,[]);});
test('editing at the existing5000 entry limit remains supported',()=>{const f=boot({editing:true,count:5000}),before={...f.data};f.submit();completed(f,before,true);assert.equal(JSON.parse(f.data[key]).entries.length,5000);});
