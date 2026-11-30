"""Synthetic archive -> actual CSV/JSON downloads, with CSP and offline checks.

Only harmless arithmetic formulas are used; spreadsheet evaluation is checked
separately. This test never opens a production account or changes user records.
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import csv
import hashlib
import io
import json
import os
import re
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SHELL_CACHE = re.search(r"const CACHE = '([^']+)'", (ROOT/'service-worker.js').read_text())[1]
OUT = Path(os.environ.get('FORME_CSV_REPORT', ROOT/'qa-results/csv-export.json'))
DOWNLOADS = OUT.parent/'csv-downloads'
NAMES = ['\0=1+1', '\x01+1+1', '\n=1+1', ' \0@SUM(1)', '\ufeff-1+1', 'Обяд, "Protein"\n2026']
DATE = '2026-11-30'
INCOMING = {'app':'FORME','version':1,'data':{'forme-nutrition-v1':json.dumps({'version':1,'goal':{'kcal':2000,'protein':100},'entries':[{'id':f'csv-risk-{n}','date':DATE,'name':name,'items':[{'id':'rice','grams':'150'}]} for n,name in enumerate(NAMES)]})}}
REPORT = dict(cases=[],errors=[],csp=[],productionRequests=[],upgrade=None)
SEED = """()=>{if(localStorage.getItem('qa-csv-seeded'))return;
localStorage.setItem('qa-csv-seeded','true');
localStorage.setItem('forme-favorites',JSON.stringify({exercises:['Plank','Handstand_Pushups'],workouts:['cal-start'],foods:['rice']}));
localStorage.setItem('forme-progress-v1',JSON.stringify({version:1,goal:{workoutsPerWeek:3,minutesPerWeek:90},sessions:[{id:'csv-existing-session',date:'2026-11-30',workoutId:'cal-start',minutes:12}],sets:[{id:'csv-existing-set',date:'2026-11-30',exerciseId:'Handstand_Pushups',kind:'reps',value:8,weightKg:12.55,assistance:'normal band'}]}));
localStorage.setItem('forme-nutrition-v1',JSON.stringify({version:1,goal:{kcal:2000,protein:100},entries:[{id:'csv-existing-meal',date:'2026-11-30',name:'Existing meal',items:[{id:'oats',grams:'80'}]}]}));
localStorage.setItem('forme-unrelated-fixture','keep');
}"""


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass


def snapshot(page):
    return page.evaluate("""()=>{const s=FORME_BOOTSTRAP.workspace.storage;return Object.fromEntries(FORME_BACKUP.keys.map(k=>[k,s.getItem(k)]));}""")


def download(page, action, filename):
    with page.expect_download() as info:
        page.locator(f'[data-action="{action}"]').click()
    path=DOWNLOADS/filename
    info.value.save_as(path)
    assert not info.value.failure()
    return path


def exports(page, label):
    before=snapshot(page)
    csvpath=download(page,'backup-export-csv',label+'.csv')
    raw=csvpath.read_bytes();assert raw.startswith(b'\xef\xbb\xbf')
    rows=list(csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline='')))
    assert rows[0]==['date','type','name','metric','value','kcal','protein_g','carbs_g','fat_g','fiber_g','weight_kg','assistance']
    assert all(len(row)==12 for row in rows)
    names=[row[2]for row in rows[1:]if row[1]=='nutrition']
    for n,name in enumerate(NAMES):assert ("'"+name if n<5 else name) in names,(name,names)
    assert 'Existing meal' in names and len(names)==7
    for row in rows[1:]:
        if row[1]=='nutrition':
            for value in row[4:10]:assert float(value)>=0
        elif row[1]=='workout':assert row[4]=='12'
        elif row[1]=='set':assert row[4]=='8' and row[10:] == ['12.55','normal band']
    jsonpath=download(page,'backup-export',label+'.json')
    archive=json.loads(jsonpath.read_text());nutrition=json.loads(archive['data']['forme-nutrition-v1'])
    for n,name in enumerate(NAMES):assert next(e for e in nutrition['entries']if e['id']==f'csv-risk-{n}')['name']==name
    progress=json.loads(archive['data']['forme-progress-v1'])
    assert progress['sessions'][0]['id']=='csv-existing-session' and progress['sets'][0]['exerciseId']=='Handstand_Pushups'
    assert snapshot(page)==before and page.evaluate('localStorage.getItem("forme-unrelated-fixture")')=='keep'
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    REPORT['cases'].append(dict(label=label,rows=len(rows)-1,formulaLikeNamesProtected=5,normalMultilineNamePreserved=True,numericCellsPreserved=True,jsonNamesUnchanged=True,existingDataPreserved=True,csvSha256=hashlib.sha256(raw).hexdigest()))


def main():
    OUT.parent.mkdir(parents=True,exist_ok=True);DOWNLOADS.mkdir(parents=True,exist_ok=True)
    server=None;base=os.environ.get('FORME_CSV_BASE')
    if not base:
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)))
        Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}/'
    try:
        with sync_playwright() as p:
            args=['--no-sandbox'];pins=os.environ.get('FORME_TLS_SPKI','')
            if pins:args.append('--ignore-certificate-errors-spki-list='+pins)
            options=dict(headless=True,args=args)
            if os.environ.get('FORME_CHROMIUM_EXECUTABLE'):options['executable_path']=os.environ['FORME_CHROMIUM_EXECUTABLE']
            browser=p.chromium.launch(**options)
            for lang in ['bg','en','de']:
                for theme in ['dark','light']:
                    for width in [320,390,1280]:
                        c=browser.new_context(bypass_csp=False,viewport=dict(width=width,height=900),is_mobile=width<600,has_touch=width<600,accept_downloads=True)
                        c.add_init_script('('+SEED+')()')
                        c.add_init_script('localStorage.setItem("forme-language",'+json.dumps(lang)+');localStorage.setItem("forme-theme",JSON.stringify('+json.dumps(theme)+'));window.qaCsvCsp=[];document.addEventListener("securitypolicyviolation",e=>qaCsvCsp.push(e.effectiveDirective));')
                        for host in ['identitytoolkit.googleapis.com','securetoken.googleapis.com','firestore.googleapis.com']:
                            c.route('https://'+host+'/**',lambda route:(REPORT['productionRequests'].append(route.request.url),route.abort())[-1])
                        page=c.new_page();page.on('pageerror',lambda error:REPORT['errors'].append(str(error)))
                        page.goto(base+'#progress',wait_until='domcontentloaded')
                        page.wait_for_function('()=>!!navigator.serviceWorker.controller')
                        with page.expect_navigation(wait_until='domcontentloaded'):
                            page.locator('#backup-merge-file').set_input_files(dict(name='synthetic-csv-review.json',mimeType='application/json',buffer=json.dumps(INCOMING).encode()))
                        page.locator('[data-action="backup-export-csv"]').wait_for()
                        label=f'{lang}-{theme}-{width}'
                        exports(page,label+'-online');REPORT['csp']+=page.evaluate('qaCsvCsp')
                        c.set_offline(True);page.reload(wait_until='domcontentloaded')
                        page.locator('[data-action="backup-export-csv"]').wait_for()
                        exports(page,label+'-offline');REPORT['csp']+=page.evaluate('qaCsvCsp')
                        c.close();print(label,'online/offline downloads and data passed',flush=True)
            # Seed the previous unversioned core cache, then exercise real activation.
            c=browser.new_context(bypass_csp=False)
            c.add_init_script('('+SEED+')()')
            c.add_init_script('window.qaCsvCsp=[];document.addEventListener("securitypolicyviolation",e=>qaCsvCsp.push(e.effectiveDirective));')
            for host in ['identitytoolkit.googleapis.com','securetoken.googleapis.com','firestore.googleapis.com']:
                c.route('https://'+host+'/**',lambda route:(REPORT['productionRequests'].append(route.request.url),route.abort())[-1])
            page=c.new_page();page.on('pageerror',lambda error:REPORT['errors'].append(str(error)));page.goto(base+'#progress')
            page.wait_for_function('()=>!!navigator.serviceWorker.controller')
            before=snapshot(page)
            page.evaluate("""async()=>{const c=await caches.open('forme-mobile-v0172-videos34');await c.put('core.js',new Response('retired synthetic core cache fixture'));const r=await navigator.serviceWorker.register('service-worker.js?qa-csv-upgrade=0173',{scope:'./'});await r.update();}""")
            page.wait_for_function('()=>navigator.serviceWorker.controller?.scriptURL.includes("qa-csv-upgrade=0173")&&navigator.serviceWorker.controller.state==="activated"')
            upgrade=page.evaluate("""async shellCache=>{const names=await caches.keys();const response=await(await caches.open(shellCache)).match('core.js?v=0173');return {oldShell:names.includes('forme-mobile-v0172-videos34'),newCore:!!response,text:response?await response.text():''};}""",SHELL_CACHE)
            assert not upgrade['oldShell'] and upgrade['newCore'] and upgrade['text']==(ROOT/'core.js').read_text(), {k:v for k,v in upgrade.items() if k!='text'}
            assert snapshot(page)==before
            REPORT['csp']+=page.evaluate('qaCsvCsp')
            REPORT['upgrade']=dict(seededOldCacheEvicted=True,versionedCoreMatchesLocal=True,userDataPreserved=True)
            c.close();browser.close()
        assert len(REPORT['cases'])==36 and not REPORT['errors'] and not REPORT['csp'] and not REPORT['productionRequests'],REPORT
        REPORT['passed']=True;OUT.write_text(json.dumps(REPORT,ensure_ascii=False,indent=2)+'\n')
        print('36 online/offline export cases passed; 0 JS/CSP/production requests')
    finally:
        if server:server.shutdown()


if __name__=='__main__':main()
