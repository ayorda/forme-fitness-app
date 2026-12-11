/* Public contracts. No role, token or personal data is persisted by this module. */
(function(root){
'use strict';
const D=root.FORME_QUIZ_DATA,E=root.FORME_QUIZ_ENGINE;
const SOURCES=Object.freeze(['direct','instagram','tiktok','youtube','other']);
const EVENTS=Object.freeze(['quiz_hero_impression','quiz_started','quiz_step_reached','quiz_completed','quiz_completed_anonymous','quiz_result_viewed','lead_form_opened','lead_submitted','calendly_cta_clicked','calendly_booking_verified','calendly_booking_canceled']);
const CLIENT_EVENTS=EVENTS.filter(x=>!['lead_submitted','calendly_booking_verified','calendly_booking_canceled'].includes(x));
const STATUSES=Object.freeze(['new','contacted','call_requested','call_scheduled','call_completed','client','closed']);
const NOTICE='quiz-contact-2';
const noticeValid=v=>[NOTICE,'quiz-contact-1'].includes(v);
const plain=v=>!!v&&typeof v==='object'&&!Array.isArray(v);
function source(search=''){try{const p=new URLSearchParams(search),v=(p.get('utm_source')||'direct').toLowerCase();return SOURCES.includes(v)?v:'other';}catch{return 'direct';}}
function calendly(value,traffic='direct',correlation=''){try{const u=new URL(value);if(u.protocol!=='https:'||!['calendly.com','www.calendly.com'].includes(u.hostname)||u.port||u.username||u.password||!/^\/[a-zA-Z0-9_-]+\/[a-zA-Z0-9_-]+\/?$/.test(u.pathname))return '';u.search='';u.hash='';u.searchParams.set('utm_source',SOURCES.includes(traffic)?traffic:'other');u.searchParams.set('utm_medium','forme');u.searchParams.set('utm_campaign','free-consultation');if(/^[a-f0-9]{32}$/.test(correlation))u.searchParams.set('utm_content',correlation);return u.href;}catch{return '';}}
function apiBase(value){try{const u=new URL(value);if(u.protocol!=='https:'||u.username||u.password||u.search||u.hash||u.port||u.pathname!=='/'||u.hostname==='example.com')return '';return u.origin;}catch{return '';}}
function eventValid(v,client=true){return plain(v)&&Object.keys(v).every(k=>['schema','type','session','question','locale','source','quizVersion'].includes(k))&&v.schema===1&&(client?CLIENT_EVENTS:EVENTS).includes(v.type)&&/^[a-f0-9]{32}$/.test(v.session)&&D.languages.includes(v.locale)&&SOURCES.includes(v.source)&&v.quizVersion===D.VERSION&&Number.isInteger(v.question)&&v.question>=0&&v.question<=7;}
function instagram(value){if(typeof value!=='string'||value.length>33||/[\x00-\x1f\x7f-\x9f<>]/.test(value))return null;const raw=value.trim();if(raw==='@')return null;const v=raw.replace(/^@/,'').toLowerCase();return !v?'':/^[a-z0-9_](?:[a-z0-9_.]{0,28}[a-z0-9_])?$/.test(v)&&!v.includes('..')?v:null;}
function instagramProfile(value){const v=instagram(value);return v?'https://www.instagram.com/'+v+'/':'';}
function normalizeContact(v){if(!plain(v))return null;return {...v,firstName:typeof v.firstName==='string'?v.firstName.trim():v.firstName,email:typeof v.email==='string'?v.email.trim():v.email,instagram:instagram(v.instagram)};}
function contactValid(v){if(!plain(v)||Object.keys(v).sort().join(',')!=='adult,consent,email,firstName,instagram,method'||['firstName','email','instagram'].some(k=>typeof v[k]!=='string'||/[\x00-\x1f\x7f-\x9f<>]/.test(v[k])))return false;const c=normalizeContact(v);return v.firstName.length<=60&&v.email.length<=254&&c.instagram!==null&&(!c.email||/^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+$/.test(c.email))&&!!(c.email||c.instagram)&&['email','instagram'].includes(c.method)&&!!c[c.method]&&c.adult===true&&c.consent===true;}
function contactErrors(v){const errors={},bad=s=>typeof s!=='string'||/[\x00-\x1f\x7f-\x9f<>]/.test(s);if(!plain(v))return {email:'contact.channelRequired'};
 if(bad(v.firstName)||v.firstName.length>60)errors.firstName='contact.invalidName';
 if(bad(v.email)||v.email.length>254||v.email.trim()&&!/^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+$/.test(v.email.trim()))errors.email='contact.invalidEmail';
 if(instagram(v.instagram)===null)errors.instagram='contact.invalidInstagram';
 if(!String(v.email||'').trim()&&!String(v.instagram||'').trim())errors[v.method==='instagram'?'instagram':'email']='contact.channelRequired';
 if(!['email','instagram'].includes(v.method))errors.method='contact.invalidMethod';
 if(v.consent!==true)errors.consent='contact.permissionRequired';if(v.adult!==true)errors.adult='contact.adultRequired';return errors;
}
function leadValid(v){return plain(v)&&Object.keys(v).sort().join(',')==='answers,contact,locale,noticeVersion,quizVersion,requestId,session,source'&&/^[a-f0-9]{32}$/.test(v.requestId)&&/^[a-f0-9]{32}$/.test(v.session)&&noticeValid(v.noticeVersion)&&v.quizVersion===D.VERSION&&D.languages.includes(v.locale)&&SOURCES.includes(v.source)&&E.validate(v.answers)&&contactValid(v.contact);}
function csv(rows){const keys=['id','createdAt','firstName','email','instagram','method','goal','focus','struggle','frequency','nextStep','source','status','consultation','instagramProvided','emailProvided','contactPermission','notificationStatus','notificationAttemptTime'];const cell=v=>'"'+String(v??'').replace(/^[\s]*[=+@-]/,'\'$&').replaceAll('"','""')+'"';return '\ufeff'+[keys,...rows.map(v=>keys.map(k=>({instagramProvided:!!v.contact?.instagram,emailProvided:!!v.contact?.email,contactPermission:v.contact?.consent===true,notificationStatus:v.notification?.status||'',notificationAttemptTime:v.notification?.lastAttempt||''}[k]??v[k]??v.contact?.[k]??v.answers?.[k]??v.result?.[k]??'')))].map(r=>r.map(cell).join(',')).join('\r\n')+'\r\n';}
function create(config,account,options={}){
 const base=apiBase(config.apiBase),fetcher=options.fetch||root.fetch?.bind(root);let generation=0,controller=new AbortController();
 const ready=!!base&&config.retentionApproved===true&&typeof config.controllerName==='string'&&config.controllerName.length>1&&typeof config.privacyContact==='string'&&config.privacyContact.length>3&&D.languages.every(k=>typeof config.retentionText?.[k]==='string'&&config.retentionText[k].length>20);
 function invalidate(){generation++;controller.abort();controller=new AbortController();}
 let identity=account?.get().user?.uid||null,verified=account?.get().user?.emailVerified===true;account?.subscribe?.(s=>{const uid=s.user?.uid||null,v=s.user?.emailVerified===true;if(uid!==identity||v!==verified){identity=uid;verified=v;invalidate();options.onIdentity?.();}});
 async function request(path,{body,admin=false,method='POST'}={}){if(!ready||!/^\/(challenge|leads|events|subject|admin\/[^?#]*)$/.test(path))throw Error('disabled');const epoch=generation,headers={'Content-Type':'application/json'};
  if(admin){const status=account?.get();if(!status?.user?.emailVerified)throw Error('access');const uid=status.user.uid,ctx=await account.access();if(!ctx||ctx.uid!==uid||epoch!==generation||!ctx.claims?.formeQuizAdmin||ctx.claims.formeQuizAdmin.schema!==1||ctx.claims.formeQuizAdmin.validUntil<=Date.now()/1000)throw Error('access');
   // initializeAuth with identical dependencies returns the existing pinned SDK instance.
   const auth=ctx.sdk.initializeAuth(ctx.app,{persistence:ctx.sdk.browserLocalPersistence}),user=auth.currentUser;if(!user||user.uid!==uid||!user.emailVerified)throw Error('access');headers.Authorization='Bearer '+await user.getIdToken(false);if(user!==auth.currentUser||epoch!==generation||account.get().user?.uid!==uid)throw Error('access');
  }
  if(['/challenge','/leads'].includes(path)&&config.contactEnabled!==true)throw Error('disabled');
  const pending=new AbortController(),parent=controller.signal,abort=()=>pending.abort();parent.addEventListener('abort',abort,{once:true});let timer;
  try{return await Promise.race([(async()=>{const response=await fetcher(base+path,{method,headers,body:body===undefined?undefined:JSON.stringify(body),credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer',signal:pending.signal});if(epoch!==generation)throw Error('stale');if(!response.ok){let data;try{data=await response.json();}catch{}const code=['not_enabled','disabled','payload','access','rate','conflict','unavailable'].includes(data?.error)?data.error:'request';throw Object.assign(Error(['401','403'].includes(String(response.status))?'access':'request'),{status:response.status,code});}const result=await response.json();if(epoch!==generation)throw Error('stale');return result;})(),new Promise((_,reject)=>{timer=setTimeout(()=>{reject(Error('timeout'));pending.abort();},Number.isFinite(options.timeoutMs)&&options.timeoutMs>0?options.timeoutMs:15000);})]);}finally{clearTimeout(timer);parent.removeEventListener('abort',abort);}
 }
 return Object.freeze({ready,contact:ready&&config.contactEnabled===true,analytics:ready&&config.analyticsEnabled===true,request,invalidate});
}
root.FORME_QUIZ_PLATFORM=Object.freeze({SOURCES,EVENTS,CLIENT_EVENTS,STATUSES,NOTICE,noticeValid,source,calendly,apiBase,eventValid,instagram,instagramProfile,normalizeContact,contactValid,contactErrors,leadValid,csv,create});
})(typeof window==='undefined'?globalThis:window);
