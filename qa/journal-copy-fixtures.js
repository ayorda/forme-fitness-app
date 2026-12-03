/* Synthetic boundary documents for tests only; never loaded by the app. */
function journalCopyFixture(mode,sizeFixture){
 const dense=()=>Array.from({length:100},()=>({id:'rice',grams:'10000'}));
 const source=[{id:'copy-breakfast',date:'2026-12-01',name:'Закуска · Frühstück',items:mode==='size'?dense():[{id:'oats',grams:'80'},{id:'rice',grams:'125'}]},{id:'copy-lunch',date:'2026-12-01',name:'Обяд · Mittagessen',items:mode==='size'?dense():[{id:'chicken',grams:'175'}]}];
 const extra=[...source,{id:'other-keep',date:'2026-11-29',name:'Keep other date',items:[{id:'rice',grams:'75'}]},{id:'free-room',date:'2026-11-30',name:'Intentional room for retry',items:dense()}];
 let value={version:1,goal:{kcal:2200,protein:130},entries:[]};
 if(mode==='count')value.entries=Array.from({length:4995},(_,i)=>({id:'keep-'+i,date:'2020-01-01',name:'Keep '+i,items:[{id:'rice',grams:'100'}]}));
 if(mode==='size'){
  const extraLength=extra.reduce((sum,e)=>sum+JSON.stringify(e).length+1,0);
  value=sizeFixture('nutrition',2000000-extraLength-5000);
  value.goal={kcal:2200,protein:130};
 }
 value.entries.push(...extra);
 if(mode==='size'&&JSON.stringify(value).length!==1995000)throw Error('Incorrect size fixture');
 return value;
}
if(typeof module!=='undefined')module.exports=journalCopyFixture;
