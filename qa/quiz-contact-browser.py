"""Optional contact/Skip/consent flows with an explicit RAM-only mock API.
No live leads, email, Cloudflare or production Auth writes. CSP remains enforced.
"""
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
import os,json
from playwright.sync_api import sync_playwright
P=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('FORME_QUIZ_CONTACT_REPORT',P/'qa-results/quiz-contact.json'));OUT.parent.mkdir(parents=True,exist_ok=True)
class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(P)));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}/'
fixture=r"""(()=>{let platform;window.contactFixture={requests:[]};Object.defineProperty(window,'FORME_QUIZ_PLATFORM',{get:()=>platform,set:p=>platform={...p,create:()=>({ready:true,contact:true,analytics:true,invalidate(){},async request(path,options={}){contactFixture.requests.push({path,body:structuredClone(options.body||{})});if(path==='/challenge')return{token:'fixture'};if(path==='/events')return{ok:true};if(path==='/leads')return{ok:true,receipt:'PRIVATE_CONTACT_FIXTURE'};throw Error('fixture path');}})}});})();"""
R={'cases':[],'errors':[],'csp':[],'productionRequests':[]}
def finish(page,q7=0):
 page.locator('[data-qz-action=start]').click()
 for n in range(7):
  page.locator('[data-qz-option="'+str(2 if n==0 else (q7 if n==6 else 0))+'"]').check();page.locator('[data-qz-action=next]').click()
 page.locator('.qz-contact-screen').wait_for();assert page.locator('.qz-options').count()==0
