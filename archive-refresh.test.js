const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const P='forme-progress-v1',N='forme-nutrition-v1';
const tick=async()=>{for(let i=0;i<6;i++)await Promise.resolve();};
async function boot(){
 const progress={version:1,goal:{workoutsPerWeek:4,minutesPerWeek:120},sessions:[{id:'keep-base',workoutId:'mob-daily',date:'2026-11-29',minutes:12}],sets:[{id:'keep-set',exerciseId:'Handstand_Pushups',date:'2026-11-29',kind:'reps',value:6,weightKg:12.55,assistance:'Keep legacy record'}]};
 const nutrition={version:1,goal:{kcal:2200,protein:130},entries:[{id:'keep-food',date:'2026-11-29',name:'Keep lunch',items:[{id:'rice',grams:'125'}]}]};
 const data={[P]:JSON.stringify(progress),[N]:JSON.stringify(nutrition),'forme-current-meal':'[{"id":"rice","grams":"125"}]','forme-theme':'"dark"','forme-favorites':'{"exercises":["Plank","Handstand_Pushups"],"workouts":["cal-start"],"foods":["rice"]}','qa-other-account-data':'keep'},writes=[],timers=[],nodes={},handlers={};let failKey=null;
 const raw={getItem:k=>data[k]??null,setItem(k,v){writes.push(k);if(failKey===k){failKey=null;throw Error('quota');}data[k]=String(v);},removeItem(k){delete data[k];}};
 const element=()=>({innerHTML:'',textContent:'',style:{},classList:{add(){},remove(){},toggle(){}},addEventListener(){},querySelector(){return element();}});
 const c={window:{addEventListener(){},scrollTo(){}},document:{body:{style:{}},hidden:false,getElementById(id){return nodes[id]||(nodes[id]=element());},addEventListener(t,fn){handlers[t]=fn;}},localStorage:raw,location:{hash:'#progress',reload(){}},setTimeout(fn,delay){timers.push({fn,delay});return timers.length;},clearTimeout(){},setInterval(){},clearInterval(){},console};vm.createContext(c);
 for(const f of ['exercise-art.js','data.js','core.js','food-art.js','storage-schema.js','state-normalizer.js','progress.js','nutrition-journal.js','backup.js','workspaces.js'])vm.runInContext(fs.readFileSync(f,'utf8'),c,{filename:f});
 const backup=c.window.FORME_BACKUP,workspace=c.window.FORME_WORKSPACES.open(raw,null,backup),account={get:()=>({configured:false,user:null,busy:false}),subscribe(){}};
 c.window.FORME_BOOTSTRAP={workspace,account,start:()=>Promise.resolve()};vm.runInContext(fs.readFileSync('app.js','utf8'),c,{filename:'app.js'});await tick();writes.length=0;timers.length=0;
 const a=JSON.parse(backup.exportData(workspace.storage)),p=JSON.parse(a.data[P]),n=JSON.parse(a.data[N]);p.sessions=[{id:'archive-workout',workoutId:'yoga-flow',date:'2026-11-28',minutes:19}];p.goal={workoutsPerWeek:2,minutesPerWeek:60};n.entries=[{id:'archive-food',date:'2026-11-28',name:'Archive meal',items:[{id:'oats',grams:'85'}]}];n.goal={kcal:1800,protein:115};a.data[P]=JSON.stringify(p);a.data[N]=JSON.stringify(n);assert.equal(backup.validate(a),true);
 const click=dataset=>handlers.click({target:{closest:()=>({dataset})}});
 return {data,writes,timers,nodes,choose:async(kind,value=JSON.stringify(a))=>{handlers.change({target:{id:kind==='merge'?'backup-merge-file':'backup-file',value:'archive.json',files:[{text:()=>Promise.resolve(value)}],dataset:{}}});await tick();},write(action){if(action==='workout'){for(const id of ['log-workout-id','log-workout-date','log-workout-minutes'])nodes[id]??=element();nodes['log-workout-id'].value='cal-start';nodes['log-workout-date'].value='2026-12-06';nodes['log-workout-minutes'].value='17';click({action:'progress-workout'});}else click({action:'quick-log-food',id:'rice'});},failOnce(k=P){failKey=k;},reloads:()=>timers.filter(t=>t.delay===500).length,validate:()=>assert.equal(backup.validate(JSON.parse(backup.exportData(workspace.storage))),true)};
}
function checkWrite(f,action,before){
 const key=action==='workout'?P:N,field=action==='workout'?'sessions':'entries',original=JSON.parse(before[key]),after=JSON.parse(f.data[key]);
 assert.deepEqual(after[field].slice(0,-1),original[field]);assert.equal(after[field].length,original[field].length+1);assert.deepEqual(after.goal,original.goal);
 if(action==='workout'){assert.deepEqual(after.sets,original.sets);assert.deepEqual({...after.sessions.at(-1),id:'new'},{id:'new',workoutId:'cal-start',date:'2026-12-06',minutes:17});}
 else assert.deepEqual(after.entries.at(-1).items,[{id:'rice',grams:'100'}]);
 for(const k of Object.keys(before))if(k!==key)assert.equal(f.data[k],before[k],k);
 assert.equal(f.reloads(),1);f.validate();
}
for(const kind of ['restore','merge'])for(const action of ['workout','food'])test(kind+' then app '+action+' write keeps imported records and goals before reload',async()=>{const f=await boot();await f.choose(kind);const before={...f.data};f.write(action);checkWrite(f,action,before);});
for(const kind of ['restore','merge'])for(const action of ['workout','food'])test(kind+' then '+action+' write refusal keeps imported data and retry uses fresh models',async()=>{const f=await boot();await f.choose(kind);const before={...f.data};f.failOnce(action==='workout'?P:N);f.write(action);assert.deepEqual(f.data,before);assert.equal(f.reloads(),1);f.write(action);checkWrite(f,action,before);});
for(const kind of ['restore','merge'])test(kind+' rollback leaves the original working model usable',async()=>{const f=await boot(),before={...f.data};f.failOnce();await f.choose(kind);assert.deepEqual(f.data,before);assert.equal(f.reloads(),0);f.write('workout');assert.equal(JSON.parse(f.data[P]).sessions[0].id,'keep-base');assert.equal(JSON.parse(f.data[P]).sessions.length,2);assert.equal(JSON.parse(f.data[P]).goal.workoutsPerWeek,4);f.validate();});
for(const kind of ['restore','merge'])test(kind+' invalid archive does not refresh or replace working data',async()=>{const f=await boot(),before={...f.data};await f.choose(kind,'invalid');assert.deepEqual(f.data,before);assert.equal(f.reloads(),0);f.write('food');assert.equal(JSON.parse(f.data[N]).entries[0].id,'keep-food');assert.equal(JSON.parse(f.data[N]).entries.length,2);assert.equal(JSON.parse(f.data[N]).goal.protein,130);f.validate();});
