"""Large day clear/Undo through native controls, quota retry and actual JSON files."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import os
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('FORME_DAY_UNDO_REPORT',ROOT/'qa-results/nutrition-day-undo.json'))
REPORT=dict(cases=[],errors=[],csp=[],productionRequests=[])
DAY='2026-12-01'
SEED=r"""({language,count})=>{if(!['http:','https:'].includes(location.protocol)||localStorage.getItem('qa-day-undo-seeded'))return;
localStorage.setItem('qa-day-undo-seeded','true');localStorage.setItem('forme-language',language);localStorage.setItem('forme-theme','"dark"');
const others=count===101?[{id:'other-1',date:'2026-11-29',name:'Keep previous day',items:[{id:'rice',grams:'75'}]},{id:'other-2',date:'2026-11-30',name:'Keep another day',items:[{id:'oats',grams:'50'}]}]:[];
const entries=others.concat(Array.from({length:count},(_,i)=>({id:'day-'+i,date:'2026-12-01',name:'Хранене '+i+' · Größe',items:[{id:'rice',grams:'125'},{id:'oats',grams:'80'}]})));
localStorage.setItem('forme-nutrition-v1',JSON.stringify({version:1,goal:{kcal:2200,protein:130},entries}));
localStorage.setItem('forme-current-meal','[{"id":"rice","grams":"100"}]');localStorage.setItem('forme-saved-meals','[{"name":"Keep lunch","tag":"lunch","items":[{"id":"rice","grams":"125"}]}]');
localStorage.setItem('forme-favorites','{"exercises":["Plank","Handstand_Pushups"],"workouts":["cal-start"],"foods":["rice"]}');localStorage.setItem('forme-unrelated-fixture','keep');}"""


class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass


def observe(c,language,count):
    c.add_init_script('('+SEED+')('+json.dumps(dict(language=language,count=count))+')')
    c.add_init_script('window.qaWrites=[];const qaSet=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){qaWrites.push(k);if(window.qaNutritionFailOnce&&k.endsWith("forme-nutrition-v1")){qaNutritionFailOnce=false;throw new DOMException("Synthetic quota","QuotaExceededError");}return qaSet.call(this,k,v);};')
    c.expose_binding('qaDayUndoViolation',lambda source,d:REPORT['csp'].append(d))
    c.add_init_script('document.addEventListener("securitypolicyviolation",e=>void qaDayUndoViolation(e.effectiveDirective));')
    for host in ['identitytoolkit.googleapis.com','securetoken.googleapis.com','firestore.googleapis.com']:
        c.route('https://'+host+'/**',lambda r:(REPORT['productionRequests'].append(r.request.url),r.abort())[-1])
    c.on('page',lambda p:p.on('pageerror',lambda e:REPORT['errors'].append(str(e))))


def snapshot(page):
    return page.evaluate('()=>{const s=FORME_BOOTSTRAP.workspace.storage;return Object.fromEntries(FORME_BACKUP.keys.map(k=>[k,s.getItem(k)]));}')


def open_day(page,base):
    page.goto(base+'#nutrition',wait_until='domcontentloaded');page.locator('#food-tab-journal').click();page.locator('#journal-date').fill(DAY)


def run_case(page,base,count,label,width,reproduce=False):
    key='forme-nutrition-v1';open_day(page,base);before=snapshot(page);original=json.loads(before[key]);assert sum(e['date']==DAY for e in original['entries'])==count
    assert page.locator('.journal-entry').count()==count
    archive=page.evaluate('()=>JSON.parse(FORME_BACKUP.exportData(FORME_BOOTSTRAP.workspace.storage))');assert page.evaluate('(a)=>FORME_BACKUP.validate(a)',archive)and archive['data'][key]==before[key]
    page.evaluate('qaWrites=[]');page.locator('[data-action="journal-clear-day-ask"]').click();page.locator('[data-action="journal-clear-day-cancel"]').click();assert snapshot(page)==before and page.evaluate('qaWrites')==[]
    page.locator('[data-action="journal-clear-day-ask"]').click();page.locator('[data-action="journal-clear-day-confirm"]').click();cleared=snapshot(page);remaining=json.loads(cleared[key]);assert remaining['entries']==[e for e in original['entries']if e['date']!=DAY]and remaining['goal']==original['goal']
    page.evaluate('qaWrites=[]')
    if reproduce:
        page.locator('[data-action="journal-undo-remove"]').click();after=snapshot(page)
        if count==101:page.screenshot(path=str(OUT.parent/'day-undo-before.png'))
        REPORT['cases'].append(dict(label=label,count=count,before=original,afterClear=remaining,afterUndo=json.loads(after[key]),undoWrites=page.evaluate('qaWrites'),undoButtonKept=page.locator('[data-action="journal-undo-remove"]').count()==1,visibleRows=page.locator('.journal-entry').count()))
        return
    page.evaluate('qaNutritionFailOnce=true');page.locator('[data-action="journal-undo-remove"]').click()
    assert page.evaluate('qaNutritionFailOnce===false')and len(page.evaluate('qaWrites'))==1 and snapshot(page)==cleared
    assert page.locator('[data-action="journal-undo-remove"]').count()==1
    page.evaluate('qaWrites=[]');page.locator('[data-action="journal-undo-remove"]').click();assert snapshot(page)==before
    assert page.locator('.journal-entry').count()==count and page.locator('[data-action="journal-undo-remove"]').count()==0
    for other in before:
        if other!=key:assert snapshot(page)[other]==before[other],other
    assert page.evaluate('localStorage.getItem("forme-unrelated-fixture")')=='keep'
    page.reload(wait_until='domcontentloaded');page.locator('#food-tab-journal').click();page.locator('#journal-date').fill(DAY);assert snapshot(page)==before
    assert page.locator('.journal-entry').count()==count
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')and page.evaluate('innerWidth')<=width+1
    if label=='101-bg-390-online':page.screenshot(path=str(OUT.parent/'day-undo-mobile.png'))
    page.goto(base+'#progress',wait_until='domcontentloaded')
    with page.expect_download()as info:page.locator('[data-action="backup-export"]').click()
    file=OUT.parent/'day-undo-downloads'/(label+'.json');file.parent.mkdir(parents=True,exist_ok=True);info.value.save_as(file)
    archive=json.loads(file.read_text());assert page.evaluate('(a)=>FORME_BACKUP.validate(a)',archive)and archive['data'][key]==before[key]
    with page.expect_navigation(wait_until='domcontentloaded'):page.locator('#backup-file').set_input_files(str(file))
    page.locator('[data-action="backup-export"]').wait_for();assert snapshot(page)==before
    REPORT['cases'].append(dict(label=label,count=count,cancelKeptData=True,clearSelectedDateOnly=True,quotaFailureKeptDataAndUndo=True,completeRetry=True,allRowsAndGoalsKept=True,reload=True,actualJSONImport=True))


def main():
    OUT.parent.mkdir(parents=True,exist_ok=True);server=None;base=os.environ.get('FORME_DAY_UNDO_BASE');repro=bool(os.environ.get('FORME_DAY_UNDO_REPRO'))
    if not base:
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}/'
    try:
        with sync_playwright()as pw:
            args=['--no-sandbox'];pins=os.environ.get('FORME_TLS_SPKI','')
            if pins:args.append('--ignore-certificate-errors-spki-list='+pins)
            opts=dict(headless=True,args=args)
            if os.environ.get('FORME_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['FORME_CHROMIUM_EXECUTABLE']
            b=pw.chromium.launch(**opts)
            for count in [101,5000]:
                for language in (['bg']if repro else['bg','en','de']):
                    for width in ([390]if repro else[390,1280]):
                        for mode in (['online']if repro else['online','offline']):
                            c=b.new_context(viewport=dict(width=width,height=900),is_mobile=width<600,has_touch=width<600,bypass_csp=False,accept_downloads=True,timezone_id='Europe/Budapest');observe(c,language,count);page=c.new_page()
                            if mode=='offline':
                                page.goto(base+'#progress',wait_until='domcontentloaded');page.wait_for_function('()=>!!navigator.serviceWorker.controller');c.set_offline(True)
                            label=f'{count}-{language}-{width}-{mode}';run_case(page,base,count,label,width,repro);c.close();print(label,'recorded'if repro else'native clear/quota/complete Undo/JSON passed',flush=True)
            b.close()
        assert len(REPORT['cases'])==(2 if repro else 24)and not any(REPORT[k]for k in ['errors','csp','productionRequests']),REPORT
        REPORT['passed']=not repro;REPORT['reproductionOnly']=repro
    finally:
        if server:server.shutdown()
        OUT.write_text(json.dumps(REPORT,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
