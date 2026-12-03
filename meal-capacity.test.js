const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const rows=n=>Array.from({length:n},(_,i)=>({id:i%2?'oats':'rice',grams:String(100+i)}));
function fixture(n=100,app=false){
 const data={'forme-current-meal':JSON.stringify(rows(n))},writes=[];
 const storage={getItem:k=>data[k]??null,setItem(k,v){writes.push(k);data[k]=v;},removeItem(k){delete data[k];}};
 const handlers={},nodes={},element=()=>({innerHTML:'',textContent:'',style:{},classList:{add(){},remove(){},toggle(){}},addEventListener(){},querySelector(){return element();}});
 const c={window:{addEventListener(){},scrollTo(){}},document:{body:{style:{}},hidden:false,getElementById(id){return nodes[id]||(nodes[id]=element());},addEventListener(t,fn){handlers[t]=fn;}},localStorage:storage,location:{hash:'#nutrition'},setTimeout:()=>0,clearTimeout(){},setInterval(){},clearInterval(){},console};
 vm.createContext(c);
 const files=app?['exercise-art.js','data.js','core.js','food-art.js','storage-schema.js','state-normalizer.js','backup.js','app.js']:['storage-schema.js','state-normalizer.js','backup.js'];
 for(const f of files)vm.runInContext(fs.readFileSync(f,'utf8'),c,{filename:f});
 const api=app?null:c.window.FORME_STORAGE_SCHEMA.create(storage);writes.length=0;
 const click=(action,extra={})=>handlers.click({target:{closest:()=>({dataset:{action,...extra}})}});
 return {data,writes,storage,api,c,nodes,click,current:()=>JSON.parse(data['forme-current-meal'])};
}
test('a full current meal refuses row 101 before either storage write and retains export/reload data',()=>{
 const f=fixture(),before=JSON.stringify(f.data);
 assert.equal(f.api.save('current-meal',[...rows(100),{id:'rice',grams:'321'}]),false);
 assert.deepEqual(f.writes,[]);assert.equal(JSON.stringify(f.data),before);
 const archive=JSON.parse(f.c.window.FORME_BACKUP.exportData(f.storage));
 assert.equal(f.c.window.FORME_BACKUP.validate(archive),true);assert.deepEqual(JSON.parse(archive.data['forme-current-meal']),rows(100));
 assert.equal(JSON.stringify(f.c.window.FORME_STORAGE_SCHEMA.create(f.storage).load('current-meal',[])),JSON.stringify(rows(100)));
});
test('the existing current-meal limit permits exact capacity, edits, removal and retry',()=>{
 const f=fixture(99);assert.equal(f.api.save('current-meal',rows(100)),true);
 const edited=rows(100);edited[0].grams='200';assert.equal(f.api.save('current-meal',edited),true);
 assert.equal(f.api.save('current-meal',edited.slice(1)),true);
 assert.equal(f.api.save('current-meal',[...edited.slice(1),{id:'rice',grams:'321'}]),true);assert.equal(f.current().length,100);
});
test('current-meal mirror quota failure rolls the envelope and in-memory state back',()=>{
 const f=fixture(99),before=JSON.stringify(f.data),set=f.storage.setItem;let fail=true;
 f.storage.setItem=(k,v)=>{if(k==='forme-current-meal'&&fail){fail=false;throw Error('quota');}set(k,v);};
 assert.equal(f.api.save('current-meal',rows(100)),false);assert.equal(JSON.stringify(f.data),before);
 assert.equal(JSON.stringify(f.api.load('current-meal',[])),JSON.stringify(rows(99)));
});
test('legacy oversized current-meal reads keep their existing normalization behavior',()=>{
 const f=fixture(101);assert.equal(f.api.load('current-meal',[]).length,101);
 assert.equal(f.c.window.FORME_STATE_NORMALIZER.create({foods:['rice','oats']}).meal(f.api.load('current-meal',[])).length,100);
 assert.equal(f.api.save('current-meal',rows(100)),true);assert.deepEqual(f.current(),rows(100));
});
test('the native add-food handler refuses a full plate without a success message or changed rows',()=>{
 const f=fixture(100,true),before=JSON.stringify(f.data);f.click('add-food',{id:'rice'});
 assert.equal(JSON.stringify(f.data),before);assert.deepEqual(f.writes,[]);
 assert.match(f.nodes.toast.textContent,/Неуспешно локално запазване/);
});
test('native row Undo at capacity preserves the new row and snapshot, then succeeds after merging frees space',()=>{
 const f=fixture(100,true);f.click('remove-meal',{index:'0'});f.click('add-food',{id:'rice'});
 const full=f.current();assert.equal(full.length,100);f.writes.length=0;f.click('meal-row-undo');
 assert.deepEqual(f.current(),full);assert.deepEqual(f.writes,[]);assert.match(f.nodes.toast.textContent,/Неуспешно локално запазване/);
 const merged=JSON.parse(JSON.stringify(f.c.window.FORME_CORE.mergeMealItems(full)));
 f.click('merge-meal');assert.deepEqual(f.current(),merged);f.click('meal-row-undo');
 assert.deepEqual(f.current(),[rows(100)[0],...merged]);
});
