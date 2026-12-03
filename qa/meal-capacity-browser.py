"""Current plate: native existing-limit refusal, lossless Undo and actual JSON restore."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import os
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('FORME_MEAL_CAPACITY_REPORT',ROOT/'qa-results/meal-capacity.json'))
REPORT=dict(cases=[],errors=[],csp=[],productionRequests=[])
SEED=r"""({language,path})=>{if(!['http:','https:'].includes(location.protocol)||localStorage.getItem('qa-meal-capacity-seeded'))return;
localStorage.setItem('qa-meal-capacity-seeded','true');localStorage.setItem('forme-language',language);localStorage.setItem('forme-theme','"dark"');
localStorage.setItem('forme-current-meal',JSON.stringify(Array.from({length:path==='add'?99:100},(_,i)=>({id:i%2?'oats':'rice',grams:String(100+i)}))));
localStorage.setItem('forme-saved-meals','[{"name":"Keep tagged lunch","tag":"lunch","items":[{"id":"rice","grams":"125"}]}]');
localStorage.setItem('forme-favorites','{"exercises":["Plank","Handstand_Pushups"],"workouts":["cal-start"],"foods":["rice"]}');
localStorage.setItem('forme-plan','{"mon":"cal-start"}');localStorage.setItem('forme-unrelated-fixture','keep');}"""


class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass


def observe(c,language,path):
    c.add_init_script('('+SEED+')('+json.dumps(dict(language=language,path=path))+')')
    c.add_init_script('window.qaWrites=[];const qaSet=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){qaWrites.push(k);return qaSet.call(this,k,v);};')
    c.expose_binding('qaMealCapacityViolation',lambda source,d:REPORT['csp'].append(d))
    c.add_init_script('document.addEventListener("securitypolicyviolation",e=>void qaMealCapacityViolation(e.effectiveDirective));')
    for host in ['identitytoolkit.googleapis.com','securetoken.googleapis.com','firestore.googleapis.com']:
        c.route('https://'+host+'/**',lambda r:(REPORT['productionRequests'].append(r.request.url),r.abort())[-1])
    c.on('page',lambda p:p.on('pageerror',lambda e:REPORT['errors'].append(str(e))))


def snapshot(page):
    return page.evaluate('()=>{const s=FORME_BOOTSTRAP.workspace.storage;return Object.fromEntries(FORME_BACKUP.keys.map(k=>[k,s.getItem(k)]));}')


def plate(page):return json.loads(snapshot(page)['forme-current-meal'])


def open_plate(page,base):
    page.goto(base+'#nutrition',wait_until='domcontentloaded');page.locator('#food-tab-meal').click();page.locator('[data-action="add-selected-food"]').wait_for()


def run_case(page,base,path,label,width,reproduce=False):
    open_plate(page,base);original=snapshot(page)
    if path=='undo':page.locator('[data-action="remove-meal"][data-index="0"]').click()
    page.locator('#meal-food-select').select_option('rice');page.locator('#meal-food-grams').fill('321');page.locator('[data-action="add-selected-food"]').click()
    assert len(plate(page))==100 and plate(page)[-1]==dict(id='rice',grams='321')
    if path=='add':page.locator('#meal-food-grams').fill('444')
    before=snapshot(page);page.evaluate('()=>{qaWrites=[];document.querySelector("#toast").textContent="";}')
    page.locator('[data-action="meal-row-undo"]'if path=='undo'else'[data-action="add-selected-food"]').click()
    if reproduce:
        current=plate(page);archive=page.evaluate('()=>JSON.parse(FORME_BACKUP.exportData(FORME_BOOTSTRAP.workspace.storage))');toast=page.locator('#toast').inner_text();writes=page.evaluate('qaWrites')
        page.reload(wait_until='domcontentloaded');page.locator('#food-tab-meal').click()
        REPORT['cases'].append(dict(label=label,path=path,before=json.loads(before['forme-current-meal']),after=current,writes=writes,toast=toast,exported=json.loads(archive['data']['forme-current-meal']),afterReload=plate(page),visibleRowsAfterReload=page.locator('.meal-row').count()))
        return
    error=page.evaluate('()=>FORME_LOCALE_CONTENT.translateText("storage.failed",FORME_I18N.create(FORME_BOOTSTRAP.workspace.storage).getLanguage())')
    page.wait_for_function('t=>document.querySelector("#toast").classList.contains("show")&&document.querySelector("#toast").textContent===t',arg=error)
    assert snapshot(page)==before and page.evaluate('qaWrites')==[]
    if path=='undo':
        assert page.locator('[data-action="meal-row-undo"]').count()==1
        merged=page.evaluate('items=>FORME_CORE.mergeMealItems(items)',json.loads(before['forme-current-meal']))
        page.locator('[data-action="merge-meal"]').click();assert plate(page)==merged
        page.locator('[data-action="meal-row-undo"]').click();expected=[json.loads(original['forme-current-meal'])[0]]+merged
    else:
        page.locator('#meal-grams-0').fill('222')
        edited=plate(page);assert edited[0]['grams']=='222'and len(edited)==100
        page.locator('[data-action="remove-meal"][data-index="99"]').click();assert len(plate(page))==99
        page.locator('[data-action="meal-row-undo"]').click();expected=edited
    assert plate(page)==expected
    values=snapshot(page)
    for other in original:
        if other not in ['forme-current-meal','forme-user-v1']:assert values[other]==original[other],other
    assert page.evaluate('localStorage.getItem("forme-unrelated-fixture")')=='keep'
    page.reload(wait_until='domcontentloaded');page.locator('#food-tab-meal').click();assert snapshot(page)==values
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')and page.evaluate('innerWidth')<=width+1
    if label=='undo-bg-390-online':page.screenshot(path=str(OUT.parent/'meal-capacity-mobile.png'))
    page.goto(base+'#progress',wait_until='domcontentloaded')
    with page.expect_download()as info:page.locator('[data-action="backup-export"]').click()
    file=OUT.parent/'meal-capacity-downloads'/(label+'.json');file.parent.mkdir(parents=True,exist_ok=True);info.value.save_as(file)
    archive=json.loads(file.read_text());assert page.evaluate('(a)=>FORME_BACKUP.validate(a)',archive)and archive['data']['forme-current-meal']==values['forme-current-meal']
    with page.expect_navigation(wait_until='domcontentloaded'):page.locator('#backup-file').set_input_files(str(file))
    page.locator('[data-action="backup-export"]').wait_for();assert snapshot(page)==values
    REPORT['cases'].append(dict(label=label,path=path,limit=100,refused=True,zeroWrites=True,allRowsKept=True,exactLimitOrRetry=True,reload=True,actualJSONImport=True))


def main():
    OUT.parent.mkdir(parents=True,exist_ok=True);server=None;base=os.environ.get('FORME_MEAL_CAPACITY_BASE');repro=bool(os.environ.get('FORME_MEAL_CAPACITY_REPRO'))
    if not base:
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}/'
    try:
        with sync_playwright()as pw:
            args=['--no-sandbox'];pins=os.environ.get('FORME_TLS_SPKI','')
            if pins:args.append('--ignore-certificate-errors-spki-list='+pins)
            opts=dict(headless=True,args=args)
            if os.environ.get('FORME_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['FORME_CHROMIUM_EXECUTABLE']
            b=pw.chromium.launch(**opts)
            for path in ['add','undo']:
                for language in (['bg']if repro else['bg','en','de']):
                    for width in ([390]if repro else[390,1280]):
                        for mode in (['online']if repro else['online','offline']):
                            c=b.new_context(viewport=dict(width=width,height=900),is_mobile=width<600,has_touch=width<600,bypass_csp=False,accept_downloads=True,timezone_id='Europe/Budapest');observe(c,language,path);page=c.new_page()
                            if mode=='offline':
                                page.goto(base+'#progress',wait_until='domcontentloaded');page.wait_for_function('()=>!!navigator.serviceWorker.controller');c.set_offline(True)
                            label=f'{path}-{language}-{width}-{mode}';run_case(page,base,path,label,width,repro);c.close();print(label,'recorded'if repro else'0writes/native retry/JSON passed',flush=True)
            b.close()
        assert len(REPORT['cases'])==(2 if repro else 24)and not any(REPORT[k]for k in ['errors','csp','productionRequests']),REPORT
        REPORT['passed']=not repro;REPORT['reproductionOnly']=repro
    finally:
        if server:server.shutdown()
        OUT.write_text(json.dumps(REPORT,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
