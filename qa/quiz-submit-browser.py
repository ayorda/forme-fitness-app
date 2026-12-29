"""Native Quiz form -> real HTTP -> unchanged Worker handler -> RAM SQLite/outbox.
Only the provider is an HTTP stand-in. No production Cloudflare/D1/key/email.
The production page origin and fixed Worker hostname are routed locally.
The shipped CSP is used unchanged; no request reaches production Cloudflare.
"""
from pathlib import Path
from urllib.parse import urlparse,unquote
from urllib.request import Request,urlopen
from urllib.error import HTTPError
import subprocess,os,json
from playwright.sync_api import sync_playwright,Error
P=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('FORME_QUIZ_SUBMIT_REPORT',P/'qa-results/quiz-submit.json'));OUT.parent.mkdir(parents=True,exist_ok=True)
env=os.environ.copy();env['FORME_QUIZ_HTTP_FIXTURE']='true'
for secret in ['CLOUDFLARE_API_TOKEN','CLOUDFLARE_ACCOUNT_ID','RESEND_API_KEY','GOOGLE_APPLICATION_CREDENTIALS']:env.pop(secret,None)
server=subprocess.Popen(['node','qa/quiz-http-fixture.cjs'],cwd=P,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
first=server.stdout.readline();assert first,server.stderr.read();port=json.loads(first)['port'];bridge=f'http://127.0.0.1:{port}'
R={'scope':'isolated HTTP Worker source, not production Cloudflare','corsPreflight':[],'cases':[],'errors':[],'csp':[],'unexpectedExternal':[],'productionRequests':[]}
def control(path,body=None):
 request=Request(bridge+'/__fixture/'+path,data=json.dumps(body).encode() if body else None,headers={'Content-Type':'application/json'})
 with urlopen(request,timeout=10) as response:return json.load(response)
def complete(page,expect_form=True):
 page.locator('[data-qz-action=start]').click()
 for n in range(7):
  page.locator('[data-qz-option="'+str(2 if n==0 else 0)+'"]').check();page.locator('[data-qz-action=next]').click()
 page.locator('#qz-contact-form').wait_for() if expect_form else page.locator('.qz-result').wait_for()
def setup(browser,language='en',theme='dark',width=390,mode='slow'):
 control('reset',{'mode':mode});ctx=browser.new_context(viewport={'width':width,'height':844},service_workers='block');page=ctx.new_page()
 def route(request_route):
  req=request_route.request;u=urlparse(req.url)
  if u.hostname=='ayorda.github.io':
   path=unquote(u.path.removeprefix('/forme-fitness-app/')) or 'index.html';file=(P/path).resolve()
   assert file.is_relative_to(P) and file.is_file(),path
   if path=='index.html':
    html=file.read_text()
    request_route.fulfill(status=200,content_type='text/html',body=html)
   else:request_route.fulfill(path=file)
  elif u.hostname=='forme-quiz.yordanovangel.workers.dev':
   assert u.path in ['/challenge','/leads'];headers={k:v for k,v in req.all_headers().items() if k not in ['host','connection','content-length','transfer-encoding']}
   call=Request(bridge+u.path,data=req.post_data_buffer,headers=headers,method=req.method)
   try:response=urlopen(call,timeout=10)
   except HTTPError as error:response=error
   body=response.read();out_headers={k:v for k,v in response.headers.items() if k.lower() not in ['transfer-encoding','connection','content-length']}
   try:request_route.fulfill(status=response.status,headers=out_headers,body=body)
   except Error:
    if mode!='timeout':raise
  else:R['unexpectedExternal'].append(req.url);request_route.abort()
 ctx.route('**/*',route)
 if mode!='unconfigured':page.add_init_script("""(()=>{let config;Object.defineProperty(window,'FORME_QUIZ_CONFIG',{get:()=>config,set:c=>config=Object.freeze({...c,apiBase:'https://forme-quiz.yordanovangel.workers.dev',contactEnabled:true,controllerName:'Isolated QA owner',privacyContact:'privacy@example.test',retentionApproved:true,retentionText:{bg:'Isolated synthetic retention notice, not production approval.',en:'Isolated synthetic retention notice, not production approval.',de:'Isolated synthetic retention notice, not production approval.'}})});document.addEventListener('securitypolicyviolation',e=>(window.submitCsp??=[]).push(e.violatedDirective));})();""")
 if mode=='unconfigured':page.add_init_script("document.addEventListener('securitypolicyviolation',e=>(window.submitCsp??=[]).push(e.violatedDirective))")
 if mode=='timeout':page.add_init_script("(()=>{let p;Object.defineProperty(window,'FORME_QUIZ_PLATFORM',{get:()=>p,set:v=>p=Object.freeze({...v,create:(c,a)=>v.create(c,a,{timeoutMs:100})})});})();")
 page.add_init_script("localStorage.setItem('forme-language',%s);localStorage.setItem('forme-theme',JSON.stringify(%s));"%(json.dumps(language),json.dumps(theme)))
 page.on('pageerror',lambda e:R['errors'].append(str(e)))
 page.goto('https://ayorda.github.io/forme-fitness-app/#quiz',wait_until='domcontentloaded');complete(page,mode!='unconfigured')
 return ctx,page
def fill(page,channel='email'):
 f=page.locator('#qz-contact-form');f.locator('[name=email]').fill('form-qa@example.test' if channel!='instagram' else '')
 f.locator('[name=instagram]').fill('@Form_QA' if channel!='email' else '');f.locator('[name=consent]').check();f.locator('[name=adult]').check();return f
def finish_case(ctx,page,data):
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 R['csp']+=page.evaluate('window.submitCsp||[]');R['cases'].append(data);OUT.write_text(json.dumps(R,ensure_ascii=False,indent=2));ctx.close()
try:
 for origin,status in [('https://ayorda.github.io',204),('https://untrusted.example.test',403)]:
  preflight=Request(bridge+'/challenge',method='OPTIONS',headers={'Origin':origin,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type'})
  try:response=urlopen(preflight,timeout=10)
  except HTTPError as error:response=error
  assert response.status==status
  if status==204:assert response.headers['Access-Control-Allow-Origin']==origin and 'POST' in response.headers['Access-Control-Allow-Methods']
  R['corsPreflight'].append({'origin':origin,'httpStatus':response.status})
 with sync_playwright() as pw:
  opts={'args':['--no-sandbox']}
  if os.environ.get('FORME_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['FORME_CHROMIUM_EXECUTABLE']
  browser=pw.chromium.launch(**opts)
  for language in ['bg','en','de']:
   for theme in ['dark','light']:
    for width in [390,1280]:
     ctx,page=setup(browser,language,theme,width);f=page.locator('#qz-contact-form');submit=f.locator('button[type=submit]')
     assert submit.is_enabled();submit.click();assert page.locator('#qz-error-email:visible').count()==1;assert page.locator('#qz-error-consent:visible').count()==1;assert page.locator('#qz-error-adult:visible').count()==1
     assert control('state')['requests']==[];assert page.locator('[name=phone],[type=tel]').count()==0
     f.locator('[name=email]').fill('invalid');f.locator('[name=consent]').check();f.locator('[name=adult]').check();submit.click();assert page.locator('#qz-error-email:visible').count()==1;assert page.locator('[name=email]').evaluate('n=>n===document.activeElement');assert control('state')['requests']==[]
     f.locator('[name=email]').fill('');submit.click();assert page.locator('#qz-error-email:visible').count()==1
     f.locator('[name=email]').fill('form-qa@example.test');f.locator('[name=instagram]').fill('https://evil.test');submit.click();assert page.locator('#qz-error-instagram:visible').count()==1;assert control('state')['requests']==[]
     f.locator('[name=instagram]').fill('');f.locator('[name=email]').fill('form-qa@example.test');f.locator('[name=consent]').uncheck();f.locator('[name=adult]').uncheck();submit.click()
     assert page.locator('#qz-error-consent:visible').count()==1 and page.locator('#qz-error-adult:visible').count()==1;assert control('state')['requests']==[]
     f.locator('[name=consent]').check();submit.click();assert page.locator('#qz-error-adult:visible').count()==1;assert control('state')['requests']==[]
     f.locator('[name=adult]').check();f.locator('[name=consent]').uncheck();submit.click();assert page.locator('#qz-error-consent:visible').count()==1;assert control('state')['requests']==[]
     channel='email' if theme=='dark' and width==390 else 'instagram' if theme=='light' and width==390 else 'both';f=fill(page,channel);assert page.locator('#qz-contact-status').inner_text()=='';assert page.locator('.qz-field-error:visible').count()==0
     f.locator('button[type=submit]').click();assert f.get_attribute('aria-busy')=='true';assert f.locator('button[type=submit]').is_disabled();assert f.locator('[name=email]').is_disabled()
     # Dispatching a second submit event while pending must not issue another request.
     f.evaluate("n=>n.dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}))")
     page.locator('#qz-contact-success').wait_for();state=control('state');assert len(state['leads'])==1 and state['leadAttempts']==1
     assert len(state['providerRequests'])==1;assert state['providerRequests'][0]['to']==['yordanovangel@web.de'];assert state['outbox'][0]['status']=='sent' and state['outbox'][0]['delivered_at'] is None
     post=next(r for r in state['requests'] if r['path']=='/leads' and r['method']=='POST');assert not post['authorizationProvided'];assert post['origin']=='https://ayorda.github.io'
     contact=post['body']['payload']['contact'];assert contact['method']==('instagram' if channel=='instagram' else 'email');assert contact['firstName']==''
     assert len(post['body']['payload']['answers'])==7;assert 'form-qa@example.test' not in page.evaluate('JSON.stringify(localStorage)+JSON.stringify(sessionStorage)')
     replay=Request(bridge+'/leads',data=json.dumps(post['body']).encode(),headers={'Origin':'https://ayorda.github.io','Content-Type':'application/json'})
     with urlopen(replay,timeout=10) as response:assert response.status==200
     repeated=control('state');assert len(repeated['leads'])==1 and len(repeated['providerRequests'])==1
     assert not page.locator('#qz-contact-form').count();page.screenshot(path=str(OUT.parent/f'submit-success-{language}-{theme}-{width}.png'),full_page=False)
     axe=P/'qa/node_modules/axe-core/axe.min.js'
     if axe.exists():
      page.evaluate(axe.read_text());issues=page.evaluate("async()=> (await axe.run(document.querySelector('.qz-root'),{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}})).violations.map(v=>v.id)");assert not issues,issues
     finish_case(ctx,page,dict(language=language,theme=theme,width=width,mode='success',channel=channel,invalidFields=True,doubleSubmitPrevented=True,httpAck=True,outboxProviderHTTP=True,httpStatuses=[{'path':r['path'],'method':r['method'],'status':r['status']} for r in state['requests']]))
  for language in ['bg','en','de']:
   for mode in ['retry','disabled','contact_disabled','provider_failure','bad_ack','timeout','cors','sender_account_test']:
    if mode=='sender_account_test' and language!='bg':continue
    ctx,page=setup(browser,language,mode=mode);f=fill(page);f.locator('button[type=submit]').click()
    if mode=='provider_failure':
     page.locator('#qz-contact-success').wait_for();state=control('state');assert len(state['leads'])==1;assert len(state['providerRequests'])==1;assert state['outbox'][0]['status']=='permanent_failure';assert state['outbox'][0]['accepted_at'] is None
    elif mode=='retry':
     page.locator('#qz-contact-form button[type=submit]:not([disabled])').wait_for();assert page.locator('[name=email]').input_value()=='form-qa@example.test';assert page.locator('#qz-contact-status').inner_text();f=page.locator('#qz-contact-form');f.locator('button[type=submit]').click();page.locator('#qz-contact-success').wait_for();state=control('state');posts=[r for r in state['requests'] if r['path']=='/leads' and r['method']=='POST'];assert len(posts)==2;assert posts[0]['body']['payload']['requestId']==posts[1]['body']['payload']['requestId'];assert len(state['leads'])==1 and len(state['providerRequests'])==1
    else:
     page.locator('#qz-contact-form button[type=submit]:not([disabled])').wait_for();assert page.locator('#qz-contact-status').inner_text();assert not page.locator('#qz-contact-success').count();state=control('state');assert not state['leads'] and not state['providerRequests'];assert page.locator('[name=email]').input_value()=='form-qa@example.test';page.locator('[data-qz-action=skip]').click();page.locator('.qz-result').wait_for()
    finish_case(ctx,page,dict(language=language,width=390,mode=mode,httpRequests=len(state['requests']),leads=len(state['leads']),providerCalls=len(state['providerRequests']),httpStatuses=[{'path':r['path'],'method':r['method'],'status':r['status']} for r in state['requests']]))
  for language in ['bg','en','de']:
   for width in [390,1280]:
    ctx,page=setup(browser,language,width=width,mode='unconfigured')
    # Scenario A: closed applications give the free result directly — no contact
    # screen, no blocked form, no network request, closed coaching note.
    assert page.locator('#qz-contact-form').count()==0 and page.locator('.qz-contact-screen').count()==0
    closed=page.locator('.qz-result .qz-coaching-closed');assert closed.is_visible();assert len(closed.inner_text())>40
    assert closed.inner_text()=={'bg':'Кандидатстването за персонално обучение още не е отворено.','en':'Applications for personal coaching are not open yet.','de':'Bewerbungen für Personal Coaching sind noch nicht offen.'}[language]
    assert page.locator('.qz-result .qz-coaching-cta').count()==0 and page.locator('.qz-result .qz-coaching-explore').is_enabled()
    state=control('state');assert not state['requests'] and not state['leads'] and not state['providerRequests']
    page.screenshot(path=str(OUT.parent/f'submit-closed-{language}-{width}.png'),full_page=False)
    if width<=780:
     page.locator('#mobile-nav [data-page="more"]').click();page.locator('#app .more-item[data-page="privacy"]').click()
    else:page.locator('footer [data-page="privacy"]').click()
    panel=page.locator('.qz-privacy');panel.wait_for();copy=panel.inner_text()
    assert 'Angel Yordanov' in copy and 'coaching.angelyordanov@gmail.com' in copy and '90' in copy and copy.count('30')>=2 and '24' in copy
    assert {'bg':'Избрани настройки','en':'Selected settings','de':'Gewählte Einstellungen'}[language] in copy and 'privacy.selected' not in copy
    assert not control('state')['requests'];finish_case(ctx,page,dict(language=language,width=width,mode='unconfigured',applicationsClosed=True,noNetworkRequest=True,freeResult=True,selectedDraftPolicyVisible=True))
  browser.close()
 assert not R['errors'],R['errors'];assert not R['csp'],R['csp'];assert not R['unexpectedExternal'],R['unexpectedExternal']
finally:
 server.terminate()
 try:server.wait(timeout=5)
 except subprocess.TimeoutExpired:server.kill();server.wait()
 OUT.write_text(json.dumps(R,ensure_ascii=False,indent=2))
print(json.dumps({'cases':len(R['cases']),'errors':len(R['errors']),'csp':len(R['csp']),'realProductionEmail':False}))
