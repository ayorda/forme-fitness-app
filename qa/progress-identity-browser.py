"""Typed progress identity: real JSON import, one-row deletion, Undo and quota retry."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json,os
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('FORME_IDENTITY_REPORT',ROOT/'qa-results/progress-identity.json'))
REPORT=dict(cases=[],errors=[],csp=[],productionRequests=[])
KEY='forme-progress-v1';MODES=['workout','set-reps','set-seconds']
SEED=r"""({language,mode})=>{if(!['http:','https:'].includes(location.protocol)||localStorage.getItem('qa-identity-seeded'))return;
localStorage.setItem('qa-identity-seeded','true');localStorage.setItem('forme-language',language);localStorage.setItem('forme-theme','"dark"');
const seconds=mode==='set-seconds',sessions=[{id:'keep-workout',workoutId:'yoga-flow',date:'2026-11-28',minutes:15},{id:'shared-entry',workoutId:'cal-start',date:'2026-12-01',minutes:12}],sets=[{id:'keep-set',exerciseId:'Handstand_Pushups',date:'2026-11-29',kind:'reps',value:6,weightKg:12.55,assistance:'Keep legacy record'},{id:'shared-entry',exerciseId:seconds?'Plank':'Pushups',date:'2026-12-02',kind:seconds?'seconds':'reps',value:seconds?45:8,weightKg:24.5,assistance:'Band assist'}];
localStorage.setItem('forme-progress-v1',JSON.stringify({version:1,goal:{workoutsPerWeek:4,minutesPerWeek:120},sessions,sets}));
localStorage.setItem('forme-current-meal','[{"id":"rice","grams":"125"}]');localStorage.setItem('forme-saved-meals','[{"name":"Keep lunch","tag":"lunch","items":[{"id":"rice","grams":"125"}]}]');
localStorage.setItem('forme-favorites','{"exercises":["Plank","Handstand_Pushups"],"workouts":["cal-start"],"foods":["rice"]}');localStorage.setItem('forme-unrelated-fixture','keep');}"""

class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass

def observe(c,language,mode):
    c.add_init_script('('+SEED+')('+json.dumps(dict(language=language,mode=mode))+')')
    c.add_init_script('window.qaIdentityWrites=[];const qaSet=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){qaIdentityWrites.push(k);if(window.qaIdentityFail&&k.endsWith("forme-progress-v1")){qaIdentityFail=false;throw new DOMException("Synthetic quota","QuotaExceededError");}return qaSet.call(this,k,v);};')
    c.expose_binding('qaIdentityViolation',lambda source,d:REPORT['csp'].append(d))
    c.add_init_script('document.addEventListener("securitypolicyviolation",e=>void qaIdentityViolation(e.effectiveDirective));')
    for host in ['identitytoolkit.googleapis.com','securetoken.googleapis.com','firestore.googleapis.com']:
        c.route('https://'+host+'/**',lambda r:(REPORT['productionRequests'].append(r.request.url),r.abort())[-1])
    c.on('page',lambda p:p.on('pageerror',lambda e:REPORT['errors'].append(str(e))))

def snapshot(page):
    return page.evaluate('()=>{const s=FORME_BOOTSTRAP.workspace.storage;return Object.fromEntries(FORME_BACKUP.keys.map(k=>[k,s.getItem(k)]));}')

def archive_roundtrip(page,label,folder):
    before=snapshot(page)
    with page.expect_download()as info:page.locator('[data-action="backup-export"]').click()
    path=OUT.parent/folder/(label+'.json');path.parent.mkdir(parents=True,exist_ok=True);info.value.save_as(path)
    archive=json.loads(path.read_text());assert page.evaluate('(a)=>FORME_BACKUP.validate(a)',archive)
    assert archive['data'][KEY]==before[KEY]
    with page.expect_navigation(wait_until='domcontentloaded'):page.locator('#backup-file').set_input_files(str(path))
    page.locator('#log-workout-id').wait_for();assert snapshot(page)==before

def run_case(page,base,mode,label,width,reproduce=False):
    page.goto(base+'#progress',wait_until='domcontentloaded');page.locator('#log-workout-id').wait_for()
    archive_roundtrip(page,label,'identity-seed-downloads')
    before=snapshot(page);original=json.loads(before[KEY]);assert original['sessions'][-1]['id']==original['sets'][-1]['id']=='shared-entry'
    selected='sessions'if mode=='workout'else'sets';other='sets'if selected=='sessions'else'sessions'
    page.locator('[data-action="progress-filter"][data-view="'+('workout'if mode=='workout'else'set')+'"]').click()
    button=page.locator('[data-action="progress-remove"][data-id="shared-entry"]');assert button.count()==1
    if reproduce:
        button.click();removed=json.loads(snapshot(page)[KEY]);assert len(removed['sessions'])==1 and len(removed['sets'])==1
        page.locator('[data-action="progress-undo-remove"]').click();restored=json.loads(snapshot(page)[KEY]);assert len(restored['sessions'])==2 and len(restored['sets'])==1
        REPORT['cases'].append(dict(label=label,mode=mode,validArchiveActuallyImported=True,removedSessions=1,removedSets=1,undoRestoredSession=True,undoLostSet=True));return
    assert button.get_attribute('data-type')==('workout'if mode=='workout'else'set')
    page.evaluate('()=>{qaIdentityFail=true;qaIdentityWrites=[];}');button.click();assert snapshot(page)==before and len(page.evaluate('qaIdentityWrites'))==1
    button.click();removed=snapshot(page);doc=json.loads(removed[KEY]);assert len(doc[selected])==1 and doc[selected]==original[selected][:-1]and doc[other]==original[other]and doc['goal']==original['goal']
    undo=page.locator('[data-action="progress-undo-remove"]');undo.wait_for()
    page.evaluate('()=>{qaIdentityFail=true;qaIdentityWrites=[];}');undo.click();assert snapshot(page)==removed and len(page.evaluate('qaIdentityWrites'))==1;undo.wait_for()
    undo.click();after=snapshot(page);assert json.loads(after[KEY])==original
    for key in before:
        if key!=KEY:assert after[key]==before[key],key
    assert page.evaluate('localStorage.getItem("forme-unrelated-fixture")')=='keep'
    assert page.locator('[data-action="progress-remove"][data-id="shared-entry"]').count()==1
    page.reload(wait_until='domcontentloaded');page.locator('#log-workout-id').wait_for();assert snapshot(page)==after
    assert page.locator('[data-action="progress-remove"][data-id="shared-entry"]').count()==2
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')and page.evaluate('innerWidth')<=width+1
    if label=='set-reps-bg-390-online':page.screenshot(path=str(OUT.parent/'progress-identity-mobile.png'))
    archive_roundtrip(page,label,'identity-downloads');assert json.loads(snapshot(page)[KEY])==original
    REPORT['cases'].append(dict(label=label,mode=mode,validArchiveActuallyImported=True,typedRemoveOnlyOne=True,oppositeCollectionKeptWithSameID=True,failedRemoveNoChange=True,failedUndoKeptSnapshot=True,retryRestoredTarget=True,originalIDsFieldsGoalsKept=True,reload=True,actualJSONImports=2))

def main():
    OUT.parent.mkdir(exist_ok=True,parents=True);server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)));Thread(target=server.serve_forever,daemon=True).start()
    base=os.environ.get('FORME_IDENTITY_BASE',f'http://127.0.0.1:{server.server_port}/');reproduce=os.environ.get('FORME_IDENTITY_REPRO')=='1';args=['--no-sandbox'];pins=os.environ.get('FORME_TLS_SPKI','')
    if pins:args.append('--ignore-certificate-errors-spki-list='+pins)
    try:
        with sync_playwright()as pw:
            browser=pw.chromium.launch(headless=True,executable_path=os.environ.get('FORME_CHROMIUM_EXECUTABLE')or None,args=args)
            for mode in MODES:
                for language in (['bg']if reproduce else['bg','en','de']):
                    for width in ([390]if reproduce else[390,1280]):
                        for offline in ([False]if reproduce else[False,True]):
                            label=f'{mode}-{language}-{width}-'+('offline'if offline else'online')
                            c=browser.new_context(viewport=dict(width=width,height=900),is_mobile=width<600,has_touch=width<600,accept_downloads=True,bypass_csp=False,service_workers='allow'if offline else'block',timezone_id='Europe/Budapest');observe(c,language,mode);page=c.new_page()
                            if offline:
                                page.goto(base+'#progress',wait_until='domcontentloaded');page.locator('#log-workout-id').wait_for();page.wait_for_function('()=>!!navigator.serviceWorker.controller');c.set_offline(True)
                            run_case(page,base,mode,label,width,reproduce);c.close();print(label+(' reproduced'if reproduce else' typed removal/Undo/retry/JSON passed'),flush=True)
            browser.close()
        assert len(REPORT['cases'])==(3 if reproduce else 36)and not any(REPORT[k]for k in ['errors','csp','productionRequests']),REPORT
        REPORT.update(passed=not reproduce,reproductionOnly=reproduce)
    finally:
        server.shutdown();OUT.write_text(json.dumps(REPORT,ensure_ascii=False,indent=2)+'\n')

if __name__=='__main__':main()
