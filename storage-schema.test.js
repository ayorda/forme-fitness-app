const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const context={window:{}};vm.createContext(context);vm.runInContext(fs.readFileSync('storage-schema.js','utf8'),context);
const create=context.window.FORME_STORAGE_SCHEMA.create;
function storage(initial={}){const data={...initial};let fail=null;return {data,getItem:key=>data[key]??null,setItem(key,value){if(key===fail)throw Error('quota');data[key]=value;},removeItem:key=>{delete data[key];},failOn:key=>{fail=key;}};}
test('legacy favorites, plans and saved meals migrate into versioned storage',()=>{
 const initial={'forme-favorites':'{"exercises":["Pushups"],"workouts":[]}','forme-plan':'{"mon":"cal-start"}','forme-saved-meals':'[{"name":"Lunch","items":[]}]'};
 const store=storage(initial),api=create(store),migrated=JSON.parse(store.data['forme-user-v1']);
 assert.equal(migrated.version,1);assert.equal(api.load('favorites',{}).exercises[0],'Pushups');
 assert.equal(api.load('plan',{}).mon,'cal-start');assert.equal(api.load('saved-meals',[])[0].name,'Lunch');
 assert.equal(create(store).load('plan',{}).mon,'cal-start');
});
test('updated legacy keys and versioned data stay in sync and failed write rolls back',()=>{
 const store=storage({'forme-plan':'{"mon":"cal-start"}'}),api=create(store);
 assert.equal(api.save('plan',{tue:'yoga-reset'}),true);
 assert.equal(JSON.parse(store.data['forme-plan']).tue,'yoga-reset');
 const before=store.data['forme-user-v1'];store.failOn('forme-plan');
 assert.equal(api.save('plan',{wed:'mob-daily'}),false);
 assert.equal(store.data['forme-user-v1'],before);
 assert.equal(api.load('plan',{}).tue,'yoga-reset');
});

test('corrupted envelope entry falls back to intact legacy mirror instead of losing user data',()=>{
 const store=storage({
  'forme-user-v1':JSON.stringify({version:1,records:{favorites:'{broken-json',plan:{notString:true}}}),
  'forme-favorites':JSON.stringify({exercises:['Plank'],workouts:['cal-start']}),
  'forme-plan':JSON.stringify({mon:'cal-start'}),
  'forme-sound':'false'
 });
 const api=create(store);
 assert.equal(api.load('favorites',{exercises:[],workouts:[]}).exercises[0],'Plank');
 assert.equal(api.load('plan',{}).mon,'cal-start');
 assert.equal(api.load('sound',true),false);
});

test('storage schema bidirectionally heals corrupted envelope entries and missing legacy mirrors on startup',()=>{
 const store=storage({
  'forme-user-v1':JSON.stringify({version:1,records:{favorites:'{broken-json','saved-meals':JSON.stringify([{name:'Dinner',items:[{id:'rice',grams:'150'}]}]),unknownKey:'"drop"'}}),
  'forme-favorites':JSON.stringify({exercises:['Pushups'],workouts:[]})
 });
 const api=create(store);
 const healed=JSON.parse(store.data['forme-user-v1']);
 assert.deepEqual(JSON.parse(healed.records.favorites),{exercises:['Pushups'],workouts:[]});
 assert.equal(healed.records.unknownKey,undefined);
 assert.equal(JSON.parse(store.data['forme-saved-meals'])[0].name,'Dinner');
 assert.equal(api.load('saved-meals',[])[0].name,'Dinner');
});

for(const name of ['date-plans','completed-workouts','saved-meals']){
 const meals=name==='saved-meals',limit=meals?200:2000;
 const item=i=>meals?{name:'Meal '+i,items:[{id:'rice',grams:'100'}]}:name==='date-plans'?'cal-start':{id:'cal-start',name:'Workout '+i};
 const date=i=>new Date(Date.UTC(2010,0,i+1)).toISOString().slice(0,10);
 const records=count=>meals?Array.from({length:count},(_,i)=>item(i)):Object.fromEntries(Array.from({length:count},(_,i)=>[date(i),item(i)]));
 const append=(value,i)=>meals?[...value,item(i)]:{...value,[date(i)]:item(i)};
 test(name+' refuses an overflowing candidate before either mirror or envelope write',()=>{
  const prior=records(limit),store=storage({['forme-'+name]:JSON.stringify(prior),'forme-plan':'{"mon":"cal-start"}'}),api=create(store),before=JSON.stringify(store.data);let writes=0;
  const set=store.setItem;store.setItem=(...args)=>{writes++;set(...args);};
  assert.equal(api.save(name,append(prior,limit)),false);assert.equal(writes,0);assert.equal(JSON.stringify(store.data),before);
  assert.deepEqual(JSON.parse(JSON.stringify(api.load(name,null))),prior);
  assert.deepEqual(JSON.parse(JSON.stringify(create(store).load(name,null))),prior);
 });
 test(name+' accepts its exact limit and existing edits, then supports removal/retry and quota rollback',()=>{
  const store=storage({['forme-'+name]:JSON.stringify(records(limit-1))}),api=create(store),full=records(limit);
  assert.equal(api.save(name,full),true);
  const edited=JSON.parse(JSON.stringify(full));if(meals)edited[0].name='Updated';else edited[date(0)]=name==='date-plans'?'yoga-flow':{id:'yoga-flow',name:'Updated'};
  assert.equal(api.save(name,edited),true);
  const smaller=JSON.parse(JSON.stringify(edited));if(meals)smaller.pop();else delete smaller[date(limit-1)];
  assert.equal(api.save(name,smaller),true);assert.equal(api.save(name,append(smaller,limit)),true);
  const before=JSON.stringify(store.data),loaded=JSON.stringify(api.load(name,null));store.failOn('forme-'+name);
  assert.equal(api.save(name,full),false);assert.equal(JSON.stringify(store.data),before);assert.equal(JSON.stringify(api.load(name,null)),loaded);
 });
}