NEXT_NOTE={'plan':{'bg':'Избра структуриран тренировъчен план като следваща стъпка','en':'You chose a structured training plan as your next step','de':'Du hast einen strukturierten Trainingsplan als nächsten Schritt gewählt'},'coach':{'bg':'Избра личен треньор като следваща стъпка','en':'You chose personal coaching as your next step','de':'Du hast persönliches Coaching als nächsten Schritt gewählt'}}
with sync_playwright() as pw:
 opts={'args':['--no-sandbox']}
 if os.environ.get('FORME_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['FORME_CHROMIUM_EXECUTABLE']
 browser=pw.chromium.launch(**opts)
 try:
  for language in ['bg','en','de']:
   for theme in ['dark','light']:
    for width in [390,1280]:
     ctx=browser.new_context(viewport={'width':width,'height':900});page=ctx.new_page();page.add_init_script(fixture)
     page.add_init_script("localStorage.setItem('forme-quiz-measurement-v1','true');localStorage.setItem('forme-language',%s);localStorage.setItem('forme-theme',JSON.stringify(%s));document.addEventListener('securitypolicyviolation',e=>window.contactCsp=(window.contactCsp||[]).concat(e.violatedDirective));"%(json.dumps(language),json.dumps(theme)))
     page.on('pageerror',lambda e:R['errors'].append(str(e)))
     page.on('request',lambda r:R['productionRequests'].append(r.url) if any(s in r.url for s in ['googleapis.com','workers.dev','api.brevo.com','api.resend.com']) else None)
     page.goto(base+'#quiz',wait_until='domcontentloaded');finish(page)
     assert page.locator('html').get_attribute('data-theme')==theme
     assert not page.locator('[name=consent]').is_checked();assert not page.locator('[name=adult]').is_checked()
     assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
     axe=P/'qa/node_modules/axe-core/axe.min.js'
     if axe.exists():
      page.evaluate(axe.read_text());issues=page.evaluate("async()=> (await axe.run(document.querySelector('.qz-root'),{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}})).violations.map(v=>v.id)");assert not issues,issues
     if width==390:page.screenshot(path=str(OUT.parent/f'contact-form-{language}-{theme}.png'),full_page=True)
     # Invalid contact details must never obstruct the free result or imply consent.
     page.locator('[name=email]').fill('invalid');page.locator('[name=instagram]').fill('https://evil.test')
     page.locator('[data-qz-action=skip]').click();page.locator('.qz-result').wait_for()
     assert page.evaluate("contactFixture.requests.length===0"),'old measurement consent must not authorize the new scope'
     # A later, separately consented attempt emits anonymous completion once only.
     page.goto(base+'#privacy',wait_until='domcontentloaded');permission=page.locator('[data-qz-consent]');permission.wait_for();assert not permission.is_checked();permission.check()
     page.goto(base+'#quiz',wait_until='domcontentloaded');page.locator('.qz-result').wait_for();finish(page)
     page.locator('[data-qz-action=skip]').click();page.locator('.qz-result').wait_for()
     events=page.evaluate("contactFixture.requests.filter(r=>r.body.event?.type==='quiz_completed_anonymous')")
     assert len(events)==1;assert set(events[0]['body']['event'])=={'schema','type','session','question','locale','source','quizVersion'}
     page.reload(wait_until='domcontentloaded');page.locator('.qz-result').wait_for()
     assert not page.evaluate("contactFixture.requests.some(r=>r.body.event?.type==='quiz_completed_anonymous')")
     for channel in ['instagram','email','both']:
      finish(page);form=page.locator('#qz-contact-form');form.locator('button[type=submit]').click()
      assert not page.evaluate("contactFixture.requests.some(r=>r.path==='/leads')")
      if channel!='email':form.locator('[name=instagram]').fill('@Native_Contact')
      if channel!='instagram':form.locator('[name=email]').fill('contact-native@example.test')
      assert not form.locator('[name=consent]').is_checked()
      form.locator('button[type=submit]').click();assert not page.evaluate("contactFixture.requests.some(r=>r.path==='/leads')")
      form.locator('[name=consent]').check();form.locator('button[type=submit]').click();assert not page.evaluate("contactFixture.requests.some(r=>r.path==='/leads')")
      form.locator('[name=adult]').check();form.locator('button[type=submit]').click();page.locator('.qz-result textarea[readonly]').wait_for()
      requests=page.evaluate("contactFixture.requests.filter(r=>r.path==='/leads')");assert len(requests)==1
      c=requests[0]['body']['payload']['contact'];assert c['firstName']=='';assert c['method']==('instagram' if channel=='instagram' else 'email')
      assert c['instagram']==('' if channel=='email' else 'native_contact');assert c['email']==('' if channel=='instagram' else 'contact-native@example.test')
      assert page.evaluate("!JSON.stringify(localStorage).toLowerCase().includes('native_contact')&&!JSON.stringify(sessionStorage).toLowerCase().includes('native_contact')&&!JSON.stringify(localStorage).includes('contact-native@example.test')&&!JSON.stringify(sessionStorage).includes('contact-native@example.test')")
      page.evaluate('contactFixture.requests=[]')
     # The noted seventh answer stays honest: the free choice shows no next-step
     # note, and plan/coach choices never claim a recorded or sent request.
     finish(page);page.locator('[data-qz-action=skip]').click();page.locator('.qz-result').wait_for()
     free_text=page.locator('.qz-result').inner_text()
     assert all(note not in free_text for lang_notes in NEXT_NOTE.values() for note in lang_notes.values())
     for q7,expected,other in [(1,NEXT_NOTE['plan'],NEXT_NOTE['coach']),(2,NEXT_NOTE['coach'],NEXT_NOTE['plan'])]:
      finish(page,q7);page.locator('[data-qz-action=skip]').click();page.locator('.qz-result').wait_for()
      text=page.locator('.qz-result').inner_text()
      assert expected[language] in text and other[language] not in text,(language,q7)
      assert not any(claim in text for claim in ['Заявката ти за персонално обучение е изпратена','coaching request has been submitted','Coaching-Anfrage wurde gesendet','Записан е интерес','expressed interest','Interesse angegeben'])
      # From the result the visitor can reopen the same voluntary form with the
      # answers and the draft preserved; no registration is required.
      cta=page.locator('.qz-result .qz-coaching-cta');assert cta.count()==1;cta.click()
      form=page.locator('#qz-contact-form');form.wait_for()
      assert form.locator('[name=consent]').evaluate('n=>!n.checked') and form.locator('[name=adult]').evaluate('n=>!n.checked')
      page.locator('[data-qz-action=skip]').click();page.locator('.qz-result').wait_for()
     if width==390:page.screenshot(path=str(OUT.parent/f'contact-{language}-{theme}.png'),full_page=True)
     R['csp']+=page.evaluate('window.contactCsp||[]');R['cases'].append(dict(language=language,theme=theme,width=width,channels=['instagram','email','both'],invalidSkip=True,noMeasurementWithoutPermission=True,anonymousDeduped=True,noContactPersistence=True));ctx.close()
  assert not R['errors'],R['errors'];assert not R['csp'],R['csp'];assert not R['productionRequests'],R['productionRequests']
 finally:browser.close();server.shutdown();OUT.write_text(json.dumps(R,ensure_ascii=False,indent=2))
print(json.dumps({'cases':len(R['cases']),'errors':len(R['errors']),'csp':len(R['csp'])}))
