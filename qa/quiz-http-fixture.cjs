/* Loopback-only QA: actual Worker handler + RAM SQLite + HTTP Resend stand-in.
   Never deploy this file. No production key, Cloudflare D1 or real email is used. */
'use strict';
const http=require('node:http'),assert=require('node:assert/strict'),F=require('./quiz-server-fixture.cjs');
if(require.main===module){
 if(process.env.FORME_QUIZ_HTTP_FIXTURE!=='true')throw Error('Explicit isolated QA mode required');
 (async()=>{
  await F.initialize();const {handle}=await import('../quiz-server/worker.mjs'),nativeFetch=global.fetch;
  let f,mode,tasks=[],requests=[],providerRequests=[],attempts=0;
  function reset(next){f=F.fixture();mode=next;tasks=[];requests=[];providerRequests=[];attempts=0;Object.assign(f.env,{ANALYTICS_ENABLED:'false',EMAIL_ENABLED:'true',EMAIL_POLICY_APPROVED:'true',OWNER_EMAIL_VERIFIED:'true',SENDER_VERIFIED:'true',EMAIL_PROVIDER:'resend',OWNER_EMAIL:'yordanovangel@web.de',RESEND_ACCOUNT_EMAIL:'yordanovangel@web.de',RESEND_ACCOUNT_VERIFIED:'true',SENDER_EMAIL:'coach@forme-fitness-qa.test',RESEND_SENDER_MODE:'verified_domain',RESEND_DOMAIN_VERIFIED:'true',RESEND_SENDER_DOMAIN:'forme-fitness-qa.test',RESEND_API_KEY:'re_fixture_private_test_only_123456789',EMAIL_DAILY_CAP:'100'});if(mode==='disabled')f.env.POLICY_APPROVED='false';if(mode==='contact_disabled')f.env.CONTACT_ENABLED='false';
   // Scenario Г: the shared account-test sender must never serve the public path.
   if(mode==='sender_account_test'){f.env.SENDER_EMAIL='onboarding@resend.dev';f.env.RESEND_SENDER_MODE='account_test';}}
  reset('success');
  const server=http.createServer(async(req,res)=>{try{
   const buffers=[];for await(const chunk of req)buffers.push(chunk);const raw=Buffer.concat(buffers).toString();
   const reply=(status,data,headers={})=>{res.writeHead(status,{'Content-Type':'application/json','Cache-Control':'no-store',...headers});res.end(JSON.stringify(data));};
   if(req.url==='/__fixture/reset'){await Promise.allSettled(tasks);reset(JSON.parse(raw).mode);return reply(200,{ok:true});}
   if(req.url==='/__fixture/state'){await Promise.allSettled(tasks);return reply(200,{requests,providerRequests,leadAttempts:attempts,leads:f.db.prepare('SELECT id,session FROM leads').all(),outbox:f.db.prepare('SELECT id,status,attempts,accepted_at,delivered_at,last_error FROM notification_outbox').all()});}
   if(req.url==='/__fixture/resend'){
    assert.equal(req.method,'POST');assert.equal(req.headers.authorization,'Bearer '+f.env.RESEND_API_KEY);const body=JSON.parse(raw);assert.equal(body.to[0],'yordanovangel@web.de');assert.equal(f.db.prepare('SELECT COUNT(*) n FROM leads').get().n,1,'Durable lead must precede provider dispatch');
    providerRequests.push({subject:body.subject,text:body.text,to:body.to,idempotencyKey:req.headers['idempotency-key']});return reply(mode==='provider_failure'?500:200,mode==='provider_failure'?{name:'fixture_error'}:{id:'11111111-2222-4333-8444-555555555555'});
   }
   assert.ok(['/challenge','/leads'].includes(req.url));const trace={path:req.url,method:req.method,origin:req.headers.origin,authorizationProvided:!!req.headers.authorization,body:raw?JSON.parse(raw):null};requests.push(trace);
   if(req.url==='/challenge'&&mode==='timeout')await new Promise(r=>setTimeout(r,1000));
   if(req.url==='/leads'&&req.method==='POST'){
    attempts++;if(mode==='slow')await new Promise(r=>setTimeout(r,500));
    if(mode==='retry'&&attempts===1){trace.status=503;return reply(503,{error:'unavailable'},{'Access-Control-Allow-Origin':'https://ayorda.github.io','Vary':'Origin'});}
    if(mode==='bad_ack'){trace.status=200;return reply(200,{ok:true,receipt:''},{'Access-Control-Allow-Origin':'https://ayorda.github.io'});}
   }
   const headers=new Headers();for(const [k,v]of Object.entries(req.headers))if(v!==undefined&&!['host','connection','content-length','transfer-encoding'].includes(k))headers.set(k,Array.isArray(v)?v.join(','):v);headers.set('CF-Connecting-IP','192.0.2.1');
   const response=await handle(new Request('https://quiz.example.test'+req.url,{method:req.method,headers,...(req.method==='OPTIONS'?{}:{body:raw})}),f.env,{waitUntil:p=>tasks.push(p)});
   trace.status=response.status;const outgoing=Object.fromEntries(response.headers);if(mode==='cors')outgoing['access-control-allow-origin']='https://wrong.example.test';res.writeHead(response.status,outgoing);res.end(Buffer.from(await response.arrayBuffer()));
  }catch{res.writeHead(500,{'Content-Type':'application/json'});res.end('{"error":"fixture_failed"}');}});
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  global.fetch=(url,options)=>{assert.equal(url,'https://api.resend.com/emails','Isolated fixture forbids every other external request');return nativeFetch('http://127.0.0.1:'+server.address().port+'/__fixture/resend',options);};
  console.log(JSON.stringify({port:server.address().port,scope:'isolated Worker source over HTTP; not production Cloudflare'}));
  process.on('SIGTERM',()=>server.close(()=>process.exit(0)));
 })().catch(()=>{console.error('Isolated HTTP fixture startup failed');process.exitCode=1;});
}
