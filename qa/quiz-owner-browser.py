"""Owner form -> HTTP source handler -> RAM SQL -> HTTP provider. NOT production."""
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from urllib.parse import urlparse,unquote
import subprocess,os,json
from playwright.sync_api import sync_playwright
P=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('FORME_QUIZ_OWNER_REPORT',P/'qa-results/quiz-owner.json'));OUT.parent.mkdir(parents=True,exist_ok=True)
env=os.environ.copy();env['FORME_QUIZ_HTTP_FIXTURE']='true'
for k in ['CLOUDFLARE_API_TOKEN','CLOUDFLARE_ACCOUNT_ID','RESEND_API_KEY','GOOGLE_APPLICATION_CREDENTIALS']:env.pop(k,None)
server=subprocess.Popen(['node','qa/quiz-owner-http-fixture.cjs'],cwd=P,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
port=json.loads(server.stdout.readline())['port'];bridge=f'http://127.0.0.1:{port}'
R={'scope':'isolated HTTP signed-token/source-handler/RAM-SQL/provider fixture, not production','cases':[],'errors':[],'csp':[]}
def control(path,body=None):
 with urlopen(Request(bridge+'/fixture/'+path,data=json.dumps(body).encode() if body else None,headers={'Content-Type':'application/json'}),timeout=15) as r:return json.load(r)
def setup(browser,language,width,mode='success',whole_account=False):
 token=control('reset',{'mode':mode})['token'];ctx=browser.new_context(viewport={'width':width,'height':844},service_workers='block');page=ctx.new_page()
 lost_ack=mode=='lost_ack';lost_once=[False]
 def route(rr):
  req=rr.request;u=urlparse(req.url)
  if u.hostname=='ayorda.github.io':
   path=unquote(u.path.removeprefix('/forme-fitness-app/')) or 'index.html';f=(P/path).resolve();assert f.is_relative_to(P) and f.is_file();rr.fulfill(path=f)
  elif u.hostname=='forme-quiz.yordanovangel.workers.dev':
   assert u.path.startswith('/owner-test/');headers={k:v for k,v in req.all_headers().items() if k not in ['host','connection','content-length','transfer-encoding']}
   call=Request(bridge+u.path,data=req.post_data_buffer,headers=headers,method=req.method)
   try:r=urlopen(call,timeout=15)
   except HTTPError as e:r=e
   if lost_ack and u.path=='/owner-test/submit' and req.method=='POST' and not lost_once[0]:
    lost_once[0]=True;r.read();rr.abort('failed');return
   rr.fulfill(status=r.status,headers={k:v for k,v in r.headers.items() if k.lower() not in ['content-length','connection','transfer-encoding']},body=r.read())
  else:raise AssertionError('Unexpected external request: '+u.hostname)
 ctx.route('**/*',route)
 ctx.add_init_script("""(()=>{let module;const listeners=[],user={uid:'test-owner',email:'yordanovangel@web.de',emailVerified:true,getIdToken:async()=>TOKEN};let current=user;const account={get:()=>({user:current}),subscribe:fn=>listeners.push(fn),access:async()=>({uid:current?.uid,sdk:{browserLocalPersistence:{},initializeAuth:()=>({currentUser:current})},app:{}})};window.ownerFixtureSignOut=()=>{current=null;listeners.forEach(f=>f({user:null}));};let quizModule;Object.defineProperty(window,'FORME_QUIZ',{get:()=>quizModule,set:v=>quizModule={...v,create:ctx=>v.create(WHOLE?{...ctx,account}:ctx)}});Object.defineProperty(window,'FORME_QUIZ_OWNER_TEST',{get:()=>module,set:v=>module={...v,create:(ctx,c)=>v.create({...ctx,account},c)}});document.addEventListener('securitypolicyviolation',e=>(window.ownerCsp??=[]).push(e.violatedDirective));})();""".replace('TOKEN',json.dumps(token)).replace('WHOLE','true' if whole_account else 'false'))
 page.add_init_script('localStorage.setItem("forme-language",'+json.dumps(language)+');')
 page.on('pageerror',lambda e:R['errors'].append(str(e)))
 page.goto('https://ayorda.github.io/forme-fitness-app/?owner-test=1#quiz',wait_until='domcontentloaded');page.locator('[data-qz-owner=verify]').click();page.locator('[data-qz-owner=status]').wait_for();assert control('grant')['changes']==1;page.locator('[data-qz-owner=status]').click();page.wait_for_function("() => !document.querySelector('[data-qz-owner=status]').disabled")
 page.locator('[data-qz-action=start]').click()
 for n in range(7):page.locator('[data-qz-option="'+str(2 if n==0 else 0)+'"]').check();page.locator('[data-qz-action=next]').click()
 assert 'owner-test=1' in page.url
 return ctx,page
def fill(page):
 f=page.locator('#qz-contact-form');f.locator('[name=email]').fill('yordanovangel@web.de');f.locator('[name=consent]').check();f.locator('[name=adult]').check();return f
def finish(ctx,page,case):
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');R['csp']+=page.evaluate('window.ownerCsp||[]');R['cases'].append(case);ctx.close();OUT.write_text(json.dumps(R,ensure_ascii=False,indent=2))
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ.get('FORME_CHROMIUM_EXECUTABLE'),headless=True,args=['--no-sandbox'])
  for language in ['bg','en','de']:
   for width in [390,1280]:
    ctx,page=setup(browser,language,width);f=fill(page);submit=f.locator('[type=submit]');assert submit.is_enabled()
    f.locator('[name=email]').fill('invalid');submit.click();assert f.locator('[name=email]').get_attribute('aria-invalid')=='true';assert not control('state')['runs']
    f.locator('[name=email]').fill('');submit.click();assert f.locator('[name=email]').get_attribute('aria-invalid')=='true'
    f.locator('[name=email]').fill('other@example.test');submit.click();assert f.locator('[name=email]').get_attribute('aria-invalid')=='true'
    f.locator('[name=email]').fill('yordanovangel@web.de');f.locator('[name=consent]').uncheck();submit.click();assert f.locator('[name=consent]').get_attribute('aria-invalid')=='true'
    f.locator('[name=consent]').check();f.locator('[name=adult]').uncheck();submit.click();assert f.locator('[name=adult]').get_attribute('aria-invalid')=='true'
    f.locator('[name=adult]').check();submit.click();page.locator('#qz-contact-success').wait_for();page.locator('[data-qz-owner=status]').click();page.wait_for_function("() => document.querySelector('.qz-owner-test')?.textContent?.includes('sent')")
    s=control('state');assert len(s['runs'])==1 and len(s['sends'])==1 and s['publicLeads']==0 and s['publicGrants']==0;assert s['outbox'][0]['status']=='sent';assert len([r for r in s['requests'] if r['path']=='/owner-test/submit'])==1
    finish(ctx,page,{'language':language,'width':width,'mode':'success','validationChecks':5,'httpSubmit':200,'isolatedProviderCalls':1})
  for mode in ['server_failure','provider_failure']:
   ctx,page=setup(browser,'en',390,mode);f=fill(page);f.locator('[type=submit]').click()
   if mode=='server_failure':page.wait_for_function("() => !document.querySelector('#qz-contact-form [type=submit]').disabled");assert page.locator('#qz-contact-success').count()==0;assert not control('state')['runs']
   else:page.locator('#qz-contact-success').wait_for();s=control('state');assert len(s['runs'])==1 and s['outbox'][0]['status']=='permanent_failure';page.locator('[data-qz-owner=status]').click();page.wait_for_function("() => document.querySelector('.qz-owner-test')?.textContent?.includes('permanent_failure')")
   finish(ctx,page,{'mode':mode,'width':390})
  # A committed D1 write with a lost HTTP acknowledgment must reconcile by
  # protected status. It must not issue another Submit or provider send.
  ctx,page=setup(browser,'en',390,'lost_ack');f=fill(page);f.locator('[type=submit]').click()
  page.locator('#qz-contact-success').wait_for();state=control('state')
  assert len(state['runs'])==1 and len(state['sends'])==1
  assert len([r for r in state['requests'] if r['path']=='/owner-test/submit'])==1
  # Simulate the old released UI leaving an unconfirmed draft after the save.
  page.evaluate("""() => {const k=Object.keys(sessionStorage).find(x=>x.startsWith('forme-quiz-owner-session-v1:')),a=JSON.parse(sessionStorage.getItem(k));if(!a)throw Error('Missing local Owner draft');a.submitted=false;a.view='contact';sessionStorage.setItem(k,JSON.stringify(a));}""")
  page.reload(wait_until='domcontentloaded');page.locator('#qz-contact-success').wait_for()
  state=control('state');assert len(state['runs'])==1 and len(state['sends'])==1
  finish(ctx,page,{'mode':'lost-ack-reconciled','width':390})
  ctx,page=setup(browser,'en',390);fill(page);page.evaluate('window.ownerFixtureSignOut()');assert page.locator('#qz-contact-form [type=submit]').is_disabled();finish(ctx,page,{'mode':'signout','width':390})
  # A live grant must restore on reload without repeating verification or granting rights.
  ctx,page=setup(browser,'en',390);fill(page);page.reload(wait_until='domcontentloaded');page.locator('.qz-owner-test').wait_for()
  page.wait_for_function("()=>document.querySelector('.qz-owner-test')?.textContent?.includes('Test access is active')")
  f=fill(page);assert f.locator('[type=submit]').is_enabled();assert page.locator('#qz-submit-unavailable').count()==0
  f.locator('[type=submit]').click();page.locator('#qz-contact-success').wait_for();state=control('state');assert len(state['runs'])==1 and len(state['sends'])==1
  finish(ctx,page,{'mode':'existing-grant-reload','width':390})
  # Reproduce an already-started public Quiz beside a verified Owner tab.
  ctx,owner_page=setup(browser,'en',390,whole_account=True);assert 'Test access is active' in owner_page.locator('.qz-owner-test').inner_text()
  page=ctx.new_page();page.on('pageerror',lambda e:R['errors'].append(str(e)))
  page.goto('https://ayorda.github.io/forme-fitness-app/#quiz',wait_until='domcontentloaded');page.locator('[data-qz-action=start]').click()
  for n in range(7):page.locator('[data-qz-option="'+str(2 if n==0 else 0)+'"]').check();page.locator('[data-qz-action=next]').click()
  # Applications are closed: the public quiz ends in the result, never in a
  # blocked form; the protected owner-test entry stays visible to the owner.
  page.locator('.qz-result').wait_for();assert page.locator('#qz-contact-form').count()==0;assert page.locator('.qz-result .qz-coaching-cta').count()==0
  saved=page.evaluate("localStorage.getItem('forme-quiz-result-v1')")
  assert page.locator('.qz-result [data-qz-action=owner-test]').count()==1
  page.locator('[data-qz-action=owner-test]').click();page.wait_for_function("()=>document.querySelector('.qz-owner-test')?.textContent?.includes('Test access is active')")
  f=page.locator('#qz-contact-form');assert f.get_attribute('data-contact-mode')=='owner-test';assert f.locator('[type=submit]').is_enabled();assert page.locator('#qz-submit-unavailable').count()==0
  f.locator('[name=email]').fill('yordanovangel@web.de');f.locator('[name=consent]').check();f.locator('[name=adult]').check()
  assert page.evaluate("localStorage.getItem('forme-quiz-result-v1')")==saved
  f.locator('[type=submit]').click();page.locator('#qz-contact-success').wait_for();state=control('state');assert len(state['runs'])==1 and len(state['sends'])==1 and state['publicLeads']==0 and state['publicGrants']==0
  finish(ctx,page,{'mode':'public-quiz-explicit-owner-channel','width':390})
  # Revocation still disables the private form even though public collection stays OFF.
  ctx,page=setup(browser,'en',390);fill(page);control('revoke');page.locator('[data-qz-owner=status]').click()
  page.wait_for_function("()=>document.querySelector('#qz-contact-form [type=submit]').disabled")
  assert page.locator('#qz-submit-unavailable').is_visible();assert 'protected Owner test' in page.locator('#qz-submit-unavailable').inner_text();assert not control('state')['runs']
  finish(ctx,page,{'mode':'revoked-grant','width':390})
  browser.close()
 assert not R['errors'] and not R['csp'],R
 R['passed']=True;OUT.write_text(json.dumps(R,ensure_ascii=False,indent=2));print(json.dumps({'passed':True,'cases':len(R['cases']),'scope':R['scope']}))
finally:server.terminate();server.wait(timeout=10)
