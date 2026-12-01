"""Real viewport, full assistance text, native controls and JSON roundtrip under CSP."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import os
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('FORME_NOTES_REPORT',ROOT/'qa-results/progress-notes.json'))
REPORT=dict(cases=[],errors=[],csp=[],productionRequests=[])
FIXTURE=(ROOT/'qa/journal-size-fixtures.js').read_text()
SEED=r"""({language,theme,large})=>{
 if(!['http:','https:'].includes(location.protocol)||localStorage.getItem('qa-notes-seeded'))return;
 localStorage.setItem('qa-notes-seeded','true');localStorage.setItem('forme-language',language);localStorage.setItem('forme-theme',JSON.stringify(theme));
 let data=large?journalSizeFixture('progress',2000000):{version:1,goal:{workoutsPerWeek:3,minutesPerWeek:90},sessions:[{id:'notes-old-workout',workoutId:'cal-start',date:'2020-01-02',minutes:12}],sets:[
 {id:'notes-old-ascii',exerciseId:'Pushups',date:'2020-01-01',kind:'reps',value:8,weightKg:12.55,assistance:'A'.repeat(110)},
 {id:'notes-old-url',exerciseId:'Plank',date:'2020-01-01',kind:'seconds',value:45,weightKg:12.55,assistance:('https://example.invalid/'+ 'b'.repeat(120)).slice(0,120)},
 {id:'notes-old-emoji',exerciseId:'Pullups',date:'2020-01-01',kind:'reps',value:6,weightKg:12.55,assistance:'🧘'.repeat(60)}]};
 if(large){data.sets.forEach(x=>x.assistance='A'.repeat(110));data.sessions.splice(-10);}
 localStorage.setItem('forme-progress-v1',JSON.stringify(data));localStorage.setItem('forme-unrelated-fixture','keep');
 localStorage.setItem('forme-favorites',JSON.stringify({exercises:['Plank','Handstand_Pushups'],workouts:['cal-start'],foods:['rice']}));
}"""


class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass


def observe(c,language,theme,large):
    c.add_init_script(FIXTURE+'\n('+SEED+')('+json.dumps(dict(language=language,theme=theme,large=large))+')')
    c.expose_binding('qaNotesViolation',lambda source,d:REPORT['csp'].append(d))
    c.add_init_script('document.addEventListener("securitypolicyviolation",e=>void qaNotesViolation(e.effectiveDirective));')
    for host in ['identitytoolkit.googleapis.com','securetoken.googleapis.com','firestore.googleapis.com']:
        c.route('https://'+host+'/**',lambda r:(REPORT['productionRequests'].append(r.request.url),r.abort())[-1])
    c.on('page',lambda p:p.on('pageerror',lambda e:REPORT['errors'].append(str(e))))


def snapshot(page):
    return page.evaluate('()=>{const s=FORME_BOOTSTRAP.workspace.storage;return Object.fromEntries(FORME_BACKUP.keys.map(k=>[k,s.getItem(k)]));}')


def layout(page,width):
    actual=page.evaluate('()=>({inner:innerWidth,client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth})')
    assert actual['inner']<=width+1 and actual['client']==width and actual['scroll']<=width+1,actual
    return actual


def full_text(locator,note,width):
    assert note in locator.inner_text(),('note truncated',locator.inner_text())
    bounds=locator.evaluate('''e=>{const r=document.createRange();r.selectNodeContents(e);return {client:e.clientWidth,scroll:e.scrollWidth,rects:Array.from(r.getClientRects(),x=>({left:x.left,right:x.right}))};}''')
    assert bounds['scroll']<=bounds['client']+1,bounds
    assert all(r['left']>=-1 and r['right']<=width+1 for r in bounds['rects']),bounds


def run_case(page,base,language,theme,width,large,label):
    page.goto(base+'#progress',wait_until='domcontentloaded');page.locator('#log-workout-id').wait_for();page.evaluate('()=>document.fonts.ready')
    before=snapshot(page);original=json.loads(before['forme-progress-v1']);layout(page,width)
    candidates=[original['sets'][1]]if large else[x for x in original['sets']if x['id'].startswith('notes-old-')]
    for record in candidates:
        ex=record['exerciseId'];note=record['assistance']
        row=page.locator('.pr-entry').filter(has=page.locator('[data-action="progress-pick-exercise"][data-id="'+ex+'"]')).filter(has_text=note)
        full_text(row.locator('small'),note,width)
        page.locator('#trend-exercise').select_option(ex)
        option=page.locator('#trend-context option').filter(has_text=note)
        if option.count():page.locator('#trend-context').select_option(option.first.get_attribute('value'))
        layout(page,width)
        full_text(page.locator('.exercise-trend .trend-caption'),note,width)
        row.locator('[data-action="progress-pick-exercise"]').click()
        assert page.locator('#set-assistance').input_value()==note
        assert page.locator('#set-weight').input_value()=='12.55'
        layout(page,width);full_text(page.locator('#set-best-hint'),note,width)
    for record in candidates:
        row=page.locator('.progress-entry').filter(has=page.locator('[data-action="progress-remove"][data-id="'+record['id']+'"]'))
        if row.count():full_text(row.locator('small'),record['assistance'],width)
    page.locator('#log-workout-id').select_option('yoga-flow');page.locator('#log-workout-date').fill('2026-12-01');page.locator('#log-workout-minutes').fill('15')
    page.locator('[data-action="progress-workout"]').click()
    after_workout=json.loads(snapshot(page)['forme-progress-v1'])
    assert after_workout['sessions'][:-1]==original['sessions']and after_workout['sets']==original['sets']
    assert after_workout['sessions'][-1]['workoutId']=='yoga-flow'
    page.locator('#set-exercise').select_option('Pushups');page.locator('#set-kind').select_option('reps');page.locator('#set-value').fill('9');page.locator('#set-date').fill('2026-12-01');page.locator('#set-weight').fill('24.5');page.locator('#set-assistance').fill('B'*120)
    page.locator('[data-action="progress-set"]').click();layout(page,width)
    after=json.loads(snapshot(page)['forme-progress-v1']);new=after['sets'][-1]
    assert after['sets'][:-1]==original['sets']and new['assistance']=='B'*120 and new['weightKg']==24.5
    row=page.locator('.progress-entry').filter(has=page.locator('[data-action="progress-remove"][data-id="'+new['id']+'"]'))
    full_text(row.locator('small'),'B'*120,width)
    row.locator('[data-action="progress-remove"]').click();assert json.loads(snapshot(page)['forme-progress-v1'])['sets']==original['sets']
    page.locator('[data-action="progress-undo-remove"]').click();values=snapshot(page)
    assert json.loads(values['forme-progress-v1'])==after
    for key in before:
        if key!='forme-progress-v1':assert values[key]==before[key],key
    assert page.evaluate('localStorage.getItem("forme-unrelated-fixture")')=='keep'
    page.reload(wait_until='domcontentloaded');page.locator('#log-workout-id').wait_for();assert snapshot(page)==values;metrics=layout(page,width)
    with page.expect_download()as info:page.locator('[data-action="backup-export"]').click()
    path=OUT.parent/'notes-downloads'/(label+'.json');path.parent.mkdir(parents=True,exist_ok=True);info.value.save_as(path)
    archive=json.loads(path.read_text());assert page.evaluate('(a)=>FORME_BACKUP.validate(a)',archive)
    assert archive['data']['forme-progress-v1']==values['forme-progress-v1']
    with page.expect_navigation(wait_until='domcontentloaded'):page.locator('#backup-file').set_input_files(str(path))
    page.locator('#log-workout-id').wait_for();assert snapshot(page)==values;layout(page,width)
    if language=='bg'and theme=='dark'and width==390 and not large and label.endswith('online'):
        page.locator('.pr-board').screenshot(path=str(OUT.parent/'notes-pr-mobile.png'))
        page.locator('.exercise-trend').screenshot(path=str(OUT.parent/'notes-trend-mobile.png'))
    REPORT['cases'].append(dict(label=label,language=language,theme=theme,width=width,large=large,metrics=metrics,fullNotes=True,nativeActions=True,oldHistoryKept=True,undo=True,reload=True,actualJSONRoundtrip=True))


def main():
    OUT.parent.mkdir(parents=True,exist_ok=True);server=None;base=os.environ.get('FORME_NOTES_BASE')
    if not base:
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}/'
    try:
        with sync_playwright()as p:
            args=['--no-sandbox'];pins=os.environ.get('FORME_TLS_SPKI','')
            if pins:args.append('--ignore-certificate-errors-spki-list='+pins)
            options=dict(headless=True,args=args)
            if os.environ.get('FORME_CHROMIUM_EXECUTABLE'):options['executable_path']=os.environ['FORME_CHROMIUM_EXECUTABLE']
            browser=p.chromium.launch(**options)
            for large in [False,True]:
                for language in ['bg','en','de']:
                    for theme in (['dark']if large else['dark','light']):
                        for width in ([320,390]if large else[320,390,1280]):
                            c=browser.new_context(bypass_csp=False,viewport=dict(width=width,height=900),is_mobile=width<600,has_touch=width<600,accept_downloads=True);observe(c,language,theme,large)
                            page=c.new_page();label=f'{language}-{theme}-{width}-'+('large'if large else'notes')
                            run_case(page,base,language,theme,width,large,label+'-online');page.wait_for_function('()=>!!navigator.serviceWorker.controller')
                            c.set_offline(True);run_case(page,base,language,theme,width,large,label+'-offline');c.close();print(label,'full text/viewport/native actions/JSON online+offline passed',flush=True)
            browser.close()
        assert len(REPORT['cases'])==48 and not any(REPORT[k]for k in ['errors','csp','productionRequests']),REPORT
        REPORT['passed']=True;print('48 real viewport/native action/JSON cases passed;0JS/CSP/production requests')
    finally:
        if server:server.shutdown()
        OUT.write_text(json.dumps(REPORT,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
