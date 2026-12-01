/* Synthetic, valid-shaped test records. Never loaded or cached by the app. */
function journalSizeFixture(kind,target){
 const progress=kind==='progress',value=progress?{version:1,goal:{workoutsPerWeek:3,minutesPerWeek:90},sessions:[],sets:[]}:{version:1,goal:{kcal:2000,protein:100},entries:[]};
 if(progress)for(let i=0;i<4600;i++)value.sessions.push({id:('session-'+i).padEnd(60,'a'),workoutId:'cal-start',date:'2020-01-02',minutes:12});
 const list=progress?value.sets:value.entries;
 let length=JSON.stringify(value).length;
 for(let i=0;i<4999;i++){
  const entry=progress?{id:('set-'+i).padEnd(60,'b'),exerciseId:i===0?'Handstand_Pushups':'Kneeling_Forearm_Stretch',date:'2020-01-01',kind:'reps',value:8,weightKg:12.55,assistance:'Band assist '.repeat(9)+'AA'}:{id:'meal-'+i,date:new Date(Date.UTC(2010,0,i+1)).toISOString().slice(0,10),name:'Meal '+i,items:Array.from({length:20},()=>({id:'rice',grams:'100'}))};
  const extra=JSON.stringify(entry).length+(list.length?1:0);
  if(length+extra>target)break;
  list.push(entry);length+=extra;
 }
 let remaining=target-length;
 for(let i=list.length-1;i>=0&&remaining>0;i--){
  const entry=list[i],field=progress?'assistance':'name',max=progress?120:70;
  const added=Math.min(max-entry[field].length,remaining);entry[field]+='Z'.repeat(added);remaining-=added;
 }
 const text=JSON.stringify(value);
 if(remaining||text.length!==target||list.length>=5000)throw Error('Synthetic fixture cannot reach requested size safely');
 return value;
}
if(typeof module!=='undefined')module.exports=journalSizeFixture;
