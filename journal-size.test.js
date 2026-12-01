const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const fixture=require('./qa/journal-size-fixtures.js');
const LIMIT=2_000_000;
function setup(kind,size){
 const key=kind==='progress'?'forme-progress-v1':'forme-nutrition-v1',value=fixture(kind,size),data={[key]:JSON.stringify(value),'forme-language':'de'};
 let writes=0,fail=false;
 const storage={getItem:k=>data[k]??null,setItem(k,v){writes++;if(fail)throw Error('quota');data[k]=v;},removeItem(k){writes++;delete data[k];}};
 const c={window:{},Date,Math,JSON};vm.createContext(c);
 for(const f of ['exercise-art.js','data.js','core.js','progress.js','nutrition-journal.js','backup.js'])vm.runInContext(fs.readFileSync(f,'utf8'),c,{filename:f});
 const create=()=>kind==='progress'?c.window.FORME_PROGRESS.create(storage):c.window.FORME_NUTRITION_JOURNAL.create(storage,c.window.FORME_DATA.foods,c.window.FORME_CORE);
 return {key,data,storage,value,api:create(),create,backup:c.window.FORME_BACKUP,writes:()=>writes,failWrites(){fail=true;}};
}
function roundTrip(a){
 const text=a.backup.exportData(a.storage);assert.equal(a.backup.validate(JSON.parse(text)),true);
 const restored={};assert.equal(a.backup.importData({getItem:k=>restored[k]??null,setItem:(k,v)=>{restored[k]=v;},removeItem:k=>{delete restored[k];}},text),true);
 assert.deepEqual(restored,a.data);assert.equal(JSON.stringify(a.create().get()),JSON.stringify(a.api.get()));
}
function refused(a,operation){
 const data=JSON.stringify(a.data),memory=JSON.stringify(a.api.get()),writes=a.writes();
 assert.equal(operation(),false);assert.equal(a.writes(),writes);assert.equal(JSON.stringify(a.data),data);assert.equal(JSON.stringify(a.api.get()),memory);
}
test('nutrition additions, edits, undo and goals cannot turn a valid journal into an unrestorable archive',()=>{
 const a=setup('nutrition',LIMIT);assert.ok(a.value.entries.length<5000);roundTrip(a);
 refused(a,()=>a.api.add('2026-12-01',Array.from({length:100},()=>({id:'rice',grams:'100'})),'New meal'));
 refused(a,()=>a.api.update(a.value.entries[0].id,'2020-01-01',a.value.entries[0].items,'A'.repeat(70)));
 refused(a,()=>a.api.restore([{id:'undo-new',date:'2026-12-01',name:'Undo meal',items:[{id:'rice',grams:'100'}]}]));
 refused(a,()=>a.api.setGoal(10000,100));roundTrip(a);
});
test('workouts, sets, undo and goals share the existing restorable serialized-size boundary',()=>{
 const a=setup('progress',LIMIT);assert.ok(a.value.sessions.length<5000&&a.value.sets.length<5000);roundTrip(a);
 refused(a,()=>a.api.recordWorkout('yoga-flow','2026-12-01',15));
 refused(a,()=>a.api.recordSet('Plank','seconds',45,'2026-12-01',{assistance:'A'.repeat(120)}));
 refused(a,()=>a.api.restore([{id:'undo-new',workoutId:'yoga-flow',date:'2026-12-01',minutes:15}]));
 refused(a,()=>a.api.setGoal(3,1000));roundTrip(a);
});
test('the exact nutrition boundary counts UTF-16 and JSON escaping and retains the real Unicode name',()=>{
 const a=setup('nutrition',LIMIT-64),entry=a.value.entries[0],name='🧘'.repeat(35);assert.equal(entry.name.length,6);assert.equal(name.length,70);
 assert.equal(a.api.update(entry.id,entry.date,entry.items,name),true);assert.equal(a.data[a.key].length,LIMIT);roundTrip(a);
 const other=a.value.entries[1];refused(a,()=>a.api.update(other.id,other.date,other.items,'\0'.repeat(70)));
 assert.equal(a.api.get().entries[0].name,name);roundTrip(a);
});
test('an activity goal can reach the exact archive boundary but cannot cross it',()=>{
 const a=setup('progress',LIMIT-1);assert.equal(a.api.setGoal(3,100),true);assert.equal(a.data[a.key].length,LIMIT);roundTrip(a);
 refused(a,()=>a.api.setGoal(3,1000));assert.equal(a.api.get().goal.minutesPerWeek,100);roundTrip(a);
});
test('oversized legacy journals remain readable and can shrink progressively without silently trimming history',()=>{
 for(const kind of ['progress','nutrition']){
  const a=setup(kind,LIMIT+1000),list=kind==='progress'?'sets':'entries',original=a.api.get(),before=JSON.stringify(a.data);
  assert.equal(a.writes(),0);assert.equal(a.api.get()[list].length,a.value[list].length);
  refused(a,()=>kind==='progress'?a.api.recordWorkout('yoga-flow','2026-12-01',15):a.api.add('2026-12-01',[{id:'rice',grams:'100'}],'New meal'));
  assert.equal(JSON.stringify(a.data),before);
  let removed=0;
  while(a.data[a.key].length>LIMIT){
   const entry=original[list][removed++];assert.equal(kind==='progress'?a.api.removeRecord(entry.id):a.api.remove(entry.id),true);
   assert.equal(a.api.get()[list].length,original[list].length-removed);
   if(removed===1)assert.ok(a.data[a.key].length>LIMIT,'even an intermediate oversized reduction must be saved');
  }
  assert.deepEqual(JSON.parse(JSON.stringify(a.api.get()[list])),JSON.parse(JSON.stringify(original[list].slice(removed))));
  assert.equal(a.data['forme-language'],'de');roundTrip(a);
 }
});
test('a failed storage write during legacy-size reduction keeps both model and stored history intact',()=>{
 for(const kind of ['progress','nutrition']){
  const a=setup(kind,LIMIT+1000),list=kind==='progress'?'sets':'entries',memory=JSON.stringify(a.api.get()),data=JSON.stringify(a.data),id=a.value[list][0].id;
  a.failWrites();assert.equal(kind==='progress'?a.api.removeRecord(id):a.api.remove(id),false);
  assert.equal(a.writes(),1);assert.equal(JSON.stringify(a.api.get()),memory);assert.equal(JSON.stringify(a.data),data);
 }
});
