"""Native seven-question quiz, 72 layout/locale/theme cases. No production writes.
FORME_QUIZ_BASE may verify the deployment. Integrations stay OFF in production.
"""
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
import os,json
from playwright.sync_api import sync_playwright
P=Path(__file__).resolve().parents[1];OUT=Path(os.environ.get('FORME_QUIZ_REPORT',P/'qa-results/quiz.json'));OUT.parent.mkdir(exist_ok=True,parents=True)
class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=None;base=os.environ.get('FORME_QUIZ_BASE')
if not base:
 server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(P)));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}/'
R=dict(cases=[],errors=[],csp=[],productionRequests=[],axe=[])
coaching_smoke=os.environ.get('FORME_QUIZ_COACHING_SMOKE')=='1'
with sync_playwright() as pw:
 opts={'args':['--no-sandbox']}
 if os.environ.get('FORME_TLS_SPKI'):opts['args'].append('--ignore-certificate-errors-spki-list='+os.environ['FORME_TLS_SPKI'])
 if os.environ.get('FORME_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['FORME_CHROMIUM_EXECUTABLE']
 browser=pw.chromium.launch(**opts)
 try:
  for language in ['bg','en','de']:
   for theme in ['dark','light']:
    for width,height in ([(390,844),(1280,900)] if coaching_smoke else [(320,568),(375,667),(390,844),(430,932),(768,1024),(1280,900)]):
     for motion in (['no-preference'] if coaching_smoke else ['no-preference','reduce']):
      ctx=browser.new_context(viewport={'width':width,'height':height},reduced_motion=motion);page=ctx.new_page()
      page.add_init_script("""(()=>{if(!sessionStorage.getItem('qz-fixture-ready')){localStorage.setItem('forme-language',%s);localStorage.setItem('forme-theme',JSON.stringify(%s));sessionStorage.setItem('qz-fixture-ready','1');}document.addEventListener('securitypolicyviolation',e=>window.qzCsp=(window.qzCsp||[]).concat(e.violatedDirective+':'+e.blockedURI));})();"""%(json.dumps(language),json.dumps(theme)))
      page.on('pageerror',lambda e:R['errors'].append(str(e)))
      def request(req):
       if any(h in req.url for h in ['googleapis.com','cloudflare','workers.dev']):R['productionRequests'].append(req.url.split('?')[0])
      page.on('request',request)
      page.goto(base+'?utm_source=instagram#home',wait_until='domcontentloaded');page.locator('[data-qz-action=open]').wait_for()
      page.evaluate('()=>document.fonts.ready')
      assert page.locator('html').get_attribute('data-theme')==theme,(language,width,'wrong actual theme')
      box=page.locator('[data-qz-action=open]').bounding_box();assert box['y']+box['height']<=height-62,(language,theme,width,'CTA below fold',box)
      assert page.locator('.home-hero').count()==1
      assert page.locator('.qz-card .qz-book').count()==0
      assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(language,width,'home overflow')
      page.locator('[data-qz-action=open]').click();page.locator('[data-qz-action=start]').click();assert page.locator('[data-qz-action=next]').is_disabled()
      goal=(len(R['cases'])//2)%5;coach_case=len(R['cases'])%2==1
      for n in range(1,8):
       assert page.locator('.qz-options').count()==1
       if n==1:page.locator(f'[data-qz-option="{goal}"]').check()
       elif n==6:
        page.locator('[data-qz-option="4"]').check();assert page.locator('[data-qz-option="4"]').is_checked()
        page.locator('[data-qz-option="0"]').check();assert not page.locator('[data-qz-option="4"]').is_checked()
       elif n==7:page.locator('[data-qz-option="'+('2' if coach_case else '1')+'"]').check()
       else:page.locator('[data-qz-option="1"]').check()
       if n==3:
        page.reload(wait_until='domcontentloaded');page.locator('[data-qz-option="1"]').wait_for();assert page.locator('[data-qz-option="1"]').is_checked()
        page.locator('[data-qz-action=prev]').click();assert page.locator('[data-qz-option="1"]').is_checked();page.locator('[data-qz-action=next]').click()
       if n==4:
        page.locator('[data-qz-action=home]').click();page.locator('[data-qz-action=keep]').click();assert page.locator('[data-qz-option="1"]').is_checked()
       page.locator('[data-qz-action=next]').click()
      page.locator('.qz-result').wait_for();assert page.locator('.qz-options').count()==0
      # With applications closed the seventh answer leads straight to the free
      # result: no contact screen, no disabled form, no misleading CTA.
      assert page.locator('.qz-contact-screen').count()==0;assert page.locator('#qz-contact-form').count()==0
      section=page.locator('.qz-result .qz-coaching');assert section.count()==1
      assert section.locator('#qz-coaching-title').inner_text()=={'bg':'Твоите цели. Моят опит. Твоят напредък.','en':'Your Goals. My Experience. Your Progress.','de':'Deine Ziele. Meine Erfahrung. Dein Fortschritt.'}[language]
      assert section.locator('.qz-coaching-card').count()==6 and section.locator('.qz-coaching-audience').count()==3 and section.locator('.qz-coaching-steps li').count()==3
      assert section.locator('.qz-coaching-card').nth(0).inner_text()!=section.locator('.qz-coaching-card').nth(1).inner_text()
      assert section.locator('.qz-coaching-cta').count()==0 and page.locator('.qz-result [data-qz-action=contact]').count()==0
      closed=section.locator('.qz-coaching-closed');assert closed.count()==1 and closed.is_visible()
      assert closed.inner_text()=={'bg':'Кандидатстването за персонално обучение още не е отворено.','en':'Applications for personal coaching are not open yet.','de':'Bewerbungen für Personal Coaching sind noch nicht offen.'}[language]
      explore=section.locator('.qz-coaching-explore');assert explore.count()==1 and explore.is_enabled()
      # The noted seventh answer is shown honestly and never claims a recorded or sent request.
      expected,other={'bg':('Избра личен треньор като следваща стъпка','Избра структуриран тренировъчен план като следваща стъпка'),'en':('You chose personal coaching as your next step','You chose a structured training plan as your next step'),'de':('Du hast persönliches Coaching als nächsten Schritt gewählt','Du hast einen strukturierten Trainingsplan als nächsten Schritt gewählt')}[language]
      if not coach_case:expected,other=other,expected
      result_text=page.locator('.qz-result').inner_text()
      assert expected in result_text and other not in result_text,(language,coach_case)
      assert 'Записан е интерес' not in result_text and 'expressed interest' not in result_text and 'Interesse angegeben' not in result_text
      assert page.locator('.qz-result [data-qz-action=start]').count()==1
      # Old installed clients may update with the closed contact screen saved.
      if motion=='no-preference' and width in (390,1280):
       prior=page.evaluate('''() => {
        const key='forme-quiz-session-v1:guest';
        const attempt=JSON.parse(sessionStorage.getItem(key));
        attempt.view='contact';
        delete attempt.anonymous;
        sessionStorage.setItem(key,JSON.stringify(attempt));
        history.replaceState({formeQuiz:{id:attempt.id,view:'contact',step:7}},'');
        return attempt;
       }''')
       page.reload(wait_until='domcontentloaded')
       page.locator('.qz-result').wait_for()
       assert page.locator('#qz-contact-form').count()==0
       assert page.evaluate("JSON.parse(sessionStorage.getItem('forme-quiz-session-v1:guest'))")==dict(prior,view='result')
       assert expected in page.locator('.qz-result').inner_text()
       page.go_back(wait_until='domcontentloaded')
       page.locator('.qz-options').wait_for()
       assert page.locator('[data-qz-option="'+('2' if coach_case else '1')+'"]').is_checked()
       page.go_forward(wait_until='domcontentloaded')
       page.locator('.qz-result').wait_for()
       assert page.locator('#qz-contact-form').count()==0
       assert page.evaluate("JSON.parse(sessionStorage.getItem('forme-quiz-session-v1:guest'))")==dict(prior,view='result')
      # The coaching button must return to this result, including keyboard focus.
      recommendations=page.locator('#qz-recommendations')
      explore.click()
      assert page.evaluate("location.hash==='#quiz' && document.activeElement.id==='qz-recommendations'")
      assert recommendations.is_visible()
      assert recommendations.evaluate("el=>{const r=el.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight}")
      assert page.locator('.qz-resources [data-action=exercise-detail]').count()>=1
      if coaching_smoke:
       assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(language,theme,width,'coaching overflow')
       page.screenshot(path=str(OUT.parent/f'coaching-{language}-{theme}-{width}.png'),full_page=True)
       R['cases'].append(dict(language=language,theme=theme,width=width,coaching=True,applicationsClosed=True));ctx.close();continue
      # The separate catalogue shortcut is still available.
      page.locator('.qz-result .qz-actions [data-action=nav][data-page=exercises]').click()
      page.wait_for_url('**#exercises')
      page.locator('.page-heading').wait_for();assert page.evaluate('location.hash')=='#exercises'
      page.goto(base+'#quiz',wait_until='domcontentloaded');page.locator('.qz-result').wait_for()
      assert page.locator('.qz-result [data-action=exercise-detail]').count()>=1
      assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(language,width,'result overflow')
      if width==390 and motion=='no-preference':
       axe=P/'qa/node_modules/axe-core/axe.min.js'
       if axe.exists():
        page.evaluate(axe.read_text());issues=page.evaluate("async()=> (await axe.run(document.querySelector('.qz-root'),{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}})).violations.map(v=>({id:v.id,impact:v.impact,nodes:v.nodes.map(n=>n.target)}))");R['axe'].append(dict(language=language,theme=theme,issues=issues));assert not issues,issues
       page.screenshot(path=str(OUT.parent/f'quiz-{language}-{theme}.png'),full_page=True)
      page.locator('.qz-result [data-action=exercise-detail]').first.click();page.locator('.modal .modal-close').click()
      page.locator('[data-qz-action=home]').click();page.locator('[data-qz-action=last]').click();page.locator('.qz-result').wait_for()
      # The summary-only "last result" offers a real retake path and never a dead apply button.
      assert page.locator('.qz-result .qz-coaching-cta').count()==0 and page.locator('.qz-result [data-qz-action=start]').count()==1
      page.goto(base+'#coach-dashboard',wait_until='domcontentloaded');page.locator('.qz-root').wait_for();assert page.locator('.qz-root table').count()==0
      page.goto(base+'#privacy',wait_until='domcontentloaded');page.locator('[data-qz-action=clear]').click()
      assert page.evaluate("localStorage.getItem('forme-quiz-result-v1')===null")
      page.goto(base+'#quiz',wait_until='domcontentloaded');page.locator('[data-qz-action=start]').wait_for()
      page.locator('[data-qz-action=start]').click();page.locator('[data-qz-option="0"]').check();page.locator('[data-qz-action=next]').click();page.go_back();assert page.locator('[data-qz-option="0"]').is_checked()
      page.locator('[data-qz-action=home]').click();page.locator('[data-qz-action=discard]').click();page.locator('.qz-card').wait_for()
      # Warm actual SW assets, then prove a complete quiz works offline.
      page.evaluate("async()=>{const r=await navigator.serviceWorker.ready;await new Promise(resolve=>{if(navigator.serviceWorker.controller)resolve();else navigator.serviceWorker.addEventListener('controllerchange',resolve,{once:true});});}")
      ctx.set_offline(True);page.reload(wait_until='domcontentloaded');page.locator('[data-qz-action=open]').click();page.locator('[data-qz-action=start]').click()
      for n in range(7):page.locator('[data-qz-option="0"]').check();page.locator('[data-qz-action=next]').click()
      page.locator('.qz-result').wait_for();assert page.locator('#qz-contact-form').count()==0;R['csp']+=page.evaluate('window.qzCsp||[]');R['cases'].append(dict(language=language,theme=theme,width=width,motion=motion,goal=goal,offline=True));ctx.close()
  assert not R['errors'],R['errors'];assert not R['csp'],R['csp'];assert not R['productionRequests'],R['productionRequests']
 finally:
  browser.close();OUT.write_text(json.dumps(R,ensure_ascii=False,indent=2));
  if server:server.shutdown()
print(json.dumps({'cases':len(R['cases']),'errors':len(R['errors']),'csp':len(R['csp']),'productionRequests':len(R['productionRequests']),'axe':len(R['axe'])}))
