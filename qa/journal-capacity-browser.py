"""Synthetic journal limits through real add/delete/export controls, online/offline.

No production account, upload or personal records are accessed.
"""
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
OUT=Path(os.environ.get('FORME_JOURNAL_REPORT',ROOT/'qa-results/journal-capacity.json'))
SHELL_CACHE=re.search(r"const CACHE = '([^']+)'",(ROOT/'service-worker.js').read_text())[1]
JOURNAL_URLS={name:re.search(r'src="('+re.escape(name)+r'(?:\?v=\d+)?)"',(ROOT/'index.html').read_text())[1]for name in ['progress.js','nutrition-journal.js']}
REPORT=dict(cases=[],errors=[],csp=[],productionRequests=[],upgrade=None)
SEED="""()=>{if(!['http:','https:'].includes(location.protocol)||localStorage.getItem('qa-journal-seeded'))return;
localStorage.setItem('qa-journal-seeded','true');
const sessions=[],entries=[];
for(let n=0;n<4999;n++){
sessions.push({id:'s-'+n,workoutId:'cal-start',date:'2020-01-01',minutes:12});
entries.push({id:'n-'+n,date:'2020-01-01',name:'Meal '+n,items:[{id:'rice',grams:'100'}]});
}
localStorage.setItem('forme-progress-v1',JSON.stringify({version:1,goal:{workoutsPerWeek:3,minutesPerWeek:90},sessions,sets:[{id:'legacy-set',exerciseId:'Handstand_Pushups',date:'2020-01-01',kind:'reps',value:8}]}));
localStorage.setItem('forme-nutrition-v1',JSON.stringify({version:1,goal:{kcal:2000,protein:100},entries}));
localStorage.setItem('forme-favorites',JSON.stringify({exercises:['Plank','Handstand_Pushups'],workouts:['cal-start'],foods:['rice']}));
localStorage.setItem('forme-unrelated-fixture','keep');
}"""


class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass


def observe(c):
    c.add_init_script('('+SEED+')()')
    c.add_init_script('window.qaJournalCsp=[];document.addEventListener("securitypolicyviolation",e=>qaJournalCsp.push(e.effectiveDirective));')
    for host in ['identitytoolkit.googleapis.com','securetoken.googleapis.com','firestore.googleapis.com']:
        c.route('https://'+host+'/**',lambda route:(REPORT['productionRequests'].append(route.request.url),route.abort())[-1])
    c.on('page',lambda p:p.on('pageerror',lambda e:REPORT['errors'].append(str(e))))


def snapshot(page):
    return page.evaluate('()=>{const s=FORME_BOOTSTRAP.workspace.storage;return Object.fromEntries(FORME_BACKUP.keys.map(k=>[k,s.getItem(k)]));}')


def translated(page,key):
    return page.evaluate('(key)=>FORME_LOCALE_CONTENT.translateText(key,FORME_I18N.create(FORME_BOOTSTRAP.workspace.storage).getLanguage())',key)


def log_workout(page):
    page.locator('#log-workout-id').select_option('yoga-flow')
    page.locator('#log-workout-date').fill('2026-12-01')
    page.locator('#log-workout-minutes').fill('15')
    page.locator('[data-action="progress-workout"]').click()


def clear_toast(page):
    page.evaluate('()=>{const t=document.querySelector("#toast");t.textContent="";t.classList.remove("show");}')


def refused(page,action,key):
    before=snapshot(page);clear_toast(page);action()
    expected=translated(page,key);assert expected and isinstance(expected,str)
    page.wait_for_function('t=>document.querySelector("#toast").classList.contains("show")&&document.querySelector("#toast").textContent===t',arg=expected)
    assert snapshot(page)==before


def check_records(page):
    values=snapshot(page);progress=json.loads(values['forme-progress-v1']);nutrition=json.loads(values['forme-nutrition-v1'])
    assert len(progress['sessions'])==5000 and len(nutrition['entries'])==5000
    assert all(x['id']=='s-'+str(n) and x['date']=='2020-01-01' and x['workoutId']=='cal-start' and x['minutes']==12 for n,x in enumerate(progress['sessions'][:4999]))
    assert all(x['id']=='n-'+str(n) and x['date']=='2020-01-01' and x['name']=='Meal '+str(n) and x['items']==[dict(id='rice',grams='100')] for n,x in enumerate(nutrition['entries'][:4999]))
    assert progress['sessions'][-1]['workoutId']=='yoga-flow' and progress['sessions'][-1]['date']=='2026-12-01'
    assert nutrition['entries'][-1]['items']==[dict(id='rice',grams='100')]
    assert progress['sets']==[dict(id='legacy-set',exerciseId='Handstand_Pushups',date='2020-01-01',kind='reps',value=8)]
    assert 'Handstand_Pushups'in json.loads(values['forme-favorites'])['exercises']
    assert page.evaluate('localStorage.getItem("forme-unrelated-fixture")')=='keep'
    return values,progress,nutrition


