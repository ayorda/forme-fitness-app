"""Owner's four Yoga Music requirements: native controls and actual playback.

Defaults to a loopback fixture. FORME_YOGA_MUSIC_BASE can check a deployment.

Real controls and Web Audio. Visibility is an isolated event fixture, not a
physical phone/lock/Bluetooth claim. No production accounts or writes.
"""
from pathlib import Path
import json,os,runpy
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
P=Path(__file__).resolve().parents[1];OUT=Path(os.environ.get('FORME_YOGA_MUSIC_REPORT',P/'qa-results/yoga-music.json'));OUT.parent.mkdir(parents=True,exist_ok=True)
m=runpy.run_path(str(P/'qa/yoga-audio-browser.py'));wait=m['wait'];playing=m['playing'];signal=m['signal']
REPORT=dict(cases=[],errors=[],csp=[],productionRequests=[])
def open_workout(page,id):
 page.locator('[data-action=workout-detail][data-id="'+id+'"]').first.click();page.locator('.modal [data-action=start-workout]').click()
def silent(page):wait(page,'qaContexts.every(x=>x.state==="suspended")&&qaFiles.every(x=>!x.active)')
server=None;base=os.environ.get('FORME_YOGA_MUSIC_BASE')
if not base:
 server=ThreadingHTTPServer(('127.0.0.1',0),partial(m['Handler'],directory=str(P)));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}/'
args=['--no-sandbox'];pin=os.environ.get('FORME_TLS_SPKI','')
if pin:args.append('--ignore-certificate-errors-spki-list='+pin)
try:
 with sync_playwright()as pw:
  options=dict(headless=True,args=args)
  if os.environ.get('FORME_CHROMIUM_EXECUTABLE'):options['executable_path']=os.environ['FORME_CHROMIUM_EXECUTABLE']
  b=pw.chromium.launch(**options)
  for language in ['bg','en','de']:
   for width in [390,1280]:
    for workout,expected in [('yoga-reset','calm'),('yoga-flow','flow')]:
     label=f'{language}-{width}-{workout}'
     c=b.new_context(viewport=dict(width=width,height=950),is_mobile=width<600,has_touch=width<600,bypass_csp=False,service_workers='block',timezone_id='Europe/Berlin')
     c.add_init_script(m['PROBE'])
     c.add_init_script('''(()=>{if(!['http:','https:'].includes(location.protocol))return;localStorage.setItem('forme-language',%s);localStorage.setItem('forme-sound','false');window.qaRequestedAudio=[];const nativeFetch=window.fetch;window.fetch=function(...a){if(String(a[0]).includes('media/yoga-music/'))qaRequestedAudio.push(String(a[0]));return nativeFetch.apply(this,a);};})();'''%json.dumps(language))
     for host in ['identitytoolkit.googleapis.com','securetoken.googleapis.com','firestore.googleapis.com']:
      c.route('https://'+host+'/**',lambda r:(REPORT['productionRequests'].append(r.request.url),r.abort())[-1])
     page=c.new_page();page.on('pageerror',lambda e:REPORT['errors'].append(str(e)))
     page.goto(base+'#sessions',wait_until='domcontentloaded');open_workout(page,workout)
     assert page.evaluate('qaContexts.length===0&&qaRequestedAudio.length===0')
     page.locator('#music-enabled').check();assert page.evaluate('qaContexts.length')==0
     page.locator('[data-action=player-start]').click();playing(page);wait(page,'qaFiles.filter(x=>x.active).length===1')
     assert page.evaluate('qaRequestedAudio[0]')=='media/yoga-music/'+expected+'-v1.m4a'
     assert signal(page)>.001
     levels={}
     for style in ['calm','flow','breath','relax']:
      page.locator('#music-mode').select_option(style);playing(page);wait(page,'qaFiles.filter(x=>x.active).length===1')
      assert page.evaluate('qaRequestedAudio.at(-1)')=='media/yoga-music/'+style+'-v1.m4a'
      levels[style]=round(signal(page),7);assert levels[style]>.001
     page.locator('#music-volume').fill('0');silent(page)
     page.locator('#music-volume').fill('28');playing(page)
     page.locator('#music-enabled').uncheck();silent(page)
     page.locator('#music-enabled').check();playing(page)
     page.locator('[data-action=player-pause]').click();silent(page)
     page.locator('[data-action=player-resume]').click();playing(page)
     # Exercise the actual visibility listener with an explicitly isolated fixture.
     page.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'))")
     silent(page)
     page.evaluate("delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))")
     playing(page)
     page.locator('[data-action=player-restart]').click();silent(page)
     page.locator('[data-action=player-start]').click();playing(page)
     page.locator('#music-mode').select_option('auto');playing(page)
     assert page.evaluate('qaRequestedAudio.at(-1)')=='media/yoga-music/'+expected+'-v1.m4a'
     # Reach the real completed state with native Next controls, not clock mutation.
     for i in range(40):
      next=page.locator('[data-action=player-next]')
      if next.is_disabled():break
      next.click()
     assert page.locator('[data-action=player-next]').is_disabled();silent(page)
     page.locator('[data-action=close-modal]').click();silent(page)
     assert page.evaluate('qaContexts.length')==1
     page.reload(wait_until='domcontentloaded');open_workout(page,workout)
     assert page.evaluate('qaContexts.length')==0 and page.locator('#music-enabled').is_checked()
     assert page.locator('#music-volume').input_value()=='28'and page.locator('#music-mode').input_value()=='auto'
     page.locator('[data-action=close-modal]').click();open_workout(page,'cal-start')
     page.locator('[data-action=player-start]').click()
     assert page.locator('#music-enabled').count()==0 and page.evaluate('qaContexts.length')==0
     REPORT['csp']+=page.evaluate('qaViolations')
     REPORT['cases'].append(dict(label=label,automaticExistingPractice=expected,fourManualRecordingsWithSignal=levels,optInNoAutoplay=True,volumeZeroOffPauseRestartCloseFinishSilent=True,simulatedVisibilityHandlerSilent=True,preferencesReloadNoAutoplay=True,calisthenicsSilent=True,oneAudioEngine=True))
     c.close();print(label+' master audio controls/lifecycle passed',flush=True)
  b.close()
 assert len(REPORT['cases'])==12 and not any(REPORT[k]for k in ['errors','csp','productionRequests']),REPORT
 REPORT['passed']=True
finally:
 if server:server.shutdown()
 OUT.write_text(json.dumps(REPORT,ensure_ascii=False,indent=2)+'\n')
