"""Complete bulk food operations: refusal instead of clipping, retry and actual JSON files."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import os
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('FORME_BATCH_REPORT',ROOT/'qa-results/meal-batches.json'))
REPORT=dict(cases=[],errors=[],csp=[],productionRequests=[])
DAY='2026-12-01'
FLOWS=['append-saved-meal','journal-append-meal','favorites-to-meal','journal-load-day-meal','journal-save-day-meal']
SEED=r"""({language,flow})=>{if(!['http:','https:'].includes(location.protocol)||localStorage.getItem('qa-batches-seeded'))return;
localStorage.setItem('qa-batches-seeded','true');localStorage.setItem('forme-language',language);localStorage.setItem('forme-theme','"dark"');
const rice=n=>Array.from({length:n},()=>({id:'rice',grams:'10000'})),extra=[{id:'oats',grams:'20'},{id:'chicken',grams:'100'}],base=rice(99).concat({id:'oats',grams:'50'});
const plate=flow.includes('day-meal')?[{id:'rice',grams:'100'}]:rice(flow==='favorites-to-meal'?98:99).concat({id:'oats',grams:'50'});
localStorage.setItem('forme-current-meal',JSON.stringify(plate));localStorage.setItem('forme-saved-meals',JSON.stringify([{name:'Batch',tag:'lunch',items:extra}]));
localStorage.setItem('forme-nutrition-v1',JSON.stringify({version:1,goal:{kcal:2200,protein:130},entries:[{id:'batch-base',date:'2026-12-01',name:'Base',items:base},{id:'batch-extra',date:'2026-12-01',name:'Extra',items:extra}]}));
localStorage.setItem('forme-favorites','{"exercises":["Plank","Handstand_Pushups"],"workouts":["cal-start"],"foods":["apple","chicken"]}');localStorage.setItem('forme-unrelated-fixture','keep');}"""


class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass


def observe(c,language,flow):
    c.add_init_script('('+SEED+')('+json.dumps(dict(language=language,flow=flow))+')')
    c.add_init_script('window.qaWrites=[];const qaSet=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){qaWrites.push(k);return qaSet.call(this,k,v);};')
    c.expose_binding('qaBatchViolation',lambda source,d:REPORT['csp'].append(d))
    c.add_init_script('document.addEventListener("securitypolicyviolation",e=>void qaBatchViolation(e.effectiveDirective));')
    for host in ['identitytoolkit.googleapis.com','securetoken.googleapis.com','firestore.googleapis.com']:
        c.route('https://'+host+'/**',lambda r:(REPORT['productionRequests'].append(r.request.url),r.abort())[-1])
    c.on('page',lambda p:p.on('pageerror',lambda e:REPORT['errors'].append(str(e))))


def snapshot(page):
    return page.evaluate('()=>{const s=FORME_BOOTSTRAP.workspace.storage;return Object.fromEntries(FORME_BACKUP.keys.map(k=>[k,s.getItem(k)]));}')


def totals(items):
    out={}
    for item in items:out[item['id']]=out.get(item['id'],0)+int(item['grams'])
    return out


def open_plate(page,base):
    page.goto(base+'#nutrition',wait_until='domcontentloaded');page.locator('#food-tab-meal').click()


def open_source(page,base,flow):
    if flow=='favorites-to-meal':
        page.goto(base+'#favorites',wait_until='domcontentloaded');page.locator('[data-action="favorites-to-meal"]').wait_for(state='visible')
    else:
        page.goto(base+'#nutrition',wait_until='domcontentloaded');page.locator('#food-tab-saved'if flow=='append-saved-meal'else'#food-tab-journal').click()
        if flow!='append-saved-meal':page.locator('#journal-date').fill(DAY)


def button(page,flow):
    suffix='[data-index="0"]'if flow=='append-saved-meal'else'[data-id="batch-extra"]'if flow=='journal-append-meal'else''
    return page.locator('[data-action="'+flow+'"]'+suffix)


def expected_totals(values,flow):
    plate=json.loads(values['forme-current-meal']);entries=json.loads(values['forme-nutrition-v1'])['entries']
    if flow=='append-saved-meal':items=plate+json.loads(values['forme-saved-meals'])[0]['items']
    elif flow=='journal-append-meal':items=plate+next(x['items']for x in entries if x['id']=='batch-extra')
    elif flow=='favorites-to-meal':
        present={x['id']for x in plate};items=plate+[dict(id=f,grams='100')for f in json.loads(values['forme-favorites'])['foods']if f not in present]
    else:items=[x for e in entries if e['date']==DAY for x in e['items']]
    return totals(items)


def result_items(values,flow):
    return json.loads(values['forme-saved-meals'])[-1]['items']if flow=='journal-save-day-meal'else json.loads(values['forme-current-meal'])


def run_case(page,base,flow,label,width,reproduce=False):
    open_source(page,base,flow);before=snapshot(page);wanted=expected_totals(before,flow)
    page.evaluate('()=>{qaWrites=[];document.querySelector("#toast").textContent="";}');button(page,flow).click()
    if reproduce:
        after=snapshot(page);items=result_items(after,flow);archive=page.evaluate('()=>JSON.parse(FORME_BACKUP.exportData(FORME_BOOTSTRAP.workspace.storage))')
        assert totals(items)!=wanted and len(items)==100
        REPORT['cases'].append(dict(label=label,flow=flow,expectedFullTotals=wanted,afterTotals=totals(items),afterCount=len(items),writes=page.evaluate('qaWrites'),toast=page.locator('#toast').inner_text(),archiveValid=page.evaluate('(a)=>FORME_BACKUP.validate(a)',archive)))
        return
    error=page.evaluate('()=>FORME_LOCALE_CONTENT.translateText("storage.failed",FORME_I18N.create(FORME_BOOTSTRAP.workspace.storage).getLanguage())')
    page.wait_for_function('t=>document.querySelector("#toast").classList.contains("show")&&document.querySelector("#toast").textContent===t',arg=error)
    assert snapshot(page)==before and page.evaluate('qaWrites')==[]
    if 'day-meal' in flow:
        page.locator('[data-action="journal-edit"][data-id="batch-extra"]').click();page.locator('[data-action="remove-meal"][data-index="1"]').click();page.locator('[data-action="journal-save"]').click()
        entry=next(e for e in json.loads(snapshot(page)['forme-nutrition-v1'])['entries']if e['id']=='batch-extra');assert entry['items']==[dict(id='oats',grams='20')]
    else:
        open_plate(page,base);page.locator('[data-action="remove-meal"][data-index="0"]').click()
    open_source(page,base,flow);prior=snapshot(page);wanted=expected_totals(prior,flow);button(page,flow).click();values=snapshot(page);items=result_items(values,flow)
    assert len(items)==100 and totals(items)==wanted
    target='forme-saved-meals'if flow=='journal-save-day-meal'else'forme-current-meal'
    for key in prior:
        if key not in [target,'forme-user-v1']:assert values[key]==prior[key],key
    old_records=json.loads(prior['forme-user-v1'])['records'];new_records=json.loads(values['forme-user-v1'])['records'];record=target.removeprefix('forme-')
    assert {k:v for k,v in old_records.items()if k!=record}=={k:v for k,v in new_records.items()if k!=record}
    assert page.evaluate('localStorage.getItem("forme-unrelated-fixture")')=='keep'
    page.reload(wait_until='domcontentloaded');page.locator('#app h1,#app h2').first.wait_for();assert snapshot(page)==values
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')and page.evaluate('innerWidth')<=width+1
    if label=='append-saved-meal-bg-390-online':page.screenshot(path=str(OUT.parent/'meal-batch-mobile.png'))
    page.goto(base+'#progress',wait_until='domcontentloaded')
    with page.expect_download()as info:page.locator('[data-action="backup-export"]').click()
    file=OUT.parent/'meal-batch-downloads'/(label+'.json');file.parent.mkdir(parents=True,exist_ok=True);info.value.save_as(file)
    archive=json.loads(file.read_text());assert page.evaluate('(a)=>FORME_BACKUP.validate(a)',archive)and archive['data'][target]==values[target]
    with page.expect_navigation(wait_until='domcontentloaded'):page.locator('#backup-file').set_input_files(str(file))
    page.locator('[data-action="backup-export"]').wait_for();assert snapshot(page)==values
    REPORT['cases'].append(dict(label=label,flow=flow,refused=True,zeroWrites=True,allOldDataKept=True,exact100Retry=True,completeQuantities=True,reload=True,actualJSONImport=True))


def main():
    OUT.parent.mkdir(parents=True,exist_ok=True);server=None;base=os.environ.get('FORME_BATCH_BASE');repro=bool(os.environ.get('FORME_BATCH_REPRO'))
    if not base:
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}/'
    try:
        with sync_playwright()as pw:
            args=['--no-sandbox'];pins=os.environ.get('FORME_TLS_SPKI','')
            if pins:args.append('--ignore-certificate-errors-spki-list='+pins)
            opts=dict(headless=True,args=args)
            if os.environ.get('FORME_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['FORME_CHROMIUM_EXECUTABLE']
            b=pw.chromium.launch(**opts)
            for flow in FLOWS:
                for language in (['bg']if repro else['bg','en','de']):
                    for width in ([390]if repro else[390,1280]):
                        for mode in (['online']if repro else['online','offline']):
                            c=b.new_context(viewport=dict(width=width,height=900),is_mobile=width<600,has_touch=width<600,bypass_csp=False,accept_downloads=True,timezone_id='Europe/Budapest');observe(c,language,flow);page=c.new_page()
                            if mode=='offline':
                                page.goto(base+'#progress',wait_until='domcontentloaded');page.wait_for_function('()=>!!navigator.serviceWorker.controller');c.set_offline(True)
                            label=f'{flow}-{language}-{width}-{mode}';run_case(page,base,flow,label,width,repro);c.close();print(label,'recorded'if repro else'0writes/complete100/retry/JSON passed',flush=True)
            b.close()
        assert len(REPORT['cases'])==(5 if repro else 60)and not any(REPORT[k]for k in ['errors','csp','productionRequests']),REPORT
        REPORT['passed']=not repro;REPORT['reproductionOnly']=repro
    finally:
        if server:server.shutdown()
        OUT.write_text(json.dumps(REPORT,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
