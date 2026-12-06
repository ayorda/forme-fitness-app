"""Native File.text races: intervening edits and a newer restore/merge selection."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json,os
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('FORME_ARCHIVE_READ_REPORT',ROOT/'qa-results/archive-read.json'))
REPORT=dict(cases=[],errors=[],csp=[],productionRequests=[])
KEY='forme-progress-v1';MODES=['restore-edit','restore-restore','merge-restore','restore-merge']
SEED=r"""({language})=>{if(!['http:','https:'].includes(location.protocol)||localStorage.getItem('qa-archive-seeded'))return;
localStorage.setItem('qa-archive-seeded','true');localStorage.setItem('forme-language',language);localStorage.setItem('forme-theme','"dark"');
localStorage.setItem('forme-progress-v1',JSON.stringify({version:1,goal:{workoutsPerWeek:4,minutesPerWeek:120},sessions:[{id:'keep-base',workoutId:'mob-daily',date:'2026-11-29',minutes:12}],sets:[{id:'keep-set',exerciseId:'Handstand_Pushups',date:'2026-11-29',kind:'reps',value:6,weightKg:12.55,assistance:'Keep legacy record'}]}));
localStorage.setItem('forme-current-meal','[{"id":"rice","grams":"125"}]');localStorage.setItem('forme-saved-meals','[{"name":"Keep lunch","tag":"lunch","items":[{"id":"rice","grams":"125"}]}]');
localStorage.setItem('forme-favorites','{"exercises":["Plank","Handstand_Pushups"],"workouts":["cal-start"],"foods":["rice"]}');localStorage.setItem('forme-unrelated-fixture','keep');}"""
DELAY=r"""(()=>{if(!['http:','https:'].includes(location.protocol))return;window.qaArchivePending={};window.qaArchiveWrites=[];window.qaArchiveRemoves=[];window.qaArchiveDocument=String(Date.now())+'-'+String(Math.random());
const qaNativeText=File.prototype.text;File.prototype.text=function(){const name=this.name;return qaNativeText.call(this).then(text=>name.startsWith('delayed-')?new Promise((resolve,reject)=>{qaArchivePending[name]={text,resolve,reject};}):text);};
const qaSet=Storage.prototype.setItem,qaRemove=Storage.prototype.removeItem;Storage.prototype.setItem=function(k,v){qaArchiveWrites.push(k);return qaSet.call(this,k,v);};Storage.prototype.removeItem=function(k){qaArchiveRemoves.push(k);return qaRemove.call(this,k);};
window.qaResolveArchive=name=>{const p=qaArchivePending[name];delete qaArchivePending[name];p.resolve(p.text);};})();"""

class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass

def observe(c,language):
    c.add_init_script('('+SEED+')('+json.dumps(dict(language=language))+')');c.add_init_script(DELAY)
    c.expose_binding('qaArchiveViolation',lambda source,d:REPORT['csp'].append(d))
    c.add_init_script('document.addEventListener("securitypolicyviolation",e=>void qaArchiveViolation(e.effectiveDirective));')
    for host in ['identitytoolkit.googleapis.com','securetoken.googleapis.com','firestore.googleapis.com']:
        c.route('https://'+host+'/**',lambda r:(REPORT['productionRequests'].append(r.request.url),r.abort())[-1])
    c.on('page',lambda p:p.on('pageerror',lambda e:REPORT['errors'].append(str(e))))

def snapshot(page):
    return page.evaluate('()=>{const s=FORME_BOOTSTRAP.workspace.storage;return Object.fromEntries(FORME_BACKUP.keys.map(k=>[k,s.getItem(k)]));}')

def make_archive(page,marker):
    return page.evaluate('''marker=>{const a=JSON.parse(FORME_BACKUP.exportData(FORME_BOOTSTRAP.workspace.storage)),p=JSON.parse(a.data['forme-progress-v1']);p.sessions=[{id:'archive-'+marker,workoutId:marker==='A'?'cal-start':'yoga-flow',date:marker==='A'?'2026-11-27':'2026-11-28',minutes:marker==='A'?17:19}];p.goal={workoutsPerWeek:marker==='A'?5:2,minutesPerWeek:marker==='A'?150:60};a.data['forme-progress-v1']=JSON.stringify(p);if(!FORME_BACKUP.validate(a))throw Error('fixture');return JSON.stringify(a);}''',marker)

def choose(page,kind,name,text):
    page.locator('#backup-merge-file'if kind=='merge'else'#backup-file').set_input_files(dict(name=name,mimeType='application/json',buffer=text.encode()))

def run_case(page,base,mode,label,width,reproduce=False):
    page.goto(base+'#progress',wait_until='domcontentloaded');page.locator('#log-workout-id').wait_for()
    before=snapshot(page);a=make_archive(page,'A');b=make_archive(page,'B');older='merge'if mode.startswith('merge-')else'restore'
    choose(page,older,'delayed-A.json',a);page.wait_for_function('()=>!!qaArchivePending["delayed-A.json"]')
    if mode=='restore-edit':
        page.locator('#log-workout-id').select_option('yoga-flow');page.locator('#log-workout-date').fill('2026-12-05');page.locator('#log-workout-minutes').fill('15');page.locator('[data-action="progress-workout"]').click()
        latest=snapshot(page);assert len(json.loads(latest[KEY])['sessions'])==2
    else:
        newer='merge'if mode.endswith('-merge')else'restore';choose(page,newer,'latest-B.json',b)
        page.wait_for_function('()=>JSON.parse(FORME_BOOTSTRAP.workspace.storage.getItem("forme-progress-v1")).sessions.some(s=>s.id==="archive-B")')
        latest=snapshot(page)
    page.evaluate('()=>{qaArchiveWrites=[];qaArchiveRemoves=[];}')
    if reproduce:
        page.evaluate('qaResolveArchive("delayed-A.json")')
        page.wait_for_function('()=>JSON.parse(FORME_BOOTSTRAP.workspace.storage.getItem("forme-progress-v1")).sessions.some(s=>s.id==="archive-A")')
        after=snapshot(page);assert after!=latest
        REPORT['cases'].append(dict(label=label,mode=mode,nativeFileTextDelayed=True,staleArchiveApplied=True,beforeIDs=[s['id']for s in json.loads(latest[KEY])['sessions']],afterIDs=[s['id']for s in json.loads(after[KEY])['sessions']],interveningEditLost=mode=='restore-edit',newerSelectionLost=mode in ['restore-restore','restore-merge'],olderMergeAddedUnexpected=mode=='merge-restore'));return
    if mode=='restore-edit':
        instance=page.evaluate('qaArchiveDocument');page.evaluate('qaResolveArchive("delayed-A.json")')
        error=page.evaluate('()=>FORME_LOCALE_CONTENT.translateText("backup.changed",FORME_I18N.create(FORME_BOOTSTRAP.workspace.storage).getLanguage())')
        page.wait_for_function('t=>document.querySelector("#toast").classList.contains("show")&&document.querySelector("#toast").textContent===t',arg=error)
        assert snapshot(page)==latest and not page.evaluate('qaArchiveWrites.length+qaArchiveRemoves.length')
        page.wait_for_timeout(650);assert page.evaluate('qaArchiveDocument')==instance and snapshot(page)==latest
        if label=='restore-edit-bg-390-online':page.screenshot(path=str(OUT.parent/'archive-read-mobile.png'))
    else:
        with page.expect_navigation(wait_until='domcontentloaded'):
            page.evaluate('qaResolveArchive("delayed-A.json")');page.wait_for_timeout(40)
            assert snapshot(page)==latest and not page.evaluate('qaArchiveWrites.length+qaArchiveRemoves.length')
        page.locator('#log-workout-id').wait_for();assert snapshot(page)==latest
    assert page.evaluate('localStorage.getItem("forme-unrelated-fixture")')=='keep'and page.evaluate('document.documentElement.scrollWidth<=innerWidth')and page.evaluate('innerWidth')<=width+1
    # Actual current-data download and a fresh selection prove refusal does not block retry.
    with page.expect_download()as info:page.locator('[data-action="backup-export"]').click()
    path=OUT.parent/'archive-read-downloads'/(label+'.json');path.parent.mkdir(parents=True,exist_ok=True);info.value.save_as(path)
    archive=json.loads(path.read_text());assert page.evaluate('(a)=>FORME_BACKUP.validate(a)',archive)and archive['data'][KEY]==latest[KEY]
    with page.expect_navigation(wait_until='domcontentloaded'):page.locator('#backup-file').set_input_files(str(path))
    page.locator('#log-workout-id').wait_for();assert snapshot(page)==latest
    REPORT['cases'].append(dict(label=label,mode=mode,nativeFileTextDelayed=True,staleReadNoWrites=True,interveningEditKept=mode=='restore-edit',newerSelectionKept=mode!='restore-edit',currentDataRoundtrip=True,actualJSONImports=1 if mode in ['restore-edit','restore-merge']else 2,actualJSONMerges=1 if mode=='restore-merge'else 0,reload=True))

def main():
    OUT.parent.mkdir(exist_ok=True,parents=True);server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)));Thread(target=server.serve_forever,daemon=True).start()
    base=os.environ.get('FORME_ARCHIVE_READ_BASE',f'http://127.0.0.1:{server.server_port}/');reproduce=os.environ.get('FORME_ARCHIVE_READ_REPRO')=='1';args=['--no-sandbox'];pins=os.environ.get('FORME_TLS_SPKI','')
    if pins:args.append('--ignore-certificate-errors-spki-list='+pins)
    try:
        with sync_playwright()as pw:
            browser=pw.chromium.launch(headless=True,executable_path=os.environ.get('FORME_CHROMIUM_EXECUTABLE')or None,args=args)
            for mode in MODES:
                for language in (['bg']if reproduce else['bg','en','de']):
                    for width in ([390]if reproduce else[390,1280]):
                        for offline in ([False]if reproduce else[False,True]):
                            label=f'{mode}-{language}-{width}-'+('offline'if offline else'online')
                            c=browser.new_context(viewport=dict(width=width,height=900),is_mobile=width<600,has_touch=width<600,accept_downloads=True,bypass_csp=False,service_workers='allow'if offline else'block',timezone_id='Europe/Berlin');observe(c,language);page=c.new_page()
                            if offline:
                                page.goto(base+'#progress',wait_until='domcontentloaded');page.locator('#log-workout-id').wait_for();page.wait_for_function('()=>!!navigator.serviceWorker.controller');c.set_offline(True)
                            run_case(page,base,mode,label,width,reproduce);c.close();print(label+(' reproduced'if reproduce else' freshness/refusal/retry/JSON passed'),flush=True)
            browser.close()
        assert len(REPORT['cases'])==(4 if reproduce else 48)and not any(REPORT[k]for k in ['errors','csp','productionRequests']),REPORT
        REPORT.update(passed=not reproduce,reproductionOnly=reproduce)
    finally:server.shutdown();OUT.write_text(json.dumps(REPORT,ensure_ascii=False,indent=2)+'\n')

if __name__=='__main__':main()
