"""Real JSON transfer followed by a native journal write before scheduled reload.

Only the existing 500ms reload callback is held to make the event order repeatable.
File reads, backup operations, journal models and UI event handlers remain real.
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json,os
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('FORME_ARCHIVE_REFRESH_REPORT',ROOT/'qa-results/archive-refresh.json'))
REPORT=dict(cases=[],errors=[],csp=[],productionRequests=[])
PROGRESS='forme-progress-v1';NUTRITION='forme-nutrition-v1'
MODES=['restore-workout','merge-workout','restore-food','merge-food']
SEED=r"""({language})=>{if(!['http:','https:'].includes(location.protocol)||localStorage.getItem('qa-refresh-seeded'))return;
localStorage.setItem('qa-refresh-seeded','true');localStorage.setItem('forme-language',language);localStorage.setItem('forme-theme','"dark"');
localStorage.setItem('forme-progress-v1',JSON.stringify({version:1,goal:{workoutsPerWeek:4,minutesPerWeek:120},sessions:[{id:'keep-base',workoutId:'mob-daily',date:'2026-11-29',minutes:12}],sets:[{id:'keep-set',exerciseId:'Handstand_Pushups',date:'2026-11-29',kind:'reps',value:6,weightKg:12.55,assistance:'Keep legacy record'}]}));
localStorage.setItem('forme-nutrition-v1',JSON.stringify({version:1,goal:{kcal:2200,protein:130},entries:[{id:'keep-food',date:'2026-11-29',name:'Keep lunch',items:[{id:'rice',grams:'125'}]}]}));
localStorage.setItem('forme-current-meal','[{"id":"rice","grams":"125"}]');localStorage.setItem('forme-saved-meals','[{"name":"Keep lunch","tag":"lunch","items":[{"id":"rice","grams":"125"}]}]');
localStorage.setItem('forme-favorites','{"exercises":["Plank","Handstand_Pushups"],"workouts":["cal-start"],"foods":["rice"]}');localStorage.setItem('forme-unrelated-fixture','keep');}"""
HOLD=r"""(()=>{if(!['http:','https:'].includes(location.protocol))return;window.qaHoldReload=true;window.qaHeldReloads=[];window.qaDocument=String(Date.now())+'-'+String(Math.random());
const qaTimer=window.setTimeout;window.setTimeout=function(fn,delay,...args){if(qaHoldReload&&delay===500&&String(fn).includes('location.reload')){qaHeldReloads.push({fn,delay});return -qaHeldReloads.length;}return qaTimer(fn,delay,...args);};
window.qaReleaseReload=()=>{qaHoldReload=false;const tasks=qaHeldReloads.splice(0);for(const t of tasks)t.fn();};})();"""

class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass

def observe(c,language):
    c.add_init_script('('+SEED+')('+json.dumps(dict(language=language))+')');c.add_init_script(HOLD)
    c.expose_binding('qaRefreshViolation',lambda source,d:REPORT['csp'].append(d))
    c.add_init_script('document.addEventListener("securitypolicyviolation",e=>void qaRefreshViolation(e.effectiveDirective));')
    for host in ['identitytoolkit.googleapis.com','securetoken.googleapis.com','firestore.googleapis.com']:
        c.route('https://'+host+'/**',lambda r:(REPORT['productionRequests'].append(r.request.url),r.abort())[-1])
    c.on('page',lambda p:p.on('pageerror',lambda e:REPORT['errors'].append(str(e))))

def snapshot(page):
    return page.evaluate('()=>{const s=FORME_BOOTSTRAP.workspace.storage;return Object.fromEntries(FORME_BACKUP.keys.map(k=>[k,s.getItem(k)]));}')

def make_archive(page):
    return page.evaluate('''()=>{const a=JSON.parse(FORME_BACKUP.exportData(FORME_BOOTSTRAP.workspace.storage)),p=JSON.parse(a.data['forme-progress-v1']),n=JSON.parse(a.data['forme-nutrition-v1']);
    p.sessions=[{id:'archive-workout',workoutId:'yoga-flow',date:'2026-11-28',minutes:19}];p.goal={workoutsPerWeek:2,minutesPerWeek:60};
    n.entries=[{id:'archive-food',date:'2026-11-28',name:'Archive meal',items:[{id:'oats',grams:'85'}]}];n.goal={kcal:1800,protein:115};
    a.data['forme-progress-v1']=JSON.stringify(p);a.data['forme-nutrition-v1']=JSON.stringify(n);if(!FORME_BACKUP.validate(a))throw Error('fixture');return JSON.stringify(a);}''')

def choose(page,kind,text):
    page.locator('#backup-merge-file'if kind=='merge'else'#backup-file').set_input_files(dict(name='current.json',mimeType='application/json',buffer=text.encode()))

def run_case(page,base,mode,label,width,reproduce=False):
    page.goto(base+'#progress',wait_until='domcontentloaded');page.locator('#log-workout-id').wait_for()
    kind,action=mode.split('-');archive=make_archive(page);choose(page,kind,archive)
    page.wait_for_function('()=>qaHeldReloads.length===1');after_transfer=snapshot(page)
    assert page.evaluate('qaHeldReloads[0].delay')==500
    assert 'archive-workout' in [s['id']for s in json.loads(after_transfer[PROGRESS])['sessions']]
    assert 'archive-food' in [s['id']for s in json.loads(after_transfer[NUTRITION])['entries']]
    if action=='workout':
        page.locator('#log-workout-id').select_option('cal-start');page.locator('#log-workout-date').fill('2026-12-06');page.locator('#log-workout-minutes').fill('17');page.locator('[data-action="progress-workout"]').click()
        key,field,imported=PROGRESS,'sessions','archive-workout'
    else:
        page.locator(('#mobile-nav'if width<600 else'#desktop-nav')+' [data-page="nutrition"]').click()
        page.locator('[data-action="quick-log-food"][data-id="rice"]').click()
        key,field,imported=NUTRITION,'entries','archive-food'
    after_edit=snapshot(page);original=json.loads(after_transfer[key]);actual=json.loads(after_edit[key]);prior=original[field];new=[x for x in actual[field]if x['id']not in [r['id']for r in prior]]
    if reproduce:
        assert imported not in [r['id']for r in actual[field]],actual
        REPORT['cases'].append(dict(label=label,mode=mode,nativeFile=True,nativeJournalWrite=True,heldExistingReloadMs=500,importedRecordLost=True,transferredIDs=[r['id']for r in prior],afterWriteIDs=[r['id']for r in actual[field]]));return
    assert len(new)==1 and actual[field][:-1]==prior,(label,actual,original)
    assert actual['goal']==original['goal']
    for k in after_transfer:
        if k!=key:assert after_edit[k]==after_transfer[k],(label,k)
    if action=='workout':assert new[0]['workoutId']=='cal-start'and new[0]['date']=='2026-12-06'and new[0]['minutes']==17 and actual['sets']==original['sets']
    else:assert new[0]['items']==[dict(id='rice',grams='100')]
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')and page.evaluate('innerWidth')<=width+1
    with page.expect_navigation(wait_until='domcontentloaded'):page.evaluate('qaReleaseReload()')
    page.locator('#app .page-heading').wait_for();assert snapshot(page)==after_edit
    # Export and real file-input restore, with its normal 500ms reload allowed.
    page.locator(('#mobile-nav'if width<600 else'#desktop-nav')+' [data-page="progress"]').click()
    with page.expect_download()as info:page.locator('[data-action="backup-export"]').click()
    path=OUT.parent/'archive-refresh-downloads'/(label+'.json');path.parent.mkdir(parents=True,exist_ok=True);info.value.save_as(path)
    result=json.loads(path.read_text());assert page.evaluate('(a)=>FORME_BACKUP.validate(a)',result)
    assert result['data'][key]==after_edit[key]
    page.evaluate('qaHoldReload=false')
    with page.expect_navigation(wait_until='domcontentloaded'):page.locator('#backup-file').set_input_files(str(path))
    page.locator('#log-workout-id').wait_for();assert snapshot(page)==after_edit
    assert page.evaluate('localStorage.getItem("forme-unrelated-fixture")')=='keep'
    if label=='restore-workout-bg-390-online':page.screenshot(path=str(OUT.parent/'archive-refresh-mobile.png'))
    REPORT['cases'].append(dict(label=label,mode=mode,nativeFile=True,nativeJournalWrite=True,heldExistingReloadMs=500,importedRecordsAndGoalsKept=True,newRecordKept=True,otherArchiveKeysExact=True,actualJSONImports=2 if kind=='restore'else 1,actualJSONMerges=1 if kind=='merge'else 0,actualJSONRoundtrip=True,reload=True))

def main():
    OUT.parent.mkdir(exist_ok=True,parents=True);server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)));Thread(target=server.serve_forever,daemon=True).start()
    base=os.environ.get('FORME_ARCHIVE_REFRESH_BASE',f'http://127.0.0.1:{server.server_port}/');reproduce=os.environ.get('FORME_ARCHIVE_REFRESH_REPRO')=='1';args=['--no-sandbox'];pins=os.environ.get('FORME_TLS_SPKI','')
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
                            run_case(page,base,mode,label,width,reproduce);c.close();print(label+(' reproduced'if reproduce else' transfer/edit/reload/JSON passed'),flush=True)
            browser.close()
        assert len(REPORT['cases'])==(4 if reproduce else 48)and not any(REPORT[k]for k in ['errors','csp','productionRequests']),REPORT
        REPORT.update(passed=not reproduce,reproductionOnly=reproduce)
    finally:server.shutdown();OUT.write_text(json.dumps(REPORT,ensure_ascii=False,indent=2)+'\n')

if __name__=='__main__':main()
