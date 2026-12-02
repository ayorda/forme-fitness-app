"""Saved-meal metadata through native delete/Undo, repair export/import and offline use."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import os
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('FORME_TAGS_REPORT',ROOT/'qa-results/meal-tags.json'))
REPORT=dict(cases=[],errors=[],csp=[],productionRequests=[])
TAGS=['train','light','breakfast','lunch','dinner','snack','custom',None]
SEED=r"""({language,mode})=>{if(!['http:','https:'].includes(location.protocol)||localStorage.getItem('qa-tags-seeded'))return;
localStorage.setItem('qa-tags-seeded','true');localStorage.setItem('forme-language',language);localStorage.setItem('forme-theme','"dark"');
const rows=['train','light','breakfast','lunch','dinner','snack','custom',null].map((tag,i)=>({name:'Meal '+i+' · тест',items:[{id:'rice',grams:'125'},{id:'oats',grams:'80'}],...(tag?{tag}:{})}));
if(mode==='repair')rows.push({name:'Invalid neighbor',items:[{id:'rice',grams:'-1'}]});
localStorage.setItem('forme-saved-meals',JSON.stringify(rows));localStorage.setItem('forme-favorites','{"exercises":["Plank","Handstand_Pushups"],"workouts":["cal-start"],"foods":["rice"]}');localStorage.setItem('forme-unrelated-fixture','keep');}"""


class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass


def observe(c,language,mode):
    c.add_init_script('('+SEED+')('+json.dumps(dict(language=language,mode=mode))+')')
    c.expose_binding('qaTagViolation',lambda source,d:REPORT['csp'].append(d))
    c.add_init_script('document.addEventListener("securitypolicyviolation",e=>void qaTagViolation(e.effectiveDirective));')
    for host in ['identitytoolkit.googleapis.com','securetoken.googleapis.com','firestore.googleapis.com']:
        c.route('https://'+host+'/**',lambda r:(REPORT['productionRequests'].append(r.request.url),r.abort())[-1])
    c.on('page',lambda p:p.on('pageerror',lambda e:REPORT['errors'].append(str(e))))


def snapshot(page):
    return page.evaluate('()=>{const s=FORME_BOOTSTRAP.workspace.storage;return Object.fromEntries(FORME_BACKUP.keys.map(k=>[k,s.getItem(k)]));}')


def open_saved(page,base):
    page.goto(base+'#nutrition',wait_until='domcontentloaded');page.locator('#food-tab-saved').click()


def filter_tag(page,tag,index):
    button=page.locator('[data-action="saved-meal-tag-filter"][data-tag="'+tag+'"]');button.click()
    assert page.locator('#saved-meal-results [data-action="delete-saved-meal"]').count()==1
    assert page.locator('#saved-meal-results [data-action="delete-saved-meal"][data-index="'+str(index)+'"]').count()==1
    button.click()


def expected_meals():
    return [dict(name=f'Meal {i} · тест',items=[dict(id='rice',grams='125'),dict(id='oats',grams='80')],**(dict(tag=tag)if tag else{}))for i,tag in enumerate(TAGS)]


def run_case(page,base,mode,label,width):
    open_saved(page,base);before=snapshot(page);expected=expected_meals()
    if mode=='valid':
        assert json.loads(before['forme-saved-meals'])==expected
        for i,tag in enumerate(TAGS):
            page.locator('[data-action="delete-saved-meal"][data-index="'+str(i)+'"]').click()
            assert json.loads(snapshot(page)['forme-saved-meals'])==expected[:i]+expected[i+1:]
            page.locator('[data-action="saved-meal-undo"]').click();assert snapshot(page)==before
            if tag in TAGS[:6]:filter_tag(page,tag,i)
        page.reload(wait_until='domcontentloaded');page.locator('#food-tab-saved').click();assert snapshot(page)==before
    page.goto(base+'#progress',wait_until='domcontentloaded')
    with page.expect_download()as info:page.locator('[data-action="backup-export"]').click()
    path=OUT.parent/'tag-downloads'/(label+'.json');path.parent.mkdir(parents=True,exist_ok=True);info.value.save_as(path)
    archive=json.loads(path.read_text());assert page.evaluate('(a)=>FORME_BACKUP.validate(a)',archive)
    assert snapshot(page)==before,'export must not mutate the source, including damaged values'
    assert json.loads(archive['data']['forme-saved-meals'])==expected
    assert json.loads(json.loads(archive['data']['forme-user-v1'])['records']['saved-meals'])==expected
    if mode=='valid':assert archive['data']['forme-saved-meals']==before['forme-saved-meals']
    with page.expect_navigation(wait_until='domcontentloaded'):page.locator('#backup-file').set_input_files(str(path))
    page.locator('[data-action="backup-export"]').wait_for();values=snapshot(page)
    assert json.loads(values['forme-saved-meals'])==expected
    for key in before:
        if key not in ['forme-saved-meals','forme-user-v1']:assert values[key]==before[key],key
    assert json.loads(json.loads(values['forme-user-v1'])['records']['saved-meals'])==expected
    assert page.evaluate('localStorage.getItem("forme-unrelated-fixture")')=='keep'
    open_saved(page,base)
    for i,tag in enumerate(TAGS[:6]):filter_tag(page,tag,i)
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')and page.evaluate('innerWidth')<=width+1
    REPORT['cases'].append(dict(label=label,mode=mode,tags=6,customTag=True,untagged=True,nativeUndo=mode=='valid',sourceKept=True,actualJSONImport=True,filters=True,reload=True))


def main():
    OUT.parent.mkdir(parents=True,exist_ok=True);server=None;base=os.environ.get('FORME_TAGS_BASE')
    if not base:
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}/'
    try:
        with sync_playwright()as pw:
            args=['--no-sandbox'];pins=os.environ.get('FORME_TLS_SPKI','')
            if pins:args.append('--ignore-certificate-errors-spki-list='+pins)
            opts=dict(headless=True,args=args)
            if os.environ.get('FORME_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['FORME_CHROMIUM_EXECUTABLE']
            b=pw.chromium.launch(**opts)
            for mode in ['valid','repair']:
                for language in ['bg','en','de']:
                    for width in [390,1280]:
                        for connection in ['online','offline']:
                            c=b.new_context(viewport=dict(width=width,height=900),is_mobile=width<600,has_touch=width<600,bypass_csp=False,accept_downloads=True);observe(c,language,mode);page=c.new_page()
                            if connection=='offline':
                                page.goto(base+'#progress',wait_until='domcontentloaded');page.wait_for_function('()=>!!navigator.serviceWorker.controller');c.set_offline(True)
                            label=f'{mode}-{language}-{width}-{connection}';run_case(page,base,mode,label,width);c.close();print(label,'tags/Undo or repair/source retention/JSON/filters passed',flush=True)
            b.close()
        assert len(REPORT['cases'])==24 and not any(REPORT[k]for k in ['errors','csp','productionRequests']),REPORT
        REPORT['passed']=True;print('24 native saved-meal tag/JSON cases passed;0JS/CSP/production requests')
    finally:
        if server:server.shutdown()
        OUT.write_text(json.dumps(REPORT,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