def run_case(page,base,label,first):
    page.goto(base+'#progress',wait_until='domcontentloaded');page.locator('#log-workout-id').wait_for()
    if first:
        log_workout(page)
        assert len(json.loads(snapshot(page)['forme-progress-v1'])['sessions'])==5000
    refused(page,lambda:log_workout(page),'progress.invalidSet')
    session=json.loads(snapshot(page)['forme-progress-v1'])['sessions'][-1]
    page.locator('[data-action="progress-remove"][data-id="'+session['id']+'"]').click()
    assert len(json.loads(snapshot(page)['forme-progress-v1'])['sessions'])==4999
    log_workout(page)
    page.goto(base+'#nutrition',wait_until='domcontentloaded')
    add=lambda:page.locator('[data-action="quick-log-food"][data-id="rice"]').click()
    if first:
        add();assert len(json.loads(snapshot(page)['forme-nutrition-v1'])['entries'])==5000
    refused(page,add,'journal.invalid')
    entry=json.loads(snapshot(page)['forme-nutrition-v1'])['entries'][-1]
    page.locator('#food-tab-journal').click()
    page.locator('[data-action="journal-remove"][data-id="'+entry['id']+'"]').click()
    assert len(json.loads(snapshot(page)['forme-nutrition-v1'])['entries'])==4999
    page.locator('#food-tab-library').click();add()
    before=snapshot(page);page.reload(wait_until='domcontentloaded');page.locator('#food-tab-library').wait_for()
    assert snapshot(page)==before
    values,progress,nutrition=check_records(page)
    page.goto(base+'#progress',wait_until='domcontentloaded')
    with page.expect_download()as info:page.locator('[data-action="backup-export"]').click()
    path=OUT.parent/'journal-downloads'/(label+'.json');path.parent.mkdir(parents=True,exist_ok=True);info.value.save_as(path)
    archive=json.loads(path.read_text());assert page.evaluate('(a)=>FORME_BACKUP.validate(a)',archive)
    assert json.loads(archive['data']['forme-progress-v1'])==progress and json.loads(archive['data']['forme-nutrition-v1'])==nutrition
    assert snapshot(page)==values
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    REPORT['csp']+=page.evaluate('qaJournalCsp')
    REPORT['cases'].append(dict(label=label,sessions=5000,nutritionEntries=5000,overflowRefused=True,allExistingRecordsKept=True,removeAndRetry=True,reloadRetained=True,actualJSONRestorable=True,legacyHistoryKept=True,archiveSHA256=hashlib.sha256(path.read_bytes()).hexdigest()))


def main():
    OUT.parent.mkdir(parents=True,exist_ok=True);server=None;base=os.environ.get('FORME_JOURNAL_BASE')
    if not base:
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}/'
    try:
        with sync_playwright()as p:
            args=['--no-sandbox'];pins=os.environ.get('FORME_TLS_SPKI','')
            if pins:args.append('--ignore-certificate-errors-spki-list='+pins)
            options=dict(headless=True,args=args)
            if os.environ.get('FORME_CHROMIUM_EXECUTABLE'):options['executable_path']=os.environ['FORME_CHROMIUM_EXECUTABLE']
            browser=p.chromium.launch(**options)
            for language in ['bg','en','de']:
                for theme in ['dark','light']:
                    for width in [320,390,1280]:
                        c=browser.new_context(bypass_csp=False,viewport=dict(width=width,height=900),is_mobile=width<600,has_touch=width<600,accept_downloads=True);observe(c)
                        c.add_init_script('if(["http:","https:"].includes(location.protocol)){localStorage.setItem("forme-language",'+json.dumps(language)+');localStorage.setItem("forme-theme",JSON.stringify('+json.dumps(theme)+'));}')
                        page=c.new_page();label=f'{language}-{theme}-{width}'
                        run_case(page,base,label+'-online',True);page.wait_for_function('()=>!!navigator.serviceWorker.controller')
                        c.set_offline(True);run_case(page,base,label+'-offline',False)
                        c.close();print(label,'journals/refusal/removal/retry/export online+offline passed',flush=True)
            c=browser.new_context(bypass_csp=False);observe(c);page=c.new_page();page.goto(base+'#progress');page.wait_for_function('()=>!!navigator.serviceWorker.controller');before=snapshot(page)
            page.evaluate("async()=>{const c=await caches.open('forme-mobile-v0174-safe-merge1');await c.put('progress.js',new Response('old synthetic journal cache fixture'));const r=await navigator.serviceWorker.register('service-worker.js?qa-journal-upgrade=0175',{scope:'./'});await r.update();}")
            page.wait_for_function('()=>navigator.serviceWorker.controller?.scriptURL.includes("qa-journal-upgrade=0175")&&navigator.serviceWorker.controller.state==="activated"')
            for name in ['progress.js','nutrition-journal.js']:
                text=page.evaluate('async({cache,url})=>{const c=await caches.open(cache),r=await c.match(url);return r?await r.text():null;}',dict(cache=SHELL_CACHE,url=JOURNAL_URLS[name]))
                assert text==(ROOT/name).read_text()
            assert not page.evaluate('async()=>(await caches.keys()).includes("forme-mobile-v0174-safe-merge1")') and snapshot(page)==before
            REPORT['csp']+=page.evaluate('qaJournalCsp');REPORT['upgrade']=dict(oldCacheEvicted=True,newJournalBytesMatch=True,dataPreserved=True);c.close();browser.close()
        assert len(REPORT['cases'])==36 and not REPORT['errors']and not REPORT['csp']and not REPORT['productionRequests'],REPORT
        REPORT['passed']=True;OUT.write_text(json.dumps(REPORT,indent=2)+'\n');print('36 online/offline journal cases passed;0JS/CSP/production requests')
    finally:
        if server:server.shutdown()


if __name__=='__main__':main()
