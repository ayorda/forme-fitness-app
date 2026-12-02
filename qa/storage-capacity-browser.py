"""Existing calendar/meal limits: native refusal, edit, remove/retry and JSON restore."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import os
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('FORME_CAPACITY_REPORT',ROOT/'qa-results/storage-capacity.json'))
REPORT=dict(cases=[],errors=[],csp=[],productionRequests=[])
SEED=r"""language=>{if(!['http:','https:'].includes(location.protocol)||localStorage.getItem('qa-capacity-seeded'))return;
localStorage.setItem('qa-capacity-seeded','true');localStorage.setItem('forme-language',language);localStorage.setItem('forme-theme','"dark"');
const now=new Date(),today=now.getFullYear()+'-'+String(now.getMonth()+1).padStart(2,'0')+'-'+String(now.getDate()).padStart(2,'0'),dates=Array.from({length:1999},(_,i)=>new Date(Date.UTC(2018,0,i+1)).toISOString().slice(0,10));
localStorage.setItem('forme-date-plans',JSON.stringify({...Object.fromEntries(dates.map(d=>[d,'cal-start'])),[today]:'cal-start'}));
localStorage.setItem('forme-completed-workouts',JSON.stringify({...Object.fromEntries(dates.map(d=>[d,{id:'cal-start',name:'Old workout '+d}])),[today]:{id:'cal-start',name:'Old today'}}));
localStorage.setItem('forme-plan',JSON.stringify(Object.fromEntries(['mon','tue','wed','thu','fri','sat','sun'].map(d=>[d,'cal-start']))));
localStorage.setItem('forme-saved-meals',JSON.stringify(Array.from({length:200},(_,i)=>({name:'Old meal '+i,items:[{id:'rice',grams:'100'}]}))));
localStorage.setItem('forme-current-meal','[{"id":"rice","grams":"100"}]');
localStorage.setItem('forme-favorites','{"exercises":["Plank","Handstand_Pushups"],"workouts":["cal-start"],"foods":["rice"]}');localStorage.setItem('forme-unrelated-fixture','keep');}"""


class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass


def observe(c,language):
    c.add_init_script('('+SEED+')('+json.dumps(language)+')')
    c.add_init_script('window.qaWrites=[];const qaSet=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){qaWrites.push(k);return qaSet.call(this,k,v);};')
    c.expose_binding('qaCapacityViolation',lambda source,d:REPORT['csp'].append(d))
    c.add_init_script('document.addEventListener("securitypolicyviolation",e=>void qaCapacityViolation(e.effectiveDirective));')
    for host in ['identitytoolkit.googleapis.com','securetoken.googleapis.com','firestore.googleapis.com']:
        c.route('https://'+host+'/**',lambda r:(REPORT['productionRequests'].append(r.request.url),r.abort())[-1])
    c.on('page',lambda p:p.on('pageerror',lambda e:REPORT['errors'].append(str(e))))


def snapshot(page):
    return page.evaluate('()=>{const s=FORME_BOOTSTRAP.workspace.storage;return Object.fromEntries(FORME_BACKUP.keys.map(k=>[k,s.getItem(k)]));}')


def select_date(page,base,key):
    page.goto(base+'#plan',wait_until='domcontentloaded');page.locator('[data-action="plan-view"][data-view="month"]').click()
    today_button=page.locator('[data-action="plan-today"]')
    if today_button.count():today_button.click()
    offset=page.evaluate('d=>{const t=new Date(d+"T12:00:00"),n=new Date();return(t.getFullYear()-n.getFullYear())*12+t.getMonth()-n.getMonth();}',key)
    for _ in range(abs(offset)):page.locator('#month-next'if offset>0 else'#month-prev').click()
    page.locator('#month-date-'+str(int(key[-2:]))).click();page.locator('#date-plan-select').wait_for()


def saved_form(page,base,name):
    page.goto(base+'#nutrition',wait_until='domcontentloaded');page.locator('#food-tab-meal').click();page.locator('#meal-name').fill(name)


def run_case(page,base,name,label,width):
    key='forme-'+name;page.goto(base+'#progress',wait_until='domcontentloaded');page.locator('[data-action="backup-export"]').wait_for()
    dates=page.evaluate('()=>[-1,0,1].map(n=>{const d=new Date();d.setDate(d.getDate()+n);return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");})');yesterday,today,tomorrow=dates
    original=json.loads(snapshot(page)[key]);limit=200 if name=='saved-meals'else 2000
    assert len(original)==limit
    if name=='date-plans':select_date(page,base,tomorrow);page.locator('#date-plan-select').select_option('workout:yoga-flow');action=lambda:page.locator('[data-action="save-date-plan"]').click()
    elif name=='completed-workouts':select_date(page,base,yesterday);action=lambda:page.locator('[data-action="completion-add"]').click()
    else:saved_form(page,base,'NEW OVERFLOW');action=lambda:page.locator('[data-action="save-meal"]').click()
    before=snapshot(page);page.evaluate('()=>{qaWrites=[];const e=document.querySelector("#toast");e.textContent="";e.classList.remove("show");}');action()
    expected=page.evaluate('()=>FORME_LOCALE_CONTENT.translateText("storage.failed",FORME_I18N.create(FORME_BOOTSTRAP.workspace.storage).getLanguage())')
    page.wait_for_function('t=>document.querySelector("#toast").classList.contains("show")&&document.querySelector("#toast").textContent===t',arg=expected)
    assert snapshot(page)==before and page.evaluate('qaWrites')==[]
    if name=='date-plans':
        select_date(page,base,today);page.locator('#date-plan-select').select_option('workout:yoga-flow');page.locator('[data-action="save-date-plan"]').click()
        assert len(json.loads(snapshot(page)[key]))==limit and json.loads(snapshot(page)[key])[today]=='yoga-flow'
        page.locator('#date-plan-select').select_option('weekly');page.locator('[data-action="save-date-plan"]').click()
        select_date(page,base,tomorrow);page.locator('#date-plan-select').select_option('workout:yoga-flow');page.locator('[data-action="save-date-plan"]').click()
        expected_value={k:v for k,v in original.items()if k!=today};expected_value[tomorrow]='yoga-flow'
    elif name=='completed-workouts':
        page.goto(base+'#home',wait_until='domcontentloaded');page.locator('[data-action="today-completion-remove"]').click()
        select_date(page,base,yesterday);page.locator('[data-action="completion-add"]').click()
        actual=json.loads(snapshot(page)[key]);assert actual[yesterday]['id']=='cal-start'
        expected_value={k:v for k,v in original.items()if k!=today};expected_value[yesterday]=actual[yesterday]
    else:
        page.locator('#food-tab-saved').click();page.locator('[data-action="edit-saved-meal"][data-index="0"]').click();page.locator('#meal-name').fill('Edited at limit');page.locator('[data-action="save-meal"]').click()
        assert len(json.loads(snapshot(page)[key]))==limit and json.loads(snapshot(page)[key])[0]['name']=='Edited at limit'
        page.locator('[data-action="delete-saved-meal"][data-index="0"]').click();saved_form(page,base,'NEW ACCEPTED');page.locator('[data-action="save-meal"]').click()
        expected_value=original[1:]+[dict(name='NEW ACCEPTED',items=[dict(id='rice',grams='100')])]
    values=snapshot(page);assert json.loads(values[key])==expected_value and len(expected_value)==limit
    for other in before:
        if other not in [key,'forme-user-v1']:assert values[other]==before[other],other
    assert page.evaluate('localStorage.getItem("forme-unrelated-fixture")')=='keep'
    page.reload(wait_until='domcontentloaded');page.locator('#app h1,#app h2').first.wait_for();assert snapshot(page)==values
    page.goto(base+'#progress',wait_until='domcontentloaded')
    with page.expect_download()as info:page.locator('[data-action="backup-export"]').click()
    path=OUT.parent/'capacity-downloads'/(label+'.json');path.parent.mkdir(parents=True,exist_ok=True);info.value.save_as(path)
    archive=json.loads(path.read_text());assert page.evaluate('(a)=>FORME_BACKUP.validate(a)',archive)and archive['data'][key]==values[key]
    with page.expect_navigation(wait_until='domcontentloaded'):page.locator('#backup-file').set_input_files(str(path))
    page.locator('[data-action="backup-export"]').wait_for();assert snapshot(page)==values
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')and page.evaluate('innerWidth')<=width+1
    REPORT['cases'].append(dict(label=label,collection=name,limit=limit,refused=True,zeroWrites=True,oldDataKept=True,removeAndRetry=True,reload=True,actualJSONImport=True))


def main():
    OUT.parent.mkdir(parents=True,exist_ok=True);server=None;base=os.environ.get('FORME_CAPACITY_BASE')
    if not base:
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}/'
    try:
        with sync_playwright()as pw:
            args=['--no-sandbox'];pins=os.environ.get('FORME_TLS_SPKI','')
            if pins:args.append('--ignore-certificate-errors-spki-list='+pins)
            opts=dict(headless=True,args=args)
            if os.environ.get('FORME_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['FORME_CHROMIUM_EXECUTABLE']
            b=pw.chromium.launch(**opts)
            for name in ['date-plans','completed-workouts','saved-meals']:
                for language in ['bg','en','de']:
                    for width in [390,1280]:
                        for mode in ['online','offline']:
                            c=b.new_context(viewport=dict(width=width,height=900),is_mobile=width<600,has_touch=width<600,bypass_csp=False,accept_downloads=True,timezone_id='Europe/Budapest');observe(c,language);page=c.new_page()
                            if mode=='offline':
                                page.goto(base+'#progress',wait_until='domcontentloaded');page.wait_for_function('()=>!!navigator.serviceWorker.controller');c.set_offline(True)
                            label=f'{name}-{language}-{width}-{mode}';run_case(page,base,name,label,width);c.close();print(label,'refusal0writes/edit/remove/retry/reload/JSON passed',flush=True)
            b.close()
        assert len(REPORT['cases'])==36 and not any(REPORT[k]for k in ['errors','csp','productionRequests']),REPORT
        REPORT['passed']=True;print('36 native capacity/JSON cases passed;0JS/CSP/production requests')
    finally:
        if server:server.shutdown()
        OUT.write_text(json.dumps(REPORT,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
