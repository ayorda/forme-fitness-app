const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const key='forme-nutrition-v1',day='2026-12-01';
const entry=i=>({id:'day-'+i,date:day,name:'Хранене '+i+' · Größe',items:[{id:'rice',grams:'125'},{id:'oats',grams:'80'}]});
const document=entries=>({version:1,goal:{kcal:2200,protein:130},entries});
function setup(entries){
 const data={[key]:JSON.stringify(document(entries)),'forme-language':'de'},writes=[];
 const storage={getItem:k=>data[k]??null,setItem(k,v){writes.push(k);data[k]=v;},removeItem(k){delete data[k];}};
 const c={window:{FORME_EXERCISE_ART:{url:()=> 'placeholder'}}};vm.createContext(c);
 for(const f of ['data.js','core.js','nutrition-journal.js','backup.js'])vm.runInContext(fs.readFileSync(f,'utf8'),c,{filename:f});
 const api=()=>c.window.FORME_NUTRITION_JOURNAL.create(storage,c.window.FORME_DATA.foods,c.window.FORME_CORE);
 return {data,writes,storage,journal:api(),reopen:api,backup:c.window.FORME_BACKUP};
}
test('clearing and restoring 101 daily meals retains all fields, other dates, goals and actual JSON roundtrip',()=>{
 const entries=[{...entry(999),date:'2026-11-30'},...Array.from({length:101},(_,i)=>entry(i))],f=setup(entries),before=JSON.stringify(f.data);
 const snapshot=f.journal.entries(day);assert.equal(f.journal.clearDay(day),true);assert.equal(f.journal.entries().length,1);
 assert.equal(f.journal.restore(snapshot),true);assert.equal(JSON.stringify(f.data),before);
 assert.deepEqual(JSON.parse(JSON.stringify(f.reopen().get())),document(entries));
 const archive=f.backup.exportData(f.storage);assert.equal(f.backup.validate(JSON.parse(archive)),true);
 const out={},storage={getItem:k=>out[k]??null,setItem:(k,v)=>out[k]=v,removeItem:k=>delete out[k]};
 assert.equal(f.backup.importData(storage,archive),true);assert.deepEqual(out,f.data);
});
test('a complete 5000-record day can be restored at the existing exact journal capacity',()=>{
 const entries=Array.from({length:5000},(_,i)=>entry(i)),f=setup(entries),snapshot=f.journal.entries(day);
 assert.equal(f.journal.clearDay(day),true);assert.equal(f.journal.restore(snapshot),true);
 assert.deepEqual(JSON.parse(JSON.stringify(f.journal.get())),document(entries));
 assert.equal(f.reopen().entries(day).length,5000);
});
test('a failed large day Undo retains the cleared state and permits a complete retry',()=>{
 const f=setup(Array.from({length:101},(_,i)=>entry(i))),snapshot=f.journal.entries(day);f.journal.clearDay(day);
 const before=JSON.stringify(f.data),set=f.storage.setItem;f.storage.setItem=(k,v)=>{f.writes.push(k);throw Error('quota');};f.writes.length=0;
 assert.equal(f.journal.restore(snapshot),false);assert.equal(f.writes.length,1);
 assert.equal(JSON.stringify(f.data),before);assert.equal(f.journal.entries(day).length,0);
 f.storage.setItem=set;assert.equal(f.journal.restore(snapshot),true);assert.equal(f.reopen().entries(day).length,101);
});
test('large day Undo still refuses total-count overflow and invalid batches before any write',()=>{
 const f=setup([{...entry(9999),date:'2026-11-30'}]),before=JSON.stringify(f.data),batch=Array.from({length:5000},(_,i)=>entry(i));
 assert.equal(f.journal.restore(batch),false);assert.equal(f.journal.restore([...batch,entry(5000)]),false);
 const invalid=batch.slice(0,101);invalid[100]={...invalid[100],items:[{id:'rice',grams:'0'}]};assert.equal(f.journal.restore(invalid),false);
 assert.deepEqual(f.writes,[]);assert.equal(JSON.stringify(f.data),before);assert.equal(f.journal.entries().length,1);
});
test('a large restore cannot grow the journal beyond its existing serialized archive boundary',()=>{
 const dense=i=>({...entry(i),items:Array.from({length:100},()=>({id:'rice',grams:'10000'}))});
 const existing=Array.from({length:600},(_,i)=>({...dense(i+1000),date:'2026-11-30'})),batch=Array.from({length:101},(_,i)=>dense(i)),f=setup(existing);
 assert.ok(f.data[key].length<=2000000);assert.ok(JSON.stringify(document([...existing,...batch])).length>2000000);
 const before=JSON.stringify(f.data);assert.equal(f.journal.restore(batch),false);assert.deepEqual(f.writes,[]);assert.equal(JSON.stringify(f.data),before);
});
test('ordinary row and 100-record Undo preserve existing duplicate-ID handling and goals',()=>{
 const f=setup([entry(0)]),batch=Array.from({length:100},(_,i)=>entry(i));
 assert.equal(f.journal.restore(batch),true);assert.equal(f.journal.entries(day).length,100);
 assert.equal(f.journal.restore([entry(0)]),true);assert.equal(f.journal.entries(day).length,100);
 assert.deepEqual(JSON.parse(JSON.stringify(f.journal.get().goal)),{kcal:2200,protein:130});
});
