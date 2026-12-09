/* Private server-only outbox. No provider credentials or recipient come from a visitor. */
import {seal,open} from './security.mjs';
const D=globalThis.FORME_QUIZ_DATA;
const now=()=>Math.floor(Date.now()/1000),iso=t=>new Date(t*1000).toISOString();
const email=v=>typeof v==='string'&&v.length<=254&&/^[^\s@<>\x00-\x1f\x7f]+@[^\s@<>\x00-\x1f\x7f]+\.[^\s@<>\x00-\x1f\x7f]+$/.test(v);
const first=(e,s,...a)=>e.DB.prepare(s).bind(...a).first();
const run=(e,s,...a)=>e.DB.prepare(s).bind(...a).run();
export function senderReady(e){return e.POLICY_APPROVED==='true'&&e.EMAIL_ENABLED==='true'&&e.EMAIL_POLICY_APPROVED==='true'&&e.OWNER_EMAIL_VERIFIED==='true'&&e.SENDER_VERIFIED==='true'&&e.EMAIL_PROVIDER==='cloudflare'&&email(e.OWNER_EMAIL)&&email(e.SENDER_EMAIL)&&e.EMAIL&&typeof e.EMAIL.send==='function'&&/^\d{1,3}$/.test(e.EMAIL_DAILY_CAP||'')&&Number(e.EMAIL_DAILY_CAP)>=1&&Number(e.EMAIL_DAILY_CAP)<=100;}
function message(kind,doc,at,id){if(kind==='quiz_completed_anonymous')return {subject:'FORME Quiz — New Anonymous Completion',text:['Quiz completed.',iso(at),'Traffic source: '+doc.source,'No contact details provided.'].join('\n')};
 const c=doc.contact,a=doc.answers,lines=['Date and time: '+iso(at),'First name: '+(c.firstName||'Not provided'),'Instagram: '+(c.instagram||'Not provided'),'Email: '+(c.email||'Not provided'),'Main goal: '+D.get('goal.'+a.goal,'en')];
 for(let i=0;i<7;i++){const q=D.question(i+1,a.goal,'en'),v=a[q.field];lines.push((i+1)+'. '+q.title+': '+q.options.filter(o=>Array.isArray(v)?v.includes(o.value):v===o.value).map(o=>o.label).join(', '));}
 lines.push('Suggested focus: '+D.get('profile.'+doc.result.focus,'en'),'Preferred next step: '+D.get('next.'+a.nextStep,'en'),'Traffic source: '+doc.source,'Contact permission: '+(c.consent===true?'Granted':'Not granted'),'Preferred contact method: '+c.method,'Privacy notice: '+doc.noticeVersion,'Internal Lead ID: '+id,'Private dashboard (owner authorization required): https://ayorda.github.io/forme-fitness-app/#coach-dashboard');
 return {subject:'FORME Quiz — New Lead — '+D.get('goal.'+a.goal,'en'),text:lines.join('\n')};
}
export async function leadNotification(env,id,digest,doc,at){const encrypted=await seal(env.DATA_KEY,message('lead',doc,at,id));return env.DB.prepare("INSERT OR IGNORE INTO notification_outbox(id,kind,lead_id,created,updated,next_attempt,encrypted) SELECT ?,'lead',id,?,?,?,? FROM leads WHERE id=? AND digest=?").bind('lead:'+id,at,at,at,encrypted,id,digest);}
export async function anonymousNotification(env,event,at){const encrypted=await seal(env.DATA_KEY,message('quiz_completed_anonymous',{source:event.source},at));return env.DB.prepare("INSERT OR IGNORE INTO notification_outbox(id,kind,event_session,event_type,event_question,created,updated,next_attempt,encrypted) SELECT ?,'quiz_completed_anonymous',session,type,question,?,?,?,? FROM events WHERE session=? AND type='quiz_completed_anonymous' AND question=7 AND NOT EXISTS(SELECT 1 FROM leads WHERE session=?)").bind('anonymous:'+event.session,at,at,at,encrypted,event.session,event.session);}
export async function notificationMeta(env,id){const r=await first(env,'SELECT status,attempts,last_attempt,accepted_at,delivered_at,last_error,delivery_state FROM notification_outbox WHERE lead_id=?',id);return r?{status:r.status,attempts:r.attempts,lastAttempt:r.last_attempt?iso(r.last_attempt):null,acceptedAt:r.accepted_at?iso(r.accepted_at):null,deliveredAt:r.delivered_at?iso(r.delivered_at):null,deliveryState:r.delivery_state,errorCode:r.last_error,senderEnabled:senderReady(env)}:null;}
export async function notificationSummary(env,from,to){const rows=(await env.DB.prepare('SELECT kind,status,COUNT(*) n,MAX(last_attempt) last_attempt FROM notification_outbox WHERE created>=? AND created<=? GROUP BY kind,status ORDER BY kind,status').bind(from,to).all()).results;return {senderEnabled:senderReady(env),rows:rows.map(r=>({kind:r.kind,status:r.status,count:r.n,lastAttempt:r.last_attempt?iso(r.last_attempt):null}))};}
// Only the configured private Cloudflare Event Subscription queue invokes this
// consumer. There is deliberately no public delivery-status HTTP endpoint.
export async function deliveryEvents(batch,env){for(const item of batch.messages){try{const e=item.body,p=e?.payload,m=e?.metadata,s=e?.source,kind=e?.type?.replace('cf.email.sending.message.',''),at=Math.floor(Date.parse(m?.eventTimestamp)/1000);
 if(env.EMAIL_POLICY_APPROVED!=='true'||env.EMAIL_DELIVERY_EVENTS_ENABLED!=='true'||['EMAIL_EVENTS_QUEUE','EMAIL_EVENT_SUBSCRIPTION_ID','EMAIL_ACCOUNT_ID','EMAIL_ZONE_ID','EMAIL_DOMAIN'].some(k=>typeof env[k]!=='string'||!env[k])||batch.queue!==env.EMAIL_EVENTS_QUEUE||m?.eventSubscriptionId!==env.EMAIL_EVENT_SUBSCRIPTION_ID||m?.accountId!==env.EMAIL_ACCOUNT_ID||m?.eventSchemaVersion!==1||s?.type!=='email.sending'||s?.zoneId!==env.EMAIL_ZONE_ID||s?.domain!==env.EMAIL_DOMAIN||p?.sender!==env.SENDER_EMAIL||p?.recipient!==env.OWNER_EMAIL||!['delivered','deferred','bounced','failed','rejected','complained'].includes(kind)||p?.delivery?.status!==kind||!Number.isFinite(at)||at>now()+60||typeof p?.messageId!=='string'){item.ack();continue;}
 const row=await first(env,'SELECT id,created,accepted_at FROM notification_outbox WHERE provider_message_id=?',p.messageId);
 if(!row){if((item.attempts||1)<3)item.retry({delaySeconds:60});else item.ack();continue;}if(at<row.created){item.ack();continue;}
 await run(env,"UPDATE notification_outbox SET delivery_state=?,delivery_event_at=?,delivered_at=CASE WHEN ?='delivered' THEN ? ELSE delivered_at END,last_error=CASE WHEN ? IN('bounced','failed','rejected','complained') THEN 'provider_delivery_failure' ELSE last_error END,updated=? WHERE id=? AND (delivery_event_at IS NULL OR delivery_event_at<?) AND (delivery_state IS NULL OR delivery_state='deferred' OR ?!='deferred')",kind,at,kind,at,kind,now(),row.id,at,kind);item.ack();
 }catch{if((item.attempts||1)<3)item.retry({delaySeconds:60});else item.ack();}}
}
// Cloudflare does not document a send idempotency key. A timeout/crash may mean
// acceptance: never resend an ambiguous dispatch. Only an explicit non-acceptance
// (rate/daily limit) is retryable, at most three provider attempts in total.
export async function drainNotifications(env){if(!senderReady(env))return {enabled:false};const at=now();
 await run(env,"UPDATE notification_outbox SET status='permanent_failure',last_error='acceptance_unknown',encrypted=NULL,lease_token=NULL,lease_until=NULL,updated=? WHERE dispatch_started=1 AND lease_until<? AND status IN('pending','retryable_failure')",at,at);
 const rows=(await env.DB.prepare("SELECT id FROM notification_outbox WHERE status IN('pending','retryable_failure') AND next_attempt<=? AND attempts<3 AND (lease_until IS NULL OR lease_until<?) AND (kind='lead' OR ?=1) ORDER BY created,id LIMIT 10").bind(at,at,env.ANON_EMAIL_ENABLED==='true'&&env.ANALYTICS_ENABLED==='true'?1:0).all()).results;
 for(const item of rows){const bucket='email:day:'+Math.floor(at/86400),cap=Number(env.EMAIL_DAILY_CAP),quota=await first(env,'INSERT INTO rate(bucket,count,expires) VALUES(?,1,?) ON CONFLICT(bucket) DO UPDATE SET count=count+1 WHERE count<? RETURNING count',bucket,at+172800,cap);if(!quota)break;
  const token=crypto.randomUUID(),r=await first(env,"UPDATE notification_outbox SET attempts=attempts+1,last_attempt=?,updated=?,lease_token=?,lease_until=?,dispatch_started=1 WHERE id=? AND status IN('pending','retryable_failure') AND attempts<3 AND next_attempt<=? AND (lease_until IS NULL OR lease_until<?) RETURNING *",at,at,token,at+120,item.id,at,at);if(!r)continue;
  // Recheck the FK-backed record after acquiring the lease. Deletion suppresses
  // queued work; it cannot retract a message already accepted by a provider.
  if(!await first(env,'SELECT id FROM notification_outbox WHERE id=? AND lease_token=?',r.id,token))continue;
  let timer;
  try{const body=await open(env.DATA_KEY,r.encrypted);const result=await Promise.race([env.EMAIL.send({from:env.SENDER_EMAIL,to:env.OWNER_EMAIL,subject:body.subject,text:body.text}),new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('acceptance_unknown')),10000);})]);
   if(typeof result?.messageId!=='string'||!result.messageId||result.messageId.length>256||/[\x00-\x1f\x7f]/.test(result.messageId))throw Error('acceptance_unknown');
   await run(env,"UPDATE notification_outbox SET status='sent',accepted_at=?,provider_message_id=?,encrypted=NULL,last_error=NULL,lease_token=NULL,lease_until=NULL,updated=? WHERE id=? AND lease_token=?",now(),result.messageId,now(),r.id,token);
  }catch(error){const retry=['E_RATE_LIMIT_EXCEEDED','E_DAILY_LIMIT_EXCEEDED'].includes(error?.code)&&r.attempts<3,known=['E_SENDER_NOT_VERIFIED','E_SENDER_DOMAIN_NOT_CONFIGURED','E_SENDER_DOMAIN_NOT_AVAILABLE','E_EMAIL_SENDING_NOT_READY','E_RECIPIENT_NOT_ALLOWED','E_RECIPIENT_PLAN_RESTRICTED','E_RECIPIENT_SUPPRESSED','E_ACCOUNT_SUSPENDED','E_RATE_LIMIT_EXCEEDED','E_DAILY_LIMIT_EXCEEDED'].includes(error?.code),code=known?error.code:'acceptance_unknown';
   await run(env,"UPDATE notification_outbox SET status=?,last_error=?,next_attempt=?,dispatch_started=?,encrypted=CASE WHEN ?=1 THEN encrypted ELSE NULL END,lease_token=NULL,lease_until=NULL,updated=? WHERE id=? AND lease_token=?",retry?'retryable_failure':'permanent_failure',code,now()+r.attempts*300,retry?0:1,retry?1:0,now(),r.id,token);
  }finally{clearTimeout(timer);}
 }
 return {enabled:true};
}
