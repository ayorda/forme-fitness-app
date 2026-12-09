"""Isolated UI adapter fixture, not a live backend/owner grant. Production CSP enforced.
Server authentication, encryption and lifecycle are separately tested against SQLite.
"""
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
import os,json
from playwright.sync_api import sync_playwright
P=Path(__file__).resolve().parents[1];OUT=Path(os.environ.get('FORME_QUIZ_INTEGRATION_REPORT',P/'qa-results/quiz-integration.json'));OUT.parent.mkdir(exist_ok=True,parents=True)
class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
s=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(P)));Thread(target=s.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{s.server_port}/'
fixture=r"""(()=>{let platform;window.qzFixture={requests:[],leads:[],leadAttempts:0,admin:false};Object.defineProperty(window,'FORME_QUIZ_PLATFORM',{get:()=>platform,set:p=>{platform={...p,create:()=>({ready:true,contact:true,analytics:true,invalidate(){},async request(path,options={}){const f=window.qzFixture;f.requests.push({path,body:structuredClone(options.body||{})});if(path==='/events')return{ok:true};if(path==='/challenge')return{token:'fixture'};if(path==='/leads'){f.leadAttempts++;if(f.leadAttempts===1)throw Error('fixture refusal');const v=options.body.payload;f.leads=[{...v,id:v.requestId,result:window.FORME_QUIZ_ENGINE.assess(v.answers,window.FORME_DATA),createdAt:'2026-12-09T12:00:00Z',revision:1,status:'new',consultation:'none',notes:'',audit:[]}];return{ok:true,receipt:'PRIVATE_RECEIPT_FIXTURE'};}if(path.startsWith('/admin/')){if(!f.admin)throw Error('access');const l=f.leads[0];if(path==='/admin/list')return{notifications:{senderEnabled:false,rows:[{kind:'lead',status:'retryable_failure',count:1,lastAttempt:'2026-12-09T12:01:00Z'},{kind:'quiz_completed_anonymous',status:'permanent_failure',count:1,lastAttempt:'2026-12-09T12:01:00Z'}]},leads:options.body.goal==='handstand'?[]:f.leads,total:options.body.goal==='handstand'?0:f.leads.length,metrics:{impressions:null,starts:null,completions:null,completionRate:null,dropoff:null,resultViews:null,formOpens:null,leads:f.leads.length,calClicks:null,bookings:null,cancellations:null,manual:0,completedCalls:0,clients:0},charts:{funnel:[],trend:[],goals:[['front_lever',1]],struggles:[['body_tension',1]],sources:[['direct',1]],conversion:[['completedCalls',0],['clients',0]]},rates:{leadPerCompletion:null,verifiedBookingPerCompletion:null,clientPerConsultation:null}};if(path==='/admin/detail'||path==='/admin/export')return structuredClone(l);if(path==='/admin/update'){Object.assign(l,{status:options.body.status,notes:options.body.notes,revision:l.revision+1});return{ok:true};}if(path==='/admin/delete'){f.leads=[];return{ok:true};}}throw Error('unexpected fixture request');}})};}});})();"""
R={'cases':[],'errors':[],'csp':[],'productionRequests':[]}
with sync_playwright() as pw:
 opts={'args':['--no-sandbox']}
 if os.environ.get('FORME_TLS_SPKI'):opts['args'].append('--ignore-certificate-errors-spki-list='+os.environ['FORME_TLS_SPKI'])
 if os.environ.get('FORME_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['FORME_CHROMIUM_EXECUTABLE']
 browser=pw.chromium.launch(**opts)
 try:
  for language in ['bg','en','de']:
   for width in [390,1280]:
    ctx=browser.new_context(viewport={'width':width,'height':900});page=ctx.new_page();page.add_init_script(fixture);page.add_init_script("localStorage.setItem('forme-language',%s);document.addEventListener('securitypolicyviolation',e=>window.qzCsp=(window.qzCsp||[]).concat(e.violatedDirective));"%json.dumps(language));page.on('pageerror',lambda e:R['errors'].append(str(e)))
    page.on('request',lambda r:R['productionRequests'].append(r.url) if 'googleapis.com' in r.url else None)
    page.goto(base+'#quiz',wait_until='domcontentloaded');page.locator('[data-qz-action=start]').click()
    for n in range(1,8):
     page.locator('[data-qz-option="'+str(2 if n==1 else 0 if n==6 else 1)+'"]').check();page.locator('[data-qz-action=next]').click()
    page.locator('.qz-contact-screen').wait_for();
    if (P/'qa/node_modules/axe-core/axe.min.js').exists():
     page.evaluate((P/'qa/node_modules/axe-core/axe.min.js').read_text());issues=page.evaluate("async()=> (await axe.run(document.querySelector('.qz-root'),{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}})).violations.map(v=>v.id)");assert not issues,issues
    assert not page.locator('#qz-contact-form [name=adult]').is_checked();assert not page.locator('#qz-contact-form [name=consent]').is_checked()
    if language!='bg':page.locator('#qz-contact-form [name=email]').fill('native@example.test')
    if language!='en':page.locator('#qz-contact-form [name=instagram]').fill('@Native_Example')
    assert not page.locator('#qz-contact-form [name=consent]').is_checked()
    page.locator('#qz-contact-form button[type=submit]').click();assert page.evaluate('qzFixture.leadAttempts')==0
    page.locator('#qz-contact-form [name=adult]').check();page.locator('#qz-contact-form [name=consent]').check();page.locator('#qz-contact-form button[type=submit]').click();assert page.locator('#qz-contact-form button[type=submit]').is_disabled()
    page.wait_for_function('()=>qzFixture.leadAttempts===1');page.locator('#qz-contact-form button[type=submit]:not([disabled])').wait_for();assert page.locator('#qz-contact-form [name=email]').input_value()==('' if language=='bg' else 'native@example.test')
    page.locator('#qz-contact-form button[type=submit]').click();page.locator('.qz-result textarea[readonly]').wait_for();assert page.locator('.qz-result textarea').input_value()=='PRIVATE_RECEIPT_FIXTURE'
    req=page.evaluate("qzFixture.requests.filter(r=>r.path==='/leads')");assert req[0]['body']['payload']['requestId']==req[1]['body']['payload']['requestId'];assert len(req)==2
    assert page.evaluate("!JSON.stringify(localStorage).includes('native@example.test')&&!JSON.stringify(sessionStorage).includes('native@example.test')&&!location.href.includes('native')&&!JSON.stringify(history.state).includes('native')&&!JSON.stringify(localStorage).toLowerCase().includes('native_example')&&!JSON.stringify(sessionStorage).toLowerCase().includes('native_example')")
    page.goto(base+'#coach-dashboard',wait_until='domcontentloaded');page.locator('[data-qz-admin=refresh]').click();assert page.locator('.qz-root table').count()==0
    # Fixture memory resets after navigation; seed only clearly synthetic test records.
    page.evaluate("l=>{qzFixture.admin=true;qzFixture.leads=[l];}",{'id':req[0]['body']['payload']['requestId'],'createdAt':'2026-12-09T12:00:00Z','revision':1,'contact':req[0]['body']['payload']['contact'],'answers':req[0]['body']['payload']['answers'],'result':{'focus':'body_tension'},'source':'direct','status':'new','consultation':'none','notes':'','audit':[],'noticeVersion':'quiz-contact-2','notification':{'status':'retryable_failure','attempts':1,'lastAttempt':'2026-12-09T12:01:00Z','senderEnabled':False,'acceptedAt':None,'deliveredAt':None,'errorCode':'E_RATE_LIMIT_EXCEEDED'}})
    page.locator('[data-qz-admin=refresh]').click();page.locator('.qz-root table tbody tr').wait_for();assert page.locator('.qz-root table tbody tr td').count()==18;assert page.locator('.qz-notification-health .qz-metrics > div').count()==2;page.locator('[data-qz-admin=detail]').click();page.locator('#qz-admin-detail').wait_for();assert page.locator('.qz-detail dl dt').count()==7
    page.locator('#qz-admin-detail [name=notes]').fill('Synthetic owner note');page.locator('#qz-admin-detail button').click();page.locator('[data-qz-admin=detail]').click();assert page.locator('#qz-admin-detail [name=notes]').input_value()=='Synthetic owner note'
    with page.expect_download() as downloaded:page.locator('[data-qz-admin=csv]').click()
    assert downloaded.value.suggested_filename=='forme-leads-page.csv'
    page.locator('#qz-admin-filters [name=goal]').select_option('handstand');page.locator('#qz-admin-filters button').click();assert page.locator('.qz-root table tbody tr').count()==0
    page.locator('#qz-admin-filters [name=goal]').select_option('');page.locator('#qz-admin-filters button').click();page.locator('.qz-root table tbody tr').wait_for();ctx.set_offline(True);page.wait_for_function('()=>navigator.onLine===false');page.locator('.qz-root table').wait_for(state='detached');ctx.set_offline(False)
    if width==1280:
     same=page.evaluate("""async()=>{const sdk=await import('./vendor/firebase-auth-13.3.0.js');const app=sdk.initializeApp({apiKey:'AIza'+'A'.repeat(35),projectId:'demo-forme-quiz',appId:'1:123:web:123'},'quiz-native-fixture');const a=sdk.initializeAuth(app,{persistence:sdk.browserLocalPersistence});sdk.connectAuthEmulator(a,'http://127.0.0.1:9099',{disableWarnings:true});return a===sdk.initializeAuth(app,{persistence:sdk.browserLocalPersistence});}""");assert same
    R['csp']+=page.evaluate('window.qzCsp||[]');R['cases'].append(dict(language=language,width=width,retainedRetry=True,noLocalContact=True,sevenAnswerDetails=True,ownerNotes=True,csv=True,offlinePrivateClear=True,officialSameAuth=width==1280));ctx.close()
  ctx=browser.new_context(viewport={'width':390,'height':844});page=ctx.new_page();page.add_init_script("Object.defineProperty(window,'sessionStorage',{get(){throw new DOMException('fixture denied','SecurityError');}});");page.on('pageerror',lambda e:R['errors'].append(str(e)))
  page.goto(base+'#quiz',wait_until='domcontentloaded');page.locator('[data-qz-action=start]').click()
  for n in range(7):page.locator('[data-qz-option="0"]').check();page.locator('[data-qz-action=next]').click()
  page.locator('.qz-contact-screen').wait_for();page.locator('[data-qz-action=skip]').click();page.locator('.qz-result').wait_for();assert page.locator('.qz-root > .note[role=status]').count()==1;R['cases'].append(dict(deniedSessionStorage=True,workingResult=True));ctx.close()
  assert not R['errors'],R['errors'];assert not R['csp'],R['csp'];assert not R['productionRequests'],R['productionRequests']
 finally:browser.close();OUT.write_text(json.dumps(R,ensure_ascii=False,indent=2));s.shutdown()
print(json.dumps({'cases':len(R['cases']),'errors':len(R['errors']),'csp':len(R['csp'])}))
