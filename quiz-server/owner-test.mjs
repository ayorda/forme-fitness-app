/* Narrow, temporary Owner test; never a public lead or Dashboard role. */
import {verifyFirebase,hash,seal,open,hmac} from './security.mjs';
import {ownerTestSenderReady,ownerTestMessage,sendOwnerTestNotification} from './notifications.mjs';
const P=globalThis.FORME_QUIZ_PLATFORM,E=globalThis.FORME_QUIZ_ENGINE;
const now=()=>Math.floor(Date.now()/1000),PROJECT='forme-fitness-83c13';
export const OWNER_TEST_NOTICE='quiz-owner-test-1';
const first=(e,s,...a)=>e.DB.prepare(s).bind(...a).first();
const run=(e,s,...a)=>e.DB.prepare(s).bind(...a).run();
const exact=(v,k)=>v&&typeof v==='object'&&!Array.isArray(v)&&Object.keys(v).sort().join(',')===k.slice().sort().join(',');
function configured(e){const until=Number(e.OWNER_TEST_UNTIL);return e.DB&&e.OWNER_TEST_ENABLED==='true'&&/^[A-Za-z0-9_-]{1,128}$/.test(e.OWNER_TEST_UID||'')&&Number.isSafeInteger(until)&&until>now()&&until<=now()+86400&&['DATA_KEY','ABUSE_KEY'].every(k=>typeof e[k]==='string'&&e[k].length>=43);}
async function identity(e,request){const p=await verifyFirebase(request.headers.get('authorization')?.match(/^Bearer (.+)$/)?.[1],PROJECT);if(p.sub!==e.OWNER_TEST_UID||p.email!==e.OWNER_EMAIL||p.email!=='yordanovangel@web.de'||p.email_verified!==true)throw Error('access');return p;}
async function grant(e,p){const a=await first(e,'SELECT * FROM owner_test_access WHERE uid=?',p.sub);if(!a||a.active!==1||a.expires<=now()||a.expires>Number(e.OWNER_TEST_UNTIL)||p.iat<a.min_iat||a.email_verified!==1)throw Error('access');return a;}
function meta(row){return row?{status:row.status,attempts:row.attempts,lastAttempt:row.last_attempt,acceptedAt:row.accepted_at,messageId:row.provider_message_id,errorCode:row.last_error}:null;}
export async function handleOwnerTest(request,e,path,body,ctx){
 if(!configured(e))throw Error('disabled');
 // Bound unauthenticated signature-check traffic without storing raw IPs.
 const ip=request.headers.get('CF-Connecting-IP');if(!ip)throw Error('rate');
 const bucket=await hmac(e.ABUSE_KEY,Math.floor(now()/3600)+':owner-test:'+ip),rate=await first(e,'INSERT INTO owner_test_rate(bucket,count,expires) VALUES(?,1,?) ON CONFLICT(bucket) DO UPDATE SET count=count+1 RETURNING count',bucket,now()+7200);if(rate.count>60)throw Error('rate');
 const p=await identity(e,request);
 if(path==='/owner-test/verify'){
  if(!exact(body,[]))throw Error('payload');
  await run(e,'INSERT INTO owner_test_access(uid,verified_at,verified_iat,email_verified,run_id) VALUES(?,?,?,1,?) ON CONFLICT(uid) DO UPDATE SET verified_at=excluded.verified_at,verified_iat=excluded.verified_iat',p.sub,now(),p.iat,crypto.randomUUID().replaceAll('-',''));
  return {ok:true,verified:true,grantActive:false};
 }
 const a=await grant(e,p);
 if(path==='/owner-test/status'){
  if(!exact(body,[]))throw Error('payload');return {ok:true,grantActive:true,runId:a.run_id,expires:a.expires,email:p.email,senderReady:ownerTestSenderReady(e),notification:meta(await first(e,'SELECT * FROM owner_test_outbox WHERE id=?',a.run_id))};
 }
 if(path!=='/owner-test/submit')throw Error('missing');
 if(!exact(body,['payload','website','testNotice'])||body.website!==''||body.testNotice!==OWNER_TEST_NOTICE||!P.leadValid(body.payload)||body.payload.noticeVersion!==P.NOTICE)throw Error('payload');
 const c=P.normalizeContact(body.payload.contact);if(c.email!==p.email||c.instagram!==''||c.method!=='email'||body.payload.requestId!==a.run_id)throw Error('payload');
 if(!ownerTestSenderReady(e))throw Error('disabled');
 const payload={...body.payload,answers:E.canonical(body.payload.answers),contact:c},digest=await hash(JSON.stringify(payload));
 let saved=await first(e,'SELECT id,digest FROM owner_test_runs WHERE id=?',a.run_id);
 if(saved&&saved.digest!==digest)throw Error('conflict');
 if(!saved){const at=now(),doc={...payload,result:E.assess(payload.answers),ownerTest:true,testNotice:OWNER_TEST_NOTICE,consentedAt:new Date(at*1000).toISOString()};
  await e.DB.batch([
   e.DB.prepare('INSERT OR IGNORE INTO owner_test_runs(id,uid,digest,created,encrypted) SELECT run_id,uid,?,?,? FROM owner_test_access WHERE uid=? AND active=1 AND expires>? AND used_at IS NULL').bind(digest,at,await seal(e.DATA_KEY,doc),p.sub,at),
   e.DB.prepare("INSERT OR IGNORE INTO owner_test_outbox(id,next_attempt,encrypted) SELECT id,?,? FROM owner_test_runs WHERE id=? AND digest=?").bind(at,await seal(e.DATA_KEY,ownerTestMessage(doc,at,a.run_id)),a.run_id,digest),
   e.DB.prepare('UPDATE owner_test_access SET used_at=? WHERE uid=? AND EXISTS(SELECT 1 FROM owner_test_runs WHERE id=? AND digest=?)').bind(at,p.sub,a.run_id,digest)
  ]);
  saved=await first(e,'SELECT id,digest FROM owner_test_runs WHERE id=?',a.run_id);if(!saved||saved.digest!==digest)throw Error('conflict');
 }
 ctx?.waitUntil(drainOwnerTests(e).catch(()=>{}));
 return {ok:true,id:saved.id,ownerTest:true,receipt:'owner-test:'+saved.id};
}
export async function drainOwnerTests(e){if(!configured(e)||!ownerTestSenderReady(e))return;
 const at=now();await run(e,"UPDATE owner_test_outbox SET status='permanent_failure',last_error='acceptance_unknown',encrypted=NULL WHERE dispatch_started=1 AND lease_until<? AND status IN('pending','retryable_failure')",at);
 const rows=(await e.DB.prepare("SELECT o.id FROM owner_test_outbox o JOIN owner_test_runs r ON r.id=o.id JOIN owner_test_access a ON a.uid=r.uid WHERE a.active=1 AND a.expires>? AND a.expires<=? AND r.created>? AND o.status IN('pending','retryable_failure') AND o.next_attempt<=? AND o.attempts<3 AND (o.lease_until IS NULL OR o.lease_until<?) LIMIT 1").bind(at,Number(e.OWNER_TEST_UNTIL),at-86400,at,at).all()).results;
 for(const item of rows){const r=await first(e,"UPDATE owner_test_outbox SET attempts=attempts+1,last_attempt=?,lease_until=?,dispatch_started=1 WHERE id=? AND dispatch_started=0 AND status IN('pending','retryable_failure') AND next_attempt<=? AND attempts<3 RETURNING *",at,at+120,item.id,at);if(!r)continue;
  const controller=new AbortController();let timer;
  try{const body=await open(e.DATA_KEY,r.encrypted),ack=await Promise.race([sendOwnerTestNotification(e,body,'owner-test:'+r.id,controller.signal),new Promise((_,reject)=>{timer=setTimeout(()=>{controller.abort();reject(Error('acceptance_unknown'));},10000);})]);if(!/^[a-f0-9-]{36}$/i.test(ack?.messageId||''))throw Error('acceptance_unknown');
   await run(e,"UPDATE owner_test_outbox SET status='sent',accepted_at=?,provider_message_id=?,encrypted=NULL,last_error=NULL,lease_until=NULL WHERE id=? AND last_attempt=? AND dispatch_started=1",now(),ack.messageId,r.id,at);
  }catch(error){const retry=['E_RESEND_RATE_LIMIT_EXCEEDED','E_RESEND_DAILY_LIMIT_EXCEEDED'].includes(error?.code)&&r.attempts<3,code=['E_RESEND_REDIRECT_REJECTED','E_RESEND_AUTHENTICATION','E_RESEND_FORBIDDEN','E_RESEND_PAYLOAD_REJECTED','E_RESEND_IDEMPOTENCY_CONFLICT','E_RESEND_MONTHLY_LIMIT_EXCEEDED','E_RESEND_RATE_LIMIT_EXCEEDED','E_RESEND_DAILY_LIMIT_EXCEEDED'].includes(error?.code)?error.code:'acceptance_unknown';
   await run(e,'UPDATE owner_test_outbox SET status=?,last_error=?,next_attempt=?,dispatch_started=?,encrypted=CASE WHEN ?=1 THEN encrypted ELSE NULL END,lease_until=NULL WHERE id=? AND last_attempt=?',retry?'retryable_failure':'permanent_failure',code,now()+Math.max(300*r.attempts,Math.min(86400,Number(error?.retryAfter)||0)),retry?0:1,retry?1:0,r.id,at);
  }finally{clearTimeout(timer);}
 }
}
export async function purgeOwnerTests(e){if(!e.DB||e.OWNER_TEST_ENABLED===undefined)return;const at=now();await e.DB.batch([e.DB.prepare('DELETE FROM owner_test_access WHERE verified_at<? AND (expires<? OR active=0)').bind(at-86400,at),e.DB.prepare('DELETE FROM owner_test_runs WHERE created<?').bind(at-86400),e.DB.prepare('DELETE FROM owner_test_rate WHERE expires<?').bind(at)]);}
