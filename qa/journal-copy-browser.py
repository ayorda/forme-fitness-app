"""Whole-day copy: native refusal, complete retry and real JSON import, not partial success."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json,os
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('FORME_COPY_REPORT',ROOT/'qa-results/journal-copy.json'))
REPORT=dict(cases=[],errors=[],csp=[],productionRequests=[])
FIXTURE=(ROOT/'qa/journal-size-fixtures.js').read_text()+'\n'+(ROOT/'qa/journal-copy-fixtures.js').read_text()
TARGET='2026-12-02';SOURCE='2026-12-01';KEY='forme-nutrition-v1'
SEED=r"""({language,mode})=>{if(!['http:','https:'].includes(location.protocol)||localStorage.getItem('qa-copy-seeded'))return;
localStorage.setItem('qa-copy-seeded','true');localStorage.setItem('forme-language',language);localStorage.setItem('forme-theme','"dark"');
localStorage.setItem('forme-nutrition-v1',JSON.stringify(journalCopyFixture(mode,journalSizeFixture)));
localStorage.setItem('forme-current-meal','[{"id":"rice","grams":"125"}]');localStorage.setItem('forme-saved-meals','[{"name":"Keep lunch","tag":"lunch","items":[{"id":"rice","grams":"125"}]}]');
localStorage.setItem('forme-favorites','{"exercises":["Plank","Handstand_Pushups"],"workouts":["cal-start"],"foods":["rice"]}');localStorage.setItem('forme-unrelated-fixture','keep');}"""

class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass

def observe(c,language,mode):
    c.add_init_script(FIXTURE+'\n('+SEED+')('+json.dumps(dict(language=language,mode=mode))+')')
    c.add_init_script('window.qaWrites=[];const qaSet=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){qaWrites.push(k);if(window.qaCopyFailOnce&&k.endsWith("forme-nutrition-v1")){qaCopyFailOnce=false;throw new DOMException("Synthetic quota","QuotaExceededError");}return qaSet.call(this,k,v);};')
    c.expose_binding('qaCopyViolation',lambda source,d:REPORT['csp'].append(d))
    c.add_init_script('document.addEventListener("securitypolicyviolation",e=>void qaCopyViolation(e.effectiveDirective));')
    for host in ['identitytoolkit.googleapis.com','securetoken.googleapis.com','firestore.googleapis.com']:
        c.route('https://'+host+'/**',lambda r:(REPORT['productionRequests'].append(r.request.url),r.abort())[-1])
    c.on('page',lambda p:p.on('pageerror',lambda e:REPORT['errors'].append(str(e))))

def snapshot(page):
    return page.evaluate('()=>{const s=FORME_BOOTSTRAP.workspace.storage;return Object.fromEntries(FORME_BACKUP.keys.map(k=>[k,s.getItem(k)]));}')

def run_case(page,base,mode,label,width,reproduce=False):
    page.goto(base+'#nutrition',wait_until='domcontentloaded');page.locator('#food-tab-journal').click();page.locator('#journal-date').fill(TARGET)
    before=snapshot(page);original=json.loads(before[KEY]);source=[e for e in original['entries']if e['date']==SOURCE]
    assert len(source)==2 and len([e for e in original['entries']if e['date']==TARGET])==0
    assert page.evaluate('(a)=>FORME_BACKUP.validate(a)',page.evaluate('()=>JSON.parse(FORME_BACKUP.exportData(FORME_BOOTSTRAP.workspace.storage))'))
    page.evaluate('(quota)=>{qaWrites=[];qaCopyFailOnce=quota;document.querySelector("#toast").textContent="";}',mode=='quota')
    page.locator('[data-action="journal-copy-prev"]').click()
    if reproduce:
        after=snapshot(page);doc=json.loads(after[KEY]);copied=[e for e in doc['entries']if e['date']==TARGET]
        assert len(copied)==1 and len(doc['entries'])==len(original['entries'])+1
        REPORT['cases'].append(dict(label=label,mode=mode,beforeCount=len(original['entries']),beforeSize=len(before[KEY]),afterCount=len(doc['entries']),afterSize=len(after[KEY]),copiedNames=[e['name']for e in copied],toast=page.locator('#toast').inner_text(),writeAttempts=page.evaluate('qaWrites')))
        return
    expected=page.evaluate('()=>FORME_LOCALE_CONTENT.translateText("storage.failed",FORME_I18N.create(FORME_BOOTSTRAP.workspace.storage).getLanguage())')
    page.wait_for_function('t=>document.querySelector("#toast").classList.contains("show")&&document.querySelector("#toast").textContent===t',arg=expected)
    assert snapshot(page)==before and len(page.evaluate('qaWrites'))==(1 if mode=='quota'else 0)
    assert page.locator('.journal-entry').count()==0
    if mode!='quota':
        page.locator('#journal-date').fill('2026-11-30');page.locator('[data-action="journal-remove"][data-id="free-room"]').click();page.locator('#journal-date').fill(TARGET)
    prior=snapshot(page);priorDoc=json.loads(prior[KEY]);oldIDs={e['id']for e in priorDoc['entries']};page.evaluate('qaWrites=[]')
    page.locator('[data-action="journal-copy-prev"]').click();after=snapshot(page);doc=json.loads(after[KEY]);new=[e for e in doc['entries']if e['id']not in oldIDs]
    assert len(new)==2 and len(page.evaluate('qaWrites'))==1 and len({e['id']for e in doc['entries']})==len(doc['entries'])
    assert [{k:e[k]for k in ['name','items']}for e in new]==[{k:e[k]for k in ['name','items']}for e in reversed(source)]
    assert all(e['date']==TARGET for e in new)and [e for e in doc['entries']if e['id']in oldIDs]==priorDoc['entries']and doc['goal']==priorDoc['goal']
    assert len(doc['entries'])<=5000 and len(after[KEY])<=2000000 and page.locator('.journal-entry').count()==2
    if mode=='count':assert len(doc['entries'])==5000
    for key in prior:
        if key!=KEY:assert prior[key]==after[key],key
    assert page.evaluate('localStorage.getItem("forme-unrelated-fixture")')=='keep'
    page.reload(wait_until='domcontentloaded');page.locator('#food-tab-journal').click();page.locator('#journal-date').fill(TARGET);assert snapshot(page)==after and page.locator('.journal-entry').count()==2
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')and page.evaluate('innerWidth')<=width+1
    if label=='count-bg-390-online':page.screenshot(path=str(OUT.parent/'journal-copy-mobile.png'))
    page.goto(base+'#progress',wait_until='domcontentloaded')
    with page.expect_download()as info:page.locator('[data-action="backup-export"]').click()
    file=OUT.parent/'copy-downloads'/(label+'.json');file.parent.mkdir(exist_ok=True,parents=True);info.value.save_as(file);archive=json.loads(file.read_text())
    assert archive['data'][KEY]==after[KEY]and page.evaluate('(a)=>FORME_BACKUP.validate(a)',archive)
    with page.expect_navigation(wait_until='domcontentloaded'):page.locator('#backup-file').set_input_files(str(file))
    page.locator('[data-action="backup-export"]').wait_for();assert snapshot(page)==after
    REPORT['cases'].append(dict(label=label,mode=mode,refusedWithoutPartialCopy=True,zeroPersistedWrites=True,oneWriteCompleteRetry=True,sourceTargetAndOtherDatesKept=True,goalsAndQuantitiesKept=True,uniqueIDs=True,reload=True,actualJSONImport=True))

def main():
    OUT.parent.mkdir(exist_ok=True,parents=True);server=None;base=os.environ.get('FORME_COPY_BASE');repro=bool(os.environ.get('FORME_COPY_REPRO'))
    if not base:
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}/'
    try:
        with sync_playwright()as pw:
            args=['--no-sandbox'];pins=os.environ.get('FORME_TLS_SPKI','')
            if pins:args.append('--ignore-certificate-errors-spki-list='+pins)
            opts=dict(headless=True,args=args)
            if os.environ.get('FORME_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['FORME_CHROMIUM_EXECUTABLE']
            b=pw.chromium.launch(**opts)
            for mode in ['count','size','quota']:
                for language in (['bg']if repro else['bg','en','de']):
                    for width in ([390]if repro else[390,1280]):
                        for network in (['online']if repro else['online','offline']):
                            c=b.new_context(viewport=dict(width=width,height=900),is_mobile=width<600,has_touch=width<600,bypass_csp=False,accept_downloads=True,timezone_id='Europe/Berlin');observe(c,language,mode);page=c.new_page()
                            if network=='offline':
                                page.goto(base+'#progress',wait_until='domcontentloaded');page.wait_for_function('()=>!!navigator.serviceWorker.controller');c.set_offline(True)
                            label=f'{mode}-{language}-{width}-{network}';run_case(page,base,mode,label,width,repro);c.close();print(label,'reproduced'if repro else'whole copy/refusal/retry/JSON passed',flush=True)
            b.close()
        assert len(REPORT['cases'])==(3 if repro else 36)and not any(REPORT[k]for k in ['errors','csp','productionRequests']),REPORT
        REPORT['passed']=not repro;REPORT['reproductionOnly']=repro
    finally:
        if server:server.shutdown()
        OUT.write_text(json.dumps(REPORT,ensure_ascii=False,indent=2)+'\n')

if __name__=='__main__':main()
