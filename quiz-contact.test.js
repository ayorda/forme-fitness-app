'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),crypto=require('node:crypto');
require('./quiz-data.js');require('./quiz-engine.js');require('./quiz-platform.js');
const D=global.FORME_QUIZ_DATA,P=global.FORME_QUIZ_PLATFORM;
const contact=(patch={})=>({firstName:'',email:'',instagram:'',method:'instagram',adult:true,consent:true,...patch});
test('approved seven questions remain exactly identical in five branches and three languages',()=>{
 const all=D.languages.flatMap(l=>D.GOALS.flatMap(g=>Array.from({length:7},(_,i)=>D.question(i+1,g,l))));
 assert.equal(all.length,105);assert.equal(D.FIELDS.length,7);assert.equal(D.question(8,'front_lever','en'),null);
 assert.equal(crypto.createHash('sha256').update(JSON.stringify(all)).digest('hex'),'ba155e65d130873112a7bfb27e6a577a47e18bfce58acabf3fb8f0f0ac2d6cb9');
});
test('optional Instagram-only, email-only and both-channel contacts need no name',()=>{
 for(const c of [contact({instagram:'@Example_One'}),contact({email:'one@example.test',method:'email'}),contact({instagram:'example.one',email:'one@example.test',method:'instagram'}),contact({instagram:'example.one',email:'one@example.test',method:'email'})])assert.equal(P.contactValid(c),true);
 assert.deepEqual(P.normalizeContact(contact({instagram:' @Example_One '})),contact({instagram:'example_one'}));
});
test('empty channels, mismatched preference, missing permission and missing adult confirmation are rejected',()=>{
 for(const c of [contact(),contact({instagram:'example',method:'email'}),contact({email:'one@example.test'}),contact({instagram:'example',consent:false}),contact({instagram:'example',adult:false}),{...contact({instagram:'example'}),admin:true}])assert.equal(P.contactValid(c),false);
});
test('contact feedback identifies each invalid field without weakening the submission contract',()=>{
 const c=contact({firstName:'<b>bad</b>',email:'broken',instagram:'https://evil.test',method:'phone',consent:false,adult:false});
 assert.deepEqual(P.contactErrors(c),{firstName:'contact.invalidName',email:'contact.invalidEmail',instagram:'contact.invalidInstagram',method:'contact.invalidMethod',consent:'contact.permissionRequired',adult:'contact.adultRequired'});assert.equal(P.contactValid(c),false);
 for(const locale of D.languages)for(const key of Object.values(P.contactErrors(c)))assert.ok(D.get(key,locale)&&D.get(key,locale)!==key);
});
test('empty email is valid with Instagram and no phone or name is required; empty channels get specific feedback',()=>{
 for(const c of [contact({instagram:'example'}),contact({email:'one@example.test',method:'email'}),contact({instagram:'example',email:'one@example.test'})]){assert.deepEqual(P.contactErrors(c),{});assert.equal(P.contactValid(c),true);}
 assert.deepEqual(P.contactErrors(contact()),{instagram:'contact.channelRequired'});assert.deepEqual(P.contactErrors(contact({method:'email'})),{email:'contact.channelRequired'});assert.equal(P.contactValid({...contact({instagram:'example'}),phone:'123'}),false);
});
test('contact normalization rejects injection, controls, oversize and malformed supplied channels',()=>{
 for(const instagram of ['https://instagram.com/example','example/evil','<script>','x\ny','x\u007fy','a'.repeat(31),'..name','name..test','name.','@'])assert.equal(P.contactValid(contact({instagram})),false,instagram);
 for(const email of ['broken','x@example.test\nBcc: other@example.test','<x>@example.test','x'.repeat(255)])assert.equal(P.contactValid(contact({email,instagram:'valid',method:'instagram'})),false);
 assert.equal(P.contactValid(contact({firstName:'<b>name</b>',instagram:'valid'})),false);
 assert.equal(P.contactValid(contact({firstName:'a'.repeat(61),instagram:'valid'})),false);
});
test('Instagram links have a fixed HTTPS host and only a validated username path',()=>{
 assert.equal(P.instagramProfile('@Example_One'),'https://www.instagram.com/example_one/');
 for(const v of ['https://evil.test','example?token=private','example/#x','javascript:alert(1)','x\r\n'])assert.equal(P.instagramProfile(v),'');
});
test('anonymous measurement contract rejects contacts and raw answers and cannot claim owner events',()=>{
 const e={schema:1,type:'quiz_completed_anonymous',question:7,session:'a'.repeat(32),locale:'en',source:'direct',quizVersion:D.VERSION};assert.equal(P.eventValid(e),true);
 for(const k of ['answers','email','instagram','admin'])assert.equal(P.eventValid({...e,[k]:'private'}),false);
 assert.equal(P.eventValid({...e,type:'lead_submitted'}),false);
});
test('public bundles contain no owner notification recipient, SMTP credentials or provider API key',()=>{
 const html=fs.readFileSync('index.html','utf8'),files=[...html.matchAll(/(?:src|href)="([^"?]+\.js)(?:\?[^\"]*)?"/g)].map(m=>m[1]);
 for(const name of ['index.html','service-worker.js',...files])assert.equal(/SMTP_PASSWORD|RESEND_API_KEY|BREVO_API_KEY|CLOUDFLARE_API_TOKEN/.test(fs.readFileSync(name,'utf8')),false,name);
 for(const name of ['quiz-config.js','quiz-data.js','quiz-platform.js','quiz-ui.js','coach-dashboard.js']){let source=fs.readFileSync(name,'utf8');if(name==='quiz-config.js'){const publicContact="privacyContact:'yordanovangel@web.de'";assert.equal(source.split(publicContact).length,2,'only the explicitly public privacy contact may contain this address');source=source.replace(publicContact,"privacyContact:''");}assert.equal(/yordanovangel@web\.de/.test(source),false,name);}
 const config=fs.readFileSync('quiz-config.js','utf8');assert.match(config,/contactEnabled:false,analyticsEnabled:false/);assert.match(config,/retentionApproved:false/);
});
test('the real Worker endpoint is configured but cannot collect without approved operator settings',async()=>{const window={};require('node:vm').runInNewContext(fs.readFileSync('quiz-config.js','utf8'),{window});const config=window.FORME_QUIZ_CONFIG;assert.equal(config.apiBase,'https://forme-quiz.yordanovangel.workers.dev');assert.equal(config.contactEnabled,false);assert.equal(config.retentionApproved,false);let calls=0;const api=P.create(config,null,{fetch:()=>calls++});assert.equal(api.ready,false);assert.equal(api.contact,false);await assert.rejects(api.request('/leads',{body:{}}),/disabled/);assert.equal(calls,0);});
test('the Wrangler example preserves the existing Production Variable without embedding its value',()=>{const config=fs.readFileSync('quiz-server/wrangler.example.jsonc','utf8');assert.match(config,/"keep_vars":\s*true/);assert.doesNotMatch(config,/"RESEND_API_KEY"\s*:/);for(const field of ['POLICY_APPROVED','CONTACT_ENABLED','EMAIL_ENABLED','EMAIL_POLICY_APPROVED','OWNER_EMAIL_VERIFIED','SENDER_VERIFIED'])assert.match(config,new RegExp('"'+field+'"\\s*:\\s*"false"'));});
test('the owner-selected controller and 90/30/30 notice remain a public draft without collection approval',async()=>{const window={};require('node:vm').runInNewContext(fs.readFileSync('quiz-config.js','utf8'),{window});const c=window.FORME_QUIZ_CONFIG;assert.equal(c.controllerName,'Angel Yordanov');assert.equal(c.privacyContact,'yordanovangel@web.de');assert.equal(c.contactEnabled,false);assert.equal(c.analyticsEnabled,false);assert.equal(c.retentionApproved,false);for(const lang of D.languages){assert.match(c.retentionText[lang],/90/);assert.equal((c.retentionText[lang].match(/30/g)||[]).length,2);assert.match(c.retentionText[lang],/24/);assert.ok(c.retentionText[lang].length>100);}let calls=0;const api=P.create(c,null,{fetch:()=>calls++});assert.equal(api.ready,false);assert.equal(api.contact,false);await assert.rejects(api.request('/leads',{body:{}}),/disabled/);assert.equal(calls,0);});
