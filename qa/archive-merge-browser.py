"""Synthetic JSON merge at capacity through the real UI, online and offline.

No production accounts, uploads or user records are accessed.
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from datetime import date,timedelta
import hashlib
import json
import os
import re
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('FORME_MERGE_REPORT',ROOT/'qa-results/archive-merge.json'))
SHELL_CACHE=re.search(r"const CACHE = '([^']+)'",(ROOT/'service-worker.js').read_text())[1]
BACKUP_URL=re.search(r'src="(backup\.js(?:\?v=\d+)?)"',(ROOT/'index.html').read_text())[1]
REPORT=dict(cases=[],errors=[],csp=[],productionRequests=[],upgrade=None)
SEED="""()=>{if(!['http:','https:'].includes(location.protocol)||localStorage.getItem('qa-merge-seeded'))return;
localStorage.setItem('qa-merge-seeded','true');
const plans={};for(let n=0;n<1999;n++)plans[new Date(Date.UTC(2020,0,n+1)).toISOString().slice(0,10)]='cal-start';
localStorage.setItem('forme-date-plans',JSON.stringify(plans));
localStorage.setItem('forme-favorites',JSON.stringify({exercises:['Plank','Handstand_Pushups'],workouts:['cal-start'],foods:['rice']}));
localStorage.setItem('forme-progress-v1',JSON.stringify({version:1,goal:{workoutsPerWeek:3,minutesPerWeek:90},sessions:[{id:'merge-session',date:'2026-11-30',workoutId:'cal-start',minutes:12}],sets:[{id:'merge-set',date:'2026-11-30',exerciseId:'Handstand_Pushups',kind:'reps',value:8}]}));
localStorage.setItem('forme-unrelated-fixture','keep');
}"""


class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass


def observe(c):
    c.add_init_script('('+SEED+')()')
    c.add_init_script('window.qaMergeCsp=[];document.addEventListener("securitypolicyviolation",e=>qaMergeCsp.push(e.effectiveDirective));')
    for host in ['identitytoolkit.googleapis.com','securetoken.googleapis.com','firestore.googleapis.com']:
        c.route('https://'+host+'/**',lambda route:(REPORT['productionRequests'].append(route.request.url),route.abort())[-1])
    c.on('page',lambda p:p.on('pageerror',lambda e:REPORT['errors'].append(str(e))))


def snapshot(page):
    return page.evaluate('()=>{const s=FORME_BOOTSTRAP.workspace.storage;return Object.fromEntries(FORME_BACKUP.keys.map(k=>[k,s.getItem(k)]));}')


def incoming(plans,with_favorite=True):
    data={'forme-date-plans':json.dumps(plans)}
    if with_favorite:data['forme-favorites']=json.dumps({'exercises':['Pushups'],'workouts':[]})
    return dict(name='synthetic-merge.json',mimeType='application/json',buffer=json.dumps({'app':'FORME','version':1,'data':data}).encode())


def refuse(page,language):
    before=snapshot(page)
    page.evaluate('()=>{const t=document.querySelector("#toast");t.textContent="";t.classList.remove("show");}')
    page.locator('#backup-merge-file').set_input_files(incoming({'2040-01-01':'yoga-flow','2040-01-02':'cal-start'}))
    # Read the actual localized error text; do not mock the merge handler.
    expected=page.evaluate('()=>FORME_LOCALE_CONTENT.translateText("backup.invalid",FORME_I18N.create(FORME_BOOTSTRAP.workspace.storage).getLanguage())')
    assert expected and isinstance(expected,str)
    page.wait_for_function('(text)=>document.querySelector("#toast").classList.contains("show")&&document.querySelector("#toast").textContent===text',arg=expected)
    assert snapshot(page)==before and page.evaluate('localStorage.getItem("forme-unrelated-fixture")')=='keep',language


def accept(page,plans):
    with page.expect_navigation(wait_until='domcontentloaded'):
        page.locator('#backup-merge-file').set_input_files(incoming(plans))
    page.locator('[data-action="backup-export"]').wait_for()


def export_check(page,label):
    before=snapshot(page)
    with page.expect_download() as info:page.locator('[data-action="backup-export"]').click()
    path=OUT.parent/'merge-downloads'/(label+'.json');path.parent.mkdir(parents=True,exist_ok=True);info.value.save_as(path)
    archive=json.loads(path.read_text());plans=json.loads(archive['data']['forme-date-plans'])
    assert len(plans)==2000 and plans['2039-01-01']=='yoga-flow'
    assert all(plans.get((date(2020,1,1)+timedelta(days=n)).isoformat())=='cal-start' for n in range(1999))
    assert plans['2020-01-01']=='cal-start' and '2040-01-01'not in plans and '2040-01-02'not in plans
    favorites=json.loads(archive['data']['forme-favorites']);assert favorites['exercises'].count('Pushups')==1 and 'Handstand_Pushups'in favorites['exercises']
    progress=json.loads(archive['data']['forme-progress-v1']);assert progress['sessions'][0]['id']=='merge-session' and progress['sets'][0]['exerciseId']=='Handstand_Pushups'
    assert snapshot(page)==before and page.evaluate('(a)=>FORME_BACKUP.validate(a)',archive)
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    REPORT['cases'].append(dict(label=label,plans=2000,overflowRefused=True,allExistingDatesPreserved=True,localConflictKept=True,duplicateMergeSafe=True,jsonRestorable=True,oldHistoryAndFavoritesKept=True,archiveSHA256=hashlib.sha256(path.read_bytes()).hexdigest()))


def main():
    OUT.parent.mkdir(parents=True,exist_ok=True);server=None;base=os.environ.get('FORME_MERGE_BASE')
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
                        page=c.new_page();page.goto(base+'#progress',wait_until='domcontentloaded');page.wait_for_function('()=>!!navigator.serviceWorker.controller')
                        refuse(page,language)
                        accept(page,{'2039-01-01':'yoga-flow'})
                        accept(page,{'2039-01-01':'cal-start'})
                        label=f'{language}-{theme}-{width}'
                        refuse(page,language);export_check(page,label+'-online');REPORT['csp']+=page.evaluate('qaMergeCsp')
                        c.set_offline(True);page.reload(wait_until='domcontentloaded');page.locator('[data-action="backup-export"]').wait_for()
                        refuse(page,language);accept(page,{'2039-01-01':'cal-start'});refuse(page,language);export_check(page,label+'-offline');REPORT['csp']+=page.evaluate('qaMergeCsp')
                        c.close();print(label,'merge/refusal/export online+offline passed',flush=True)
            c=browser.new_context(bypass_csp=False);observe(c);page=c.new_page();page.goto(base+'#progress');page.wait_for_function('()=>!!navigator.serviceWorker.controller');before=snapshot(page)
            page.evaluate("async()=>{const c=await caches.open('forme-mobile-v0173-csv-safe1');await c.put('backup.js?v=0150',new Response('old synthetic backup cache fixture'));const r=await navigator.serviceWorker.register('service-worker.js?qa-merge-upgrade=0174',{scope:'./'});await r.update();}")
            page.wait_for_function('()=>navigator.serviceWorker.controller?.scriptURL.includes("qa-merge-upgrade=0174")&&navigator.serviceWorker.controller.state==="activated"')
            result=page.evaluate("async({shellCache,url})=>{const names=await caches.keys();const r=await(await caches.open(shellCache)).match(url);return {old:names.includes('forme-mobile-v0173-csv-safe1'),text:r?await r.text():null};}",dict(shellCache=SHELL_CACHE,url=BACKUP_URL))
            assert not result['old'] and result['text']==(ROOT/'backup.js').read_text() and snapshot(page)==before
            REPORT['csp']+=page.evaluate('qaMergeCsp');REPORT['upgrade']=dict(oldCacheEvicted=True,newBackupBytesMatch=True,dataPreserved=True);c.close();browser.close()
        assert len(REPORT['cases'])==36 and not REPORT['errors']and not REPORT['csp']and not REPORT['productionRequests'],REPORT
        REPORT['passed']=True;OUT.write_text(json.dumps(REPORT,indent=2)+'\n');print('36 online/offline merge cases passed;0JS/CSP/production requests')
    finally:
        if server:server.shutdown()


if __name__=='__main__':main()
