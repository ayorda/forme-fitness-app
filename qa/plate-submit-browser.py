"""Plate submission: journal rollback, retained draft, one retry and real JSON import."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json,os
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('FORME_PLATE_REPORT',ROOT/'qa-results/plate-submit.json'))
REPORT=dict(cases=[],errors=[],csp=[],productionRequests=[])
DAY='2026-12-01';NAME='Тестов обяд · Mittagessen';KEY='forme-nutrition-v1'
MODES=['create-envelope','create-mirror','edit-envelope','edit-mirror']
SEED=r"""({language,mode})=>{if(!['http:','https:'].includes(location.protocol)||localStorage.getItem('qa-plate-submit-seeded'))return;
localStorage.setItem('qa-plate-submit-seeded','true');localStorage.setItem('forme-language',language);localStorage.setItem('forme-theme','"dark"');
const entries=[{id:'keep-one',date:'2026-11-29',name:'Keep earlier day',items:[{id:'rice',grams:'75'}]},{id:'keep-two',date:'2026-11-30',name:'Keep other day',items:[{id:'oats',grams:'50'}]}];
if(mode.startsWith('edit-'))entries.push({id:'edit-target',date:'2026-12-01',name:'Original meal',items:[{id:'rice',grams:'100'},{id:'chicken',grams:'150'}]});
localStorage.setItem('forme-nutrition-v1',JSON.stringify({version:1,goal:{kcal:2200,protein:130},entries}));
localStorage.setItem('forme-current-meal','[{"id":"rice","grams":"125"},{"id":"chicken","grams":"175"}]');
localStorage.setItem('forme-saved-meals','[{"name":"Keep lunch","tag":"lunch","items":[{"id":"rice","grams":"125"}]}]');
localStorage.setItem('forme-favorites','{"exercises":["Plank","Handstand_Pushups"],"workouts":["cal-start"],"foods":["rice"]}');localStorage.setItem('forme-unrelated-fixture','keep');}"""

class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass

def observe(c,language,mode):
    c.add_init_script('('+SEED+')('+json.dumps(dict(language=language,mode=mode))+')')
    c.add_init_script('window.qaWrites=[];window.qaRemoves=[];const qaSet=Storage.prototype.setItem,qaRemove=Storage.prototype.removeItem;Storage.prototype.setItem=function(k,v){qaWrites.push(k);if(window.qaPlateFailKey&&k.endsWith(qaPlateFailKey)){if(!window.qaPlatePersistent)qaPlateFailKey=null;throw new DOMException("Synthetic quota","QuotaExceededError");}return qaSet.call(this,k,v);};Storage.prototype.removeItem=function(k){qaRemoves.push(k);return qaRemove.call(this,k);};')
    c.expose_binding('qaPlateViolation',lambda source,d:REPORT['csp'].append(d))
    c.add_init_script('document.addEventListener("securitypolicyviolation",e=>void qaPlateViolation(e.effectiveDirective));')
    for host in ['identitytoolkit.googleapis.com','securetoken.googleapis.com','firestore.googleapis.com']:
        c.route('https://'+host+'/**',lambda r:(REPORT['productionRequests'].append(r.request.url),r.abort())[-1])
    c.on('page',lambda p:p.on('pageerror',lambda e:REPORT['errors'].append(str(e))))

def snapshot(page):
    return page.evaluate('()=>{const s=FORME_BOOTSTRAP.workspace.storage;return Object.fromEntries(FORME_BACKUP.keys.map(k=>[k,s.getItem(k)]));}')

def rerender_plate(page):
    page.locator('#food-tab-saved').click();page.locator('#food-tab-meal').click()

def draft(page):
    return dict(name=page.locator('#meal-name').input_value(),date=page.locator('#meal-date').input_value(),grams=page.locator('[data-action="meal-grams"]').evaluate_all('(nodes)=>nodes.map(n=>n.value)'))

def run_case(page,base,mode,label,width,reproduce=False):
    editing=mode.startswith('edit-');failkey='forme-user-v1'if mode.endswith('envelope')else'forme-current-meal'
    page.goto(base+'#nutrition',wait_until='domcontentloaded')
    if editing:
        page.locator('#food-tab-journal').click();page.locator('#journal-date').fill(DAY);page.locator('[data-action="journal-edit"][data-id="edit-target"]').click()
        page.locator('#meal-grams-0').fill('175');page.locator('#meal-grams-1').fill('200')
    else:page.locator('#food-tab-meal').click()
    page.locator('#meal-name').fill(NAME);page.locator('#meal-date').fill(DAY)
    before=snapshot(page);original=json.loads(before[KEY]);plate=json.loads(before['forme-current-meal']);wanted=draft(page)
    assert len(plate)==2 and len(wanted['grams'])==2 and wanted['name']==NAME
    assert page.evaluate('(a)=>FORME_BACKUP.validate(a)',page.evaluate('()=>JSON.parse(FORME_BACKUP.exportData(FORME_BOOTSTRAP.workspace.storage))'))
    page.evaluate('(key)=>{qaWrites=[];qaRemoves=[];qaPlateFailKey=key;qaPlatePersistent=false;document.querySelector("#toast").textContent="";}',failkey)
    page.locator('[data-action="save-plate"]').click()
    error=page.evaluate('()=>FORME_LOCALE_CONTENT.translateText("storage.failed",FORME_I18N.create(FORME_BOOTSTRAP.workspace.storage).getLanguage())')
    page.wait_for_function('t=>document.querySelector("#toast").classList.contains("show")&&document.querySelector("#toast").textContent===t',arg=error)
    if reproduce:
        after=snapshot(page);doc=json.loads(after[KEY]);assert doc!=original and after['forme-current-meal']==before['forme-current-meal']
        rerender_plate(page);shown=draft(page);assert shown['grams']==[] and shown['name']==''
        REPORT['cases'].append(dict(label=label,mode=mode,beforeEntries=len(original['entries']),afterEntries=len(doc['entries']),persistedPlateRows=len(json.loads(after['forme-current-meal'])),shownPlateRows=len(shown['grams']),nameLost=shown['name']!=wanted['name'],journalChangedDespiteError=True,writeAttempts=page.evaluate('qaWrites')))
        return
    assert snapshot(page)==before;rerender_plate(page);assert draft(page)==wanted
    page.evaluate('(key)=>{qaPlateFailKey=key;qaPlatePersistent=true;qaWrites=[];qaRemoves=[];}',failkey)
    page.locator('[data-action="save-plate"]').click();assert snapshot(page)==before;rerender_plate(page);assert draft(page)==wanted
    page.evaluate('()=>{qaPlateFailKey=null;qaPlatePersistent=false;qaWrites=[];qaRemoves=[];}')
    page.locator('[data-action="save-plate"]').click();page.locator('#journal-date').wait_for();assert page.locator('#journal-date').input_value()==DAY
    after=snapshot(page);doc=json.loads(after[KEY]);assert doc['goal']==original['goal']and after['forme-current-meal']=='[]'and len(page.evaluate('qaWrites'))==3
    if editing:
        expected=json.loads(before[KEY]);e=next(e for e in expected['entries']if e['id']=='edit-target');e.update(date=DAY,name=NAME,items=plate);assert doc==expected
    else:
        ids={e['id']for e in original['entries']};new=[e for e in doc['entries']if e['id']not in ids];assert len(new)==1 and new[0]['date']==DAY and new[0]['name']==NAME and new[0]['items']==plate
        assert [e for e in doc['entries']if e['id']in ids]==original['entries']and len({e['id']for e in doc['entries']})==len(doc['entries'])
    oldrecords=json.loads(before['forme-user-v1'])['records'];newrecords=json.loads(after['forme-user-v1'])['records'];assert newrecords['current-meal']=='[]'
    assert {k:v for k,v in oldrecords.items()if k!='current-meal'}=={k:v for k,v in newrecords.items()if k!='current-meal'}
    for key in before:
        if key not in [KEY,'forme-current-meal','forme-user-v1']:assert after[key]==before[key],key
    assert page.locator('.journal-entry').count()==1 and page.evaluate('localStorage.getItem("forme-unrelated-fixture")')=='keep'
    page.reload(wait_until='domcontentloaded');page.locator('#food-tab-meal').click();assert page.locator('[data-action="meal-grams"]').count()==0
    page.locator('#food-tab-journal').click();page.locator('#journal-date').fill(DAY);assert snapshot(page)==after and page.locator('.journal-entry').count()==1
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')and page.evaluate('innerWidth')<=width+1
    if label=='create-envelope-bg-390-online':page.screenshot(path=str(OUT.parent/'plate-submit-mobile.png'))
    page.goto(base+'#progress',wait_until='domcontentloaded')
    with page.expect_download()as info:page.locator('[data-action="backup-export"]').click()
    file=OUT.parent/'plate-submit-downloads'/(label+'.json');file.parent.mkdir(exist_ok=True,parents=True);info.value.save_as(file);archive=json.loads(file.read_text())
    assert archive['data'][KEY]==after[KEY]and archive['data']['forme-current-meal']=='[]'and page.evaluate('(a)=>FORME_BACKUP.validate(a)',archive)
    with page.expect_navigation(wait_until='domcontentloaded'):page.locator('#backup-file').set_input_files(str(file))
    page.locator('[data-action="backup-export"]').wait_for();assert snapshot(page)==after
    REPORT['cases'].append(dict(label=label,mode=mode,rawSnapshotRestored=True,draftKeptAfterRerender=True,onceAndPersistentFailure=True,retryWithoutDuplicate=True,editTargetKept=True,otherRecordsAndGoalsKept=True,reload=True,actualJSONImport=True))

def main():
    OUT.parent.mkdir(exist_ok=True,parents=True);server=None;base=os.environ.get('FORME_PLATE_BASE');repro=bool(os.environ.get('FORME_PLATE_REPRO'))
    if not base:
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}/'
    try:
        with sync_playwright()as pw:
            args=['--no-sandbox'];pins=os.environ.get('FORME_TLS_SPKI','')
            if pins:args.append('--ignore-certificate-errors-spki-list='+pins)
            opts=dict(headless=True,args=args)
            if os.environ.get('FORME_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['FORME_CHROMIUM_EXECUTABLE']
            b=pw.chromium.launch(**opts)
            for mode in MODES:
                for language in (['bg']if repro else['bg','en','de']):
                    for width in ([390]if repro else[390,1280]):
                        for network in (['online']if repro else['online','offline']):
                            c=b.new_context(viewport=dict(width=width,height=900),is_mobile=width<600,has_touch=width<600,bypass_csp=False,accept_downloads=True,timezone_id='Europe/Budapest');observe(c,language,mode);page=c.new_page()
                            if network=='offline':
                                page.goto(base+'#progress',wait_until='domcontentloaded');page.wait_for_function('()=>!!navigator.serviceWorker.controller');c.set_offline(True)
                            label=f'{mode}-{language}-{width}-{network}';run_case(page,base,mode,label,width,repro);c.close();print(label,'reproduced'if repro else'rollback/draft/retry/JSON passed',flush=True)
            b.close()
        assert len(REPORT['cases'])==(4 if repro else 48)and not any(REPORT[k]for k in ['errors','csp','productionRequests']),REPORT
        REPORT['passed']=not repro;REPORT['reproductionOnly']=repro
    finally:
        if server:server.shutdown()
        OUT.write_text(json.dumps(REPORT,ensure_ascii=False,indent=2)+'\n')

if __name__=='__main__':main()
