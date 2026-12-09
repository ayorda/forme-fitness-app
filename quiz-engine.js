/* Deterministic, self-reported guidance. Shared unchanged by browser and private API. */
(function(root){
'use strict';
const D=root.FORME_QUIZ_DATA;
const plain=v=>!!v&&typeof v==='object'&&!Array.isArray(v)&&Object.getPrototypeOf(v)===Object.prototype;
function validStep(a,n){if(!plain(a)||!Number.isInteger(n)||n<1||n>7)return false;const q=D.question(n,a.goal);if(!q)return false;const v=a[q.field],allowed=q.options.map(x=>x.value);return q.multiple?Array.isArray(v)&&v.length>0&&v.length<=5&&new Set(v).size===v.length&&v.every(x=>allowed.includes(x))&&(!v.includes('none')||v.length===1):allowed.includes(v);}
function validate(a){return plain(a)&&Object.keys(a).length===7&&D.FIELDS.every(k=>Object.hasOwn(a,k))&&D.FIELDS.every((_,i)=>validStep(a,i+1));}
function canonical(a){if(!validate(a))return null;return Object.fromEntries(D.FIELDS.map(k=>[k,k==='equipment'?D.EQUIPMENT.filter(e=>a.equipment.includes(e)):a[k]]));}
function focus(a){const {goal:g,q2:p,q3:s,struggle:f,frequency:w}=a;
 if(g==='first_muscle_up')return p<2||s<2||f==='pull_strength'?'foundation':f==='explosiveness'?'explosive':f==='transition'||f==='technique'?'transition':p===2?'explosive':'transition';
 if(g==='clean_muscle_up')return p<2||s<2||f==='pull_strength'?'clean_strength':f==='explosiveness'?'clean_height':f==='transition'?'clean_transition':'clean_consistency';
 if(g==='front_lever')return p===0||s===0?'tuck_foundation':f==='body_tension'?'body_tension':f==='straight_arm'?'straight_control':'lever_progression';
 if(g==='handstand')return p===0?'wall_foundation':f==='shoulder_strength'?'shoulder_control':f==='alignment'||f==='confidence'?'alignment':s===0&&p<2?'shoulder_control':'balance';
 return w===0||f==='consistency'?'regularity':f==='mobility'?'mobility':'general_strength';
}
const recommendations={
 foundation:['Pullups','Pushups','Hollow_Body_Hold'],explosive:['Pullups','Parallel_Bar_Dips','Hollow_Body_Hold'],transition:['Pullups','Parallel_Bar_Dips','Hollow_Body_Hold'],
 clean_strength:['Pullups','Pushups','Hollow_Body_Hold'],clean_height:['Pullups','Hollow_Body_Hold'],clean_transition:['Pullups','Parallel_Bar_Dips','Hollow_Body_Hold'],clean_consistency:['Pullups','Parallel_Bar_Dips','Plank'],
 tuck_foundation:['Pullups','Hollow_Body_Hold','Plank'],body_tension:['Hollow_Body_Hold','Plank','Tuck_Front_Lever'],straight_control:['Tuck_Front_Lever','Hollow_Body_Hold'],lever_progression:['Tuck_Front_Lever','Pullups','Hollow_Body_Hold'],
 wall_foundation:['Handstand','Pike_Pushups','Plank'],shoulder_control:['Pike_Pushups','Handstand','Hollow_Body_Hold'],alignment:['Handstand','Hollow_Body_Hold','Plank'],balance:['Handstand','Frog_Stand','Hollow_Body_Hold'],
 regularity:['Bodyweight_Squat','Pushups','Plank'],mobility:['Arm_Circles','Shoulder_Stretch','Standing_Hip_Circles'],general_strength:['Pullups','Pushups','Bodyweight_Squat']
};
function assess(input,catalogue=root.FORME_QUIZ_RESOURCES){const a=canonical(input);if(!a)return null;const f=focus(a),warnings=[];
 if((a.goal==='handstand'&&a.q2===0&&a.q3>1)||(a.goal==='front_lever'&&a.q2>1&&a.q3===0)||(a.goal==='clean_muscle_up'&&(a.q2===0||a.q3===0)))warnings.push('contradictory');
 if(a.struggle==='not_sure')warnings.push('uncertain');
 if(['first_muscle_up','clean_muscle_up','front_lever'].includes(a.goal)&&!a.equipment.includes('bar'))warnings.push('bar');
 if(a.goal==='handstand')warnings.push('wall');
 const available=new Map((catalogue?.exercises||[]).map(e=>[e.id,e]));
 const ids=recommendations[f].filter(id=>{const e=available.get(id);return e&&(e.equip==='none'||a.equipment.includes(e.equip)||(e.equip==='wall'&&a.goal==='handstand'));}).slice(0,3);
 const workouts=(catalogue?.workouts||[]).filter(w=>['cal-start','cal-control','mob-daily'].includes(w.id)&&w.ids.every(id=>{const e=available.get(id);return e&&(e.equip==='none'||a.equipment.includes(e.equip));})).map(w=>w.id).slice(0,2);
 return {version:D.VERSION,goal:a.goal,focus:f,steps:D.PROFILE_STEPS[f].slice(0,3),exerciseIds:ids,workoutIds:workouts,warnings};
}
function validSummary(v,catalogue){if(!plain(v)||v.version!==D.VERSION||!D.GOALS.includes(v.goal)||!D.PROFILE_STEPS[v.focus])return false;const a=Object.keys(v).sort().join(','),b='exerciseIds,focus,goal,steps,version,warnings,workoutIds';return a===b&&Array.isArray(v.steps)&&JSON.stringify(v.steps)===JSON.stringify(D.PROFILE_STEPS[v.focus])&&Array.isArray(v.warnings)&&v.warnings.every(x=>['contradictory','uncertain','bar','wall'].includes(x))&&Array.isArray(v.exerciseIds)&&v.exerciseIds.length<=3&&v.exerciseIds.every(id=>catalogue.exercises.some(e=>e.id===id))&&Array.isArray(v.workoutIds)&&v.workoutIds.length<=2&&v.workoutIds.every(id=>catalogue.workouts.some(w=>w.id===id));}
const api=Object.freeze({validStep,validate,canonical,assess,validSummary});root.FORME_QUIZ_ENGINE=api;
})(typeof window==='undefined'?globalThis:window);
