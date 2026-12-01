"""Synthetic journal size refusal, deletion/retry and real JSON restore online/offline."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import hashlib
import json
import os
import re
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('FORME_SIZE_REPORT',ROOT/'qa-results/journal-size.json'))
SHELL_CACHE=re.search(r"const CACHE = '([^']+)'",(ROOT/'service-worker.js').read_text())[1]
JOURNAL_URLS={name:re.search(r'src="('+re.escape(name)+r'(?:\?v=\d+)?)"',(ROOT/'index.html').read_text())[1]for name in ['progress.js','nutrition-journal.js']}
REPORT=dict(cases=[],errors=[],csp=[],productionRequests=[],upgrade=None)
FIXTURE=(ROOT/'qa/journal-size-fixtures.js').read_text()


class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass


def observe(c,kind,language):
    seed="""({kind,language})=>{if(!['http:','https:'].includes(location.protocol)||localStorage.getItem('qa-size-seeded'))return;
localStorage.setItem('qa-size-seeded','true');localStorage.setItem('forme-language',language);localStorage.setItem('forme-theme','"dark"');
localStorage.setItem(kind==='progress'?'forme-progress-v1':'forme-nutrition-v1',JSON.stringify(journalSizeFixture(kind,2000000)));
localStorage.setItem('forme-favorites',JSON.stringify({exercises:['Plank','Handstand_Pushups'],workouts:['cal-start'],foods:['rice']}));
localStorage.setItem('forme-saved-meals',JSON.stringify([{name:'Synthetic size test meal',items:Array.from({length:100},()=>({id:'rice',grams:'100'}))}]));
localStorage.setItem('forme-unrelated-fixture','keep');}"""
    c.add_init_script(FIXTURE+'\n('+seed+')('+json.dumps(dict(kind=kind,language=language))+')')
    c.expose_binding('qaSizeViolation',lambda source,d:REPORT['csp'].append(d))
    c.add_init_script('document.addEventListener("securitypolicyviolation",e=>void qaSizeViolation(e.effectiveDirective));')
    for host in ['identitytoolkit.googleapis.com','securetoken.googleapis.com','firestore.googleapis.com']:
        c.route('https://'+host+'/**',lambda route:(REPORT['productionRequests'].append(route.request.url),route.abort())[-1])
    c.on('page',lambda p:p.on('pageerror',lambda e:REPORT['errors'].append(str(e))))


def snapshot(page):
    return page.evaluate('()=>{const s=FORME_BOOTSTRAP.workspace.storage;return Object.fromEntries(FORME_BACKUP.keys.map(k=>[k,s.getItem(k)]));}')


def log_workout(page):
    page.locator('#log-workout-id').select_option('yoga-flow')
    page.locator('#log-workout-date').fill('2026-12-01');page.locator('#log-workout-minutes').fill('15')
    page.locator('[data-action="progress-workout"]').click()


def refused(page,operation,key):
    before=snapshot(page)
    page.evaluate('()=>{const t=document.querySelector("#toast");t.textContent="";t.classList.remove("show");}')
    operation()
    expected=page.evaluate('(key)=>FORME_LOCALE_CONTENT.translateText(key,FORME_I18N.create(FORME_BOOTSTRAP.workspace.storage).getLanguage())',key)
    assert expected and isinstance(expected,str)
    page.wait_for_function('t=>document.querySelector("#toast").classList.contains("show")&&document.querySelector("#toast").textContent===t',arg=expected)
    assert snapshot(page)==before


def check_history(before,after,kind,removed):
    field='sessions'if kind=='progress'else'entries'
    prior=before[field];current=after[field]
    assert len(current)==len(prior)
    assert current[:-1]==[x for x in prior if x['id']!=removed]
    if kind=='progress':
        assert after['sets']==before['sets'] and any(x['exerciseId']=='Handstand_Pushups'for x in after['sets'])
        assert current[-1]['workoutId']=='yoga-flow'and current[-1]['date']=='2026-12-01'
    else:assert current[-1]['items']==[dict(id='rice',grams='100')]
    assert after['goal']==before['goal']


def run_case(page,base,kind,label):
    key='forme-progress-v1'if kind=='progress'else'forme-nutrition-v1'
    page.goto(base+('#progress'if kind=='progress'else'#nutrition'),wait_until='domcontentloaded')
    page.wait_for_function('()=>!!window.FORME_BOOTSTRAP?.workspace?.storage')
    before=snapshot(page);original=json.loads(before[key])
    assert page.evaluate('(k)=>FORME_BOOTSTRAP.workspace.storage.getItem(k).length',key)<=2000000
    if kind=='progress':
        page.locator('#log-workout-id').wait_for();refused(page,lambda:log_workout(page),'progress.invalidSet')
        removed=original['sessions'][-1]['id']
        page.locator('[data-action="progress-remove"][data-id="'+removed+'"]').click()
        assert len(json.loads(snapshot(page)[key])['sessions'])==len(original['sessions'])-1
        log_workout(page)
    else:
        add=lambda:page.locator('[data-action="quick-log-food"][data-id="rice"]').click()
        page.locator('#food-tab-saved').click();refused(page,lambda:page.locator('[data-action="log-saved-meal"][data-index="0"]').click(),'journal.invalid');page.locator('#food-tab-journal').click()
        entry=original['entries'][0]if label.endswith('online')else original['entries'][-1];removed=entry['id']
        page.locator('#journal-date').fill(entry['date']);page.locator('#journal-date').dispatch_event('change')
        page.locator('[data-action="journal-remove"][data-id="'+removed+'"]').click()
        assert len(json.loads(snapshot(page)[key])['entries'])==len(original['entries'])-1
        page.locator('#food-tab-library').click();add()
    values=snapshot(page);after=json.loads(values[key]);check_history(original,after,kind,removed)
    assert page.evaluate('(k)=>FORME_BOOTSTRAP.workspace.storage.getItem(k).length',key)<=2000000
    for k in before:
        if k!=key:assert values[k]==before[k],k
    assert page.evaluate('localStorage.getItem("forme-unrelated-fixture")')=='keep'
    page.reload(wait_until='domcontentloaded');page.locator('#app .page-heading').wait_for();assert snapshot(page)==values
    page.goto(base+'#progress',wait_until='domcontentloaded')
    with page.expect_download()as info:page.locator('[data-action="backup-export"]').click()
    path=OUT.parent/'size-downloads'/(label+'.json');path.parent.mkdir(parents=True,exist_ok=True);info.value.save_as(path)
    archive=json.loads(path.read_text());assert page.evaluate('(a)=>FORME_BACKUP.validate(a)',archive)
    assert archive['data'][key]==values[key]
    with page.expect_navigation(wait_until='domcontentloaded'):page.locator('#backup-file').set_input_files(str(path))
    page.locator('[data-action="backup-export"]').wait_for();assert snapshot(page)==values
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert page.evaluate('innerWidth')<=page.viewport_size['width']+1,'the mobile layout viewport must not inflate'
    REPORT['cases'].append(dict(label=label,kind=kind,overflowRefused=True,allExistingHistoryKept=True,removeAndRetry=True,reloadRetained=True,actualJSONImportRestored=True,archiveSHA256=hashlib.sha256(path.read_bytes()).hexdigest()))


def main():
    OUT.parent.mkdir(parents=True,exist_ok=True);server=None;base=os.environ.get('FORME_SIZE_BASE')
    if not base:
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}/'
    try:
        with sync_playwright()as p:
            args=['--no-sandbox'];pins=os.environ.get('FORME_TLS_SPKI','')
            if pins:args.append('--ignore-certificate-errors-spki-list='+pins)
            options=dict(headless=True,args=args)
            if os.environ.get('FORME_CHROMIUM_EXECUTABLE'):options['executable_path']=os.environ['FORME_CHROMIUM_EXECUTABLE']
            browser=p.chromium.launch(**options)
            for kind in ['progress','nutrition']:
                for language in ['bg','en','de']:
                    for width in [390,1280]:
                        c=browser.new_context(bypass_csp=False,viewport=dict(width=width,height=900),is_mobile=width<600,has_touch=width<600,accept_downloads=True);observe(c,kind,language)
                        page=c.new_page();label=f'{kind}-{language}-{width}'
                        run_case(page,base,kind,label+'-online');page.wait_for_function('()=>!!navigator.serviceWorker.controller')
                        c.set_offline(True);run_case(page,base,kind,label+'-offline')
                        c.close();print(label,'size/refusal/history/JSON restore online+offline passed',flush=True)
            c=browser.new_context(bypass_csp=False);observe(c,'nutrition','bg');page=c.new_page();page.goto(base+'#nutrition');page.wait_for_function('()=>!!navigator.serviceWorker.controller');before=snapshot(page)
            page.evaluate("async()=>{const c=await caches.open('forme-mobile-v0175-journal-cap2');await c.put('nutrition-journal.js?v=0175',new Response('old synthetic journal cache fixture'));const r=await navigator.serviceWorker.register('service-worker.js?qa-size-upgrade=0176',{scope:'./'});await r.update();}")
            page.wait_for_function('()=>navigator.serviceWorker.controller?.scriptURL.includes("qa-size-upgrade=0176")&&navigator.serviceWorker.controller.state==="activated"')
            for name in ['progress.js','nutrition-journal.js']:
                text=page.evaluate('async({cache,url})=>{const c=await caches.open(cache),r=await c.match(url);return r?await r.text():null;}',dict(cache=SHELL_CACHE,url=JOURNAL_URLS[name]));assert text==(ROOT/name).read_text()
            assert not page.evaluate('async()=>(await caches.keys()).includes("forme-mobile-v0175-journal-cap2")')and snapshot(page)==before
            REPORT['upgrade']=dict(oldCacheEvicted=True,newJournalBytesMatch=True,dataPreserved=True);c.close();browser.close()
        assert len(REPORT['cases'])==24 and not any(REPORT[k]for k in ['errors','csp','productionRequests']),REPORT
        REPORT['passed']=True;OUT.write_text(json.dumps(REPORT,indent=2)+'\n');print('24 online/offline size cases passed;0JS/CSP/production requests')
    finally:
        if server:server.shutdown()


if __name__=='__main__':main()
