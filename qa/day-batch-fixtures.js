/* Synthetic boundary documents for tests only; never loaded by the app. */
function dayBatchFixture(mode,copyFixture,sizeFixture){
 if(mode.startsWith('copy-'))return copyFixture(mode.slice(5),sizeFixture);
 const extra=copyFixture('quota',sizeFixture).entries;
 if(mode==='scale-size'){
  for(const entry of extra)if(entry.date==='2026-12-01')entry.items=Array.from({length:100},()=>({id:'rice',grams:'75'}));
  const added=extra.reduce((n,e)=>n+JSON.stringify(e).length+1,0),value=sizeFixture('nutrition',1999850-added);
  value.goal={kcal:2200,protein:130};value.entries.push(...extra);
  if(JSON.stringify(value).length!==1999850)throw Error('Incorrect scaling size fixture');
  return value;
 }
 return {version:1,goal:{kcal:2200,protein:130},entries:extra};
}
if(typeof module!=='undefined')module.exports=dayBatchFixture;
