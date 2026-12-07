const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');

const docs=['README.md','DEV.md','DEMO.md','QA-MOBILE.md','QA-ACCESSIBILITY.md','QA-PWA-UPDATE.md','QA-RESILIENCE.md','MEDIA-DELIVERY-CHECKLIST.md','CONTENT-AUDIT.md','ROADMAP.md','QA-AUDIO.md','QA-JOURNAL.md','QA-SKILLS.md','QA-RECOVERY.md','QA-PERSONALIZATION.md','MASTER-ACCEPTANCE.md','ACCOUNT-SETUP.md','ACCOUNT-ARCHITECTURE.md','QA-ACCOUNTS.md','ACCOUNT-LIVE-TEST.md','PAYMENTS-PLAN.md','QA-MIGRATION.md','CLOUD-ARCHITECTURE.md','QA-SYNC.md','PRIVACY.md','MAINTENANCE.md','QA-PRIVACY.md','QA-PERSISTENT-LOGIN.md','QA-MAINTENANCE.md','ACCESS-ARCHITECTURE.md','QA-ACCESS.md','SERVICES-ARCHITECTURE.md','QA-SERVICES.md','AUTO-SYNC-ARCHITECTURE.md','QA-AUTO-SYNC.md','LOCAL-DATA-CONTROLS.md','QA-LOCAL-COPIES.md','QA-SAFE-RESTORE.md','SECURITY-REVIEW.md','RETENTION-PROCESS-DRAFT.md','BROWSER-SECURITY.md','QA-BROWSER-SECURITY.md','QA-CSV-EXPORT.md','QA-ARCHIVE-MERGE.md','QA-JOURNAL-CAPACITY.md','QA-JOURNAL-SIZE.md','QA-PROGRESS-NOTES.md','QA-STORAGE-CAPACITY.md','QA-MEAL-TAGS.md','QA-MEAL-CAPACITY.md','QA-NUTRITION-DAY-UNDO.md','QA-MEAL-BATCHES.md','QA-JOURNAL-COPY.md','QA-DAY-BATCHES.md','QA-PLATE-SUBMIT.md','QA-PROGRESS-IDENTITY.md','QA-ARCHIVE-READ.md','QA-ARCHIVE-REFRESH.md'];

function localRefs(html){
 return [...html.matchAll(/(?:src|href)="([^"]+)"/g)]
  .map(m=>m[1])
  .filter(target=>!/^(https?:|mailto:|#|data:)/.test(target))
  .map(target=>target.replace(/^\.\//,'').split('#')[0])
  .filter(Boolean);
}

test('every local link in the documentation resolves to a real file',()=>{
 let checked=0;
 for(const doc of docs){
  const text=fs.readFileSync(doc,'utf8');
  for(const m of text.matchAll(/\]\(([^)\s]+)\)/g)){
   const target=m[1];
   if(/^(https?:|mailto:|#)/.test(target))continue;
   const path=target.replace(/^\.\//,'').split('#')[0];
   if(!path)continue;
   assert.ok(fs.existsSync(path.split('?')[0]),`${doc}: broken local link -> ${target}`);
   checked++;
  }
 }
 assert.ok(checked>=20,'sanity: the docs contain plenty of local links');
});

test('the app shell references only files that exist',()=>{
 const html=fs.readFileSync('index.html','utf8');
 const refs=localRefs(html);
 assert.ok(refs.length>=20,'sanity: the shell links its assets');
 for(const path of refs)
  assert.ok(fs.existsSync(path.split('?')[0]),`index.html references a missing file -> ${path}`);
});

test('every shell asset is listed in the service worker for offline use',()=>{
 const html=fs.readFileSync('index.html','utf8');
 const sw=fs.readFileSync('service-worker.js','utf8');
 const assetsBlock=sw.match(/const ASSETS = \[([\s\S]*?)\];/);
 assert.ok(assetsBlock,'service worker declares its ASSETS list');
 const assets=new Set([...assetsBlock[1].matchAll(/'([^']+)'/g)].map(m=>m[1].replace(/^\.\//,'')).filter(Boolean));
 assert.ok(assets.size>=20,'sanity: the offline asset list is populated');
 for(const path of localRefs(html))
  assert.ok(assets.has(path),`index.html asset "${path}" is not cached for offline use`);
 for(const path of assets)
  assert.ok(fs.existsSync(path.split('?')[0]),`service worker caches a missing file -> ${path}`);
});
