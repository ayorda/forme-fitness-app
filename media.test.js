const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');

const source=fs.readFileSync('app.js','utf8');
const definition=source.split('\n').find(line=>line.startsWith('const image='));
const errorDefinition=source.split('\n').find(line=>line.startsWith('function handleMediaError('));
const videoDefinition=source.split('\n').find(line=>line.startsWith('function exerciseVideo('));
const context=vm.createContext({window:{FORME_EXERCISE_PHOTOS:{get:id=>id==='Test'?{origin:'ai',small:'media/exercises/Test-480.webp',large:'media/exercises/Test-960.webp'}:null}},esc:s=>String(s).replaceAll('&','&amp;').replaceAll('"','&quot;'),textFor:(_key,fallback)=>fallback});
vm.runInContext(definition+'\n'+videoDefinition+'\n'+errorDefinition+'\nthis.mediaError=handleMediaError;this.renderImage=image;this.renderVideo=exerciseVideo;',context);

test('missing media shows a local placeholder without a broken image',()=>{
  assert.match(context.renderImage({id:'Missing',name:'Missing'}),/Изображението предстои/);
  assert.doesNotMatch(context.renderImage({id:'Missing',name:'Missing'}),/<img/);
});

test('AI image uses responsive WebP and an honest error fallback',()=>{
  const html=context.renderImage({id:'Test',name:'Test'});
  assert.match(html,/Test-480.webp 480w, media\/exercises\/Test-960.webp 960w/);
  assert.match(html,/loading="lazy"/);
  assert.match(html,/AI визуализация/);
  assert.match(html,/data-media-fallback="exercise"/);assert.doesNotMatch(html,/onerror=/);
});
test('exercise detail requests a readable full frame while cards retain lazy smaller sizing',()=>{
 const card=context.renderImage({id:'Test',name:'Test'}),detail=context.renderImage({id:'Test',name:'Test'},true);
 assert.match(card,/sizes="\(max-width:780px\) 100vw, 33vw"/);
 assert.match(detail,/sizes="\(max-width:780px\) calc\(100vw - 36px\), 704px"/);
 assert.match(detail,/loading="lazy"/);assert.match(detail,/data-media-fallback="exercise"/);
});
test('unapproved or unsafe video paths remain clearly pending',()=>{
 for(const video of [undefined,{approved:false,src:'media/exercise-videos/pullup.mp4',credit:'Author',source:'https://example.test'}, {approved:true,src:'https://example.test/video.mp4',credit:'Author',source:'https://example.test'}, {approved:true,src:'media/exercise-videos/../other.mp4',credit:'Author',source:'https://example.test'}, {approved:true,src:'media/exercise-videos/pullup.mp4',credit:'Author',source:'javascript:alert(1)'}]){
  const html=context.renderVideo({name:'Test',demoVideo:video});assert.match(html,/Видео демонстрацията предстои/);assert.doesNotMatch(html,/<video/);
 }
});
test('approved local video has controls, no autoplay, source credit and an error fallback',()=>{
 const html=context.renderVideo({name:'Test',demoVideo:{approved:true,src:'media/exercise-videos/pullup.mp4',credit:'Author',source:'https://example.test/source',license:'CC BY-SA 4.0',licenseUrl:'https://creativecommons.org/licenses/by-sa/4.0/'}});
 assert.match(html,/<video controls playsinline preload="none"/);assert.doesNotMatch(html,/autoplay/);assert.match(html,/Author/);
 assert.doesNotMatch(html,/onerror=/);const video={tagName:'VIDEO',dataset:{mediaFallback:'video'},hidden:false,nextElementSibling:{hidden:true}};
 context.mediaError({target:video});assert.equal(video.hidden,true);assert.equal(video.nextElementSibling.hidden,false);
});

test('reviewed Coverr real footage renders with visible licence and no AI disclosure',()=>{
 const video={approved:true,origin:'filmed',reviewStatus:'accepted-internal',src:'media/exercise-videos/dips-v2.mp4',poster:'media/exercise-videos/dips-v2-poster.jpg',width:960,height:540,credit:'Coverr',source:'https://coverr.co/videos/a-man-does-bar-dips',license:'Coverr License',licenseUrl:'https://coverr.co/license'};
 const html=context.renderVideo({id:'Parallel_Bar_Dips',name:'Test',demoVideo:video});
 assert.match(html,/<video controls playsinline preload="none"/);assert.match(html,/<\/video><p class="error" hidden>/);
 assert.match(html,/Coverr License/);assert.doesNotMatch(html,/video-disclosure|computer-generated|Компютърно генерирана|autoplay|<canvas/);
 for(const bad of [{reviewStatus:'pending'},{origin:'ai-image-to-video'},{license:'Pexels'},{licenseUrl:'https://example.test/license'},{source:'https://coverr.co.evil.test/videos/test'},{source:'https://coverr.co/videos/a-man-does-bar-dips?redirect=elsewhere'},{approved:false}])assert.doesNotMatch(context.renderVideo({name:'Test',demoVideo:{...video,...bad}}),/<video/);
});
test('retired AI metadata cannot bypass the real-footage player using a real licence',()=>{
 for(const license of [{license:'CC BY-SA 4.0',licenseUrl:'https://creativecommons.org/licenses/by-sa/4.0/'},{license:'Coverr License',licenseUrl:'https://coverr.co/license'}]){
  const video={approved:true,origin:'ai-image-to-video',generator:'wan3_0',reviewStatus:'accepted-internal',src:'media/exercise-videos/never-published.mp4',credit:'QA',source:'https://coverr.co/videos/a-man-does-bar-dips',...license};
  assert.doesNotMatch(context.renderVideo({name:'Test',demoVideo:video}),/<video/);
 }
});
test('Vimeo CC BY3 player requires reviewed filmed provenance and an exact canonical clip URL',()=>{
 const video={approved:true,origin:'filmed',provider:'Vimeo',reviewStatus:'accepted-internal',src:'media/exercise-videos/tuck-front-lever-real-v1.mp4',credit:'Uncommon / Vimeo',source:'https://vimeo.com/172836001',license:'CC BY 3.0',licenseUrl:'https://creativecommons.org/licenses/by/3.0/'};
 assert.match(context.renderVideo({name:'Test',demoVideo:video}),/<video controls playsinline preload="none"/);
 for(const bad of [{origin:'ai-image-to-video'},{origin:undefined},{provider:'Other'},{reviewStatus:'pending'},{source:'https://vimeo.com.evil.test/172836001'},{source:'https://vimeo.com/172836001?redirect=other'},{source:'https://player.vimeo.com/video/172836001'},{source:'https://vimeo.com/channels/other/172836001'},{license:'CC BY-NC 3.0'},{licenseUrl:'https://creativecommons.org/licenses/by-nc/3.0/'},{approved:false}])assert.doesNotMatch(context.renderVideo({name:'Test',demoVideo:{...video,...bad}}),/<video/);
});
test('Pexels player accepts only reviewed filmed clips with canonical source and exact licence',()=>{
 const video={approved:true,origin:'filmed',reviewStatus:'accepted-internal',src:'media/exercise-videos/pushups-real-v1.mp4',credit:'Ketut Subiyanto / Pexels',source:'https://www.pexels.com/video/man-doing-a-push-up-at-the-gym-4742661/',license:'Pexels',licenseUrl:'https://www.pexels.com/license/'};
 assert.match(context.renderVideo({id:'Pushups',name:'Pushups',demoVideo:video}),/<video controls playsinline preload="none"/);
 assert.equal((context.renderVideo({id:'Pushups',name:'Pushups',demoVideo:video}).match(/style="text-decoration:underline"/g)||[]).length,2,'licence/source links remain identifiable without colour');
 for(const bad of [{reviewStatus:'pending'},{origin:'ai-image-to-video'},{origin:undefined},{source:'https://www.pexels.com.evil.test/video/man-4742661/'},{source:'https://www.pexels.com/video/man-4742661/?redirect=elsewhere'},{source:'https://www.pexels.com/video/man/'},{licenseUrl:'https://www.pexels.com/license/?other'},{approved:false}])assert.doesNotMatch(context.renderVideo({name:'Test',demoVideo:{...video,...bad}}),/<video/);
});
test('Commons CC BY3 player accepts the reviewed rings source without opening a generic licence bypass',()=>{
 const c=vm.createContext({window:{}});for(const f of ['exercise-art.js','data.js'])vm.runInContext(fs.readFileSync(f,'utf8'),c);
 const ex=c.window.FORME_DATA.exercises.find(e=>e.id==='Iron_Cross'),video=ex.demoVideo;
 assert.match(context.renderVideo(ex),/<video controls playsinline preload="none"/);
 assert.match(context.renderVideo(ex),/Jerome Poynton \/ Wikimedia Commons/);assert.match(context.renderVideo(ex),/CC BY 3.0/);
 for(const bad of [{provider:'Other'},{provider:'Vimeo'},{origin:undefined},{origin:'animation'},{reviewStatus:'pending'},{approved:false},{source:video.source+'?redirect=other'},{source:video.source.replace('commons.wikimedia.org','commons.wikimedia.org.evil.test')},{source:'https://commons.wikimedia.org/wiki/File:Unknown.webm'},{license:'CC BY-NC 3.0'},{licenseUrl:'https://example.test/license'}])assert.doesNotMatch(context.renderVideo({...ex,demoVideo:{...video,...bad}}),/<video/);
});
test('v6 adds only Iron Cross after the preserved 33 clips and keeps source limitations visible',()=>{
 const c=vm.createContext({window:{}});for(const f of ['exercise-art.js','data.js','interface-translations.js'])vm.runInContext(fs.readFileSync(f,'utf8'),c);
 const m=JSON.parse(fs.readFileSync('media/exercise-videos/manifest.json','utf8'));
 assert.deepEqual(m.entries.slice(33).map(e=>e.exerciseId),['Iron_Cross']);
 assert.deepEqual([m.productionPolicy.requestedBatchSize,m.productionPolicy.deliveredBatchSize,m.productionPolicy.pendingBatchSize],[15,1,14]);
 assert.equal(c.window.FORME_DATA.exercises.filter(e=>!e.demoVideo).length,14);
 for(const [lang,limit]of [['bg','не е урок за начинаещи'],['en','not a beginner lesson'],['de','keine Anfängeranleitung']])assert.ok(c.window.FORME_INTERFACE_TRANSLATIONS.get('exercises.videoCue.Iron_Cross',lang).includes(limit));
 const e=m.entries[33];assert.equal(e.poster.sourceTime,2.5);assert.equal(e.variants[0].frames,120);assert.equal(e.visualStandard.motion.fullMovement,true);
});
test('the ten additions bind distinct active exercises with localized cues',()=>{
 const c=vm.createContext({window:{FORME_EXERCISE_ART:{url:()=> 'placeholder'}}});
 vm.runInContext(fs.readFileSync('data.js','utf8'),c);vm.runInContext(fs.readFileSync('interface-translations.js','utf8'),c);
 const ids=['Pushups','Pullups','Plank','Bench_Dips','Childs_Pose','Arm_Circles','Shoulder_Stretch','Cat_Stretch','Seated_Floor_Hamstring_Stretch','Bodyweight_Squat'];
 assert.equal(c.window.FORME_DATA.exercises.length,48);assert.equal(c.window.FORME_DATA.exercises.some(e=>e.id==='Handstand_Pushups'),false);
 for(const id of ids){const ex=c.window.FORME_DATA.exercises.find(ex=>ex.id===id);assert.equal(ex.demoVideo.license,'Pexels');assert.match(context.renderVideo(ex),/<video controls/);for(const lang of ['bg','en','de'])assert.ok(c.window.FORME_INTERFACE_TRANSLATIONS.get('exercises.videoCue.'+id,lang));}
});

test('second batch binds exactly ten new exercises and preserves existing video coverage',()=>{
 const c=vm.createContext({window:{}});
 for(const f of ['exercise-art.js','data.js','interface-translations.js'])vm.runInContext(fs.readFileSync(f,'utf8'),c);
 const ids=["Mountain_Climbers", "Butt_Lift_Bridge", "Dancers_Stretch", "Groin_and_Back_Stretch", "Kneeling_Hip_Flexor", "Calf_Stretch_Hands_Against_Wall", "Handstand", "Frog_Stand", "Ring_Muscle_Up", "Hanging_Leg_Raise"];const entries=JSON.parse(fs.readFileSync('media/exercise-videos/manifest.json','utf8')).entries;
 assert.equal(entries.length,34);assert.equal(new Set(entries.map(e=>e.exerciseId)).size,34);
 assert.deepEqual(entries.slice(11,21).map(e=>e.exerciseId),ids);
 for(const id of ids){const ex=c.window.FORME_DATA.exercises.find(e=>e.id===id);assert.equal(ex.demoVideo.origin,'filmed');assert.match(context.renderVideo(ex),/<video controls playsinline preload="none"/);for(const lang of ['bg','en','de'])assert.ok(c.window.FORME_INTERFACE_TRANSLATIONS.get('exercises.videoCue.'+id,lang));}
 assert.equal(c.window.FORME_DATA.exercises.filter(e=>e.demoVideo).length,34);
});

test('delegated image failures reveal the matching food or exercise fallback',()=>{
 for(const kind of ['food','exercise']){const picture={hidden:false},changes=[];const visual={classList:{add:name=>changes.push(name)}};const target={tagName:'IMG',dataset:{mediaFallback:kind},closest:selector=>selector==='picture'?picture:selector===(kind==='food'?'.food-visual':'.photo-visual')?visual:null};context.mediaError({target});assert.equal(picture.hidden,true);assert.deepEqual(changes,['media-pending']);}
});
test('DVIDS player requires a reviewed real official source and displays its mandatory notice',()=>{
 const video={approved:true,origin:'filmed',reviewStatus:'accepted-internal',src:'media/exercise-videos/side-bridge-real-v1.mp4',credit:'CPT Matthew Holfinger / DVIDS',source:'https://www.dvidshub.net/video/640254/side-plank',license:'Public domain (U.S. Government)',licenseUrl:'https://www.dvidshub.net/about/copyright'};
 const html=context.renderVideo({name:'Side plank',demoVideo:video});assert.match(html,/<video controls playsinline preload="none"/);assert.match(html,/class="subtle video-government-notice"/);
 assert.ok(html.includes('The appearance of U.S. Department of War (DoW) visual information does not imply or constitute DoW endorsement.'));
 for(const bad of [{source:'https://www.dvidshub.net.evil.test/video/640254/side-plank'},{source:video.source+'?redirect=elsewhere'},{licenseUrl:'https://example.test'},{origin:'ai-image-to-video'},{reviewStatus:'pending'},{approved:false}])assert.doesNotMatch(context.renderVideo({name:'Test',demoVideo:{...video,...bad}}),/<video/);
 const stock=context.renderVideo({name:'Stock',demoVideo:{...video,license:'Pexels',licenseUrl:'https://www.pexels.com/license/',source:'https://www.pexels.com/video/test-123/'}});assert.doesNotMatch(stock,/video-government-notice/);
});
test('the same requested ten is completed by five source-qualified additions',()=>{
 const c=vm.createContext({window:{}});for(const f of ['exercise-art.js','data.js','interface-translations.js'])vm.runInContext(fs.readFileSync(f,'utf8'),c);
 const manifest=JSON.parse(fs.readFileSync('media/exercise-videos/manifest.json','utf8')),ids=['Side_Bridge','Australian_Rows','L_Sit','Pistol_Squat','Pike_Pushups'];
 const added=['Tuck_Front_Lever','Hip_Circles_prone','Kneeling_Forearm_Stretch','Toes_to_Bar','Chinups'];assert.deepEqual(manifest.entries.slice(26,31).map(e=>e.exerciseId),added);
 assert.deepEqual(manifest.entries.slice(21,26).map(e=>e.exerciseId),ids);
 for(const id of ids){const ex=c.window.FORME_DATA.exercises.find(e=>e.id===id);assert.match(context.renderVideo(ex),/<video controls/);for(const lang of ['bg','en','de'])assert.ok(c.window.FORME_INTERFACE_TRANSLATIONS.get('exercises.videoCue.'+id,lang));}
});
test('the previous five keeps its two delivered clips and visible framing limits',()=>{
 const c=vm.createContext({window:{}});for(const f of ['exercise-art.js','data.js','interface-translations.js'])vm.runInContext(fs.readFileSync(f,'utf8'),c);
 const manifest=JSON.parse(fs.readFileSync('media/exercise-videos/manifest.json','utf8')),policy=manifest.productionPolicy;
 assert.deepEqual(manifest.entries.slice(31,33).map(e=>e.exerciseId),['Spinal_Stretch','Standing_Hip_Circles']);
 for(const [lang,seated,hip]of [['bg','стъпалата и подготовката на стола не се виждат','Показан е само единият крак'],['en','feet and chair setup are not shown','Only one leg is demonstrated'],['de','Füße und Stuhlaufstellung sind nicht sichtbar','Gezeigt wird nur ein Bein']]){
  assert.ok(c.window.FORME_INTERFACE_TRANSLATIONS.get('exercises.videoCue.Spinal_Stretch',lang).includes(seated));
  assert.ok(c.window.FORME_INTERFACE_TRANSLATIONS.get('exercises.videoCue.Standing_Hip_Circles',lang).includes(hip));
 }
});
test('the bounded wrist stretch is disclosed in every language and never called a complete exit',()=>{
 const c=vm.createContext({window:{}});for(const f of ['exercise-art.js','data.js','interface-translations.js'])vm.runInContext(fs.readFileSync(f,'utf8'),c);
 const e=JSON.parse(fs.readFileSync('media/exercise-videos/manifest.json','utf8')).entries.find(e=>e.exerciseId==='Kneeling_Forearm_Stretch');
 assert.equal(e.visualStandard.motion.fullMovement,false);assert.equal(e.visualStandard.motion.exitShown,false);
 for(const [lang,limit]of [['bg','освобождаването на опората не е показано'],['en','support release is not shown'],['de','Lösen der Stütze wird nicht gezeigt']])assert.ok(c.window.FORME_INTERFACE_TRANSLATIONS.get('exercises.videoCue.Kneeling_Forearm_Stretch',lang).includes(limit));
});
test('unmarked and unrelated media errors do not hide arbitrary content',()=>{
 for(const target of [undefined,{tagName:'IMG',dataset:{},hidden:false},{tagName:'VIDEO',dataset:{mediaFallback:'food'},hidden:false},{tagName:'DIV',dataset:{mediaFallback:'exercise'},hidden:false}]){context.mediaError({target});if(target)assert.equal(target.hidden,false);}
});

test('shipped video matches the catalogue, licensed source and immutable byte manifest',()=>{
 const crypto=require('node:crypto');
 const c=vm.createContext({window:{FORME_EXERCISE_ART:{url:()=> 'placeholder'}}});
 vm.runInContext(fs.readFileSync('data.js','utf8'),c);
 const manifest=JSON.parse(fs.readFileSync('media/exercise-videos/manifest.json','utf8'));
 const available=c.window.FORME_DATA.exercises.filter(ex=>ex.demoVideo?.approved);
 assert.equal(available.length,manifest.entries.length);assert.equal(available.length,34);
 for(const entry of manifest.entries){
  const ex=available.find(ex=>ex.id===entry.exerciseId);assert.ok(ex);
  assert.equal(ex.demoVideo.source,entry.sourcePage);assert.equal(ex.demoVideo.license,entry.license);assert.equal(ex.demoVideo.licenseUrl,entry.licenseUrl);
  assert.equal(entry.origin,'filmed');assert.equal(entry.rightsReview.useContext,'integrated-instructional-app');
  if(entry.license==='Pexels'){assert.equal(entry.sourceMetadataSnapshot.license,'Pexels');assert.equal(entry.sourceMetadataSnapshot.published,true);assert.equal(entry.sourceMetadataSnapshot.status,'approved');}
  else if(entry.license==='Coverr License'){assert.equal(entry.sourceMetadataSnapshot.isAiGenerated,false);assert.equal(entry.sourceMetadataSnapshot.isPremium,false);}
  else if(entry.license==='Public domain (U.S. Government)'){assert.equal(entry.sourceMetadataSnapshot.publicDomain,true);assert.equal(entry.sourceMetadataSnapshot.thirdPartyCopyrightFlag,false);assert.ok(context.renderVideo(ex).includes(entry.rightsReview.requiredNotice));}
  else if(entry.license==='CC BY 3.0'){assert.ok(['Vimeo','Wikimedia Commons'].includes(entry.sourceMetadataSnapshot.provider));assert.equal(entry.sourceMetadataSnapshot.sourceSha256,entry.sourceSha256);assert.match(context.renderVideo(ex),/<video controls/);}
  else{assert.equal(entry.license,'CC BY-SA 4.0');assert.equal(entry.sourceMetadataSnapshot.extmetadata.LicenseShortName.value,'CC BY-SA 4.0');}
  assert.equal(entry.adaptationLicense,entry.license);assert.ok(entry.changes);assert.ok(entry.review.limitations);
  for(const v of entry.variants){const bytes=fs.readFileSync(v.path);assert.equal(bytes.length,v.bytes);assert.ok(bytes.length<1024*1024);assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),v.sha256);}
  assert.ok(entry.variants.some(v=>v.path===ex.demoVideo.src&&v.codec==='h264'));
  assert.equal(ex.demoVideo.poster,entry.poster.path);const poster=fs.readFileSync(entry.poster.path);assert.equal(poster.length,entry.poster.bytes);assert.equal(poster.readUInt16BE(0),0xffd8);assert.equal(crypto.createHash('sha256').update(poster).digest('hex'),entry.poster.sha256);
 }
});
test('video poster accepts only local actual-frame JPEG paths and reserves undistorted dimensions',()=>{
 const video={approved:true,src:'media/exercise-videos/pullup.mp4',credit:'Author',source:'https://example.test/source',license:'CC BY-SA 4.0',licenseUrl:'https://creativecommons.org/licenses/by-sa/4.0/'};
 const html=context.renderVideo({name:'Test',demoVideo:{...video,poster:'media/exercise-videos/frame-v1.jpg',width:720,height:720}});
 assert.match(html,/poster="media\/exercise-videos\/frame-v1\.jpg"/);assert.match(html,/width="720" height="720"/);
 for(const poster of ['https://example.test/leak.jpg','javascript:alert(1)','media/exercise-videos/../other.jpg','media/exercise-videos/fake.svg']) {
  const result=context.renderVideo({name:'Test',demoVideo:{...video,poster,width:NaN,height:-1}});assert.doesNotMatch(result,/ poster=/);assert.match(result,/width="854" height="480"/);
 }
});
test('real clip renders a licence, change notice and localized technique cue without autoplay',()=>{
 const c=vm.createContext({window:{FORME_EXERCISE_ART:{url:()=> 'placeholder'}}});vm.runInContext(fs.readFileSync('data.js','utf8'),c);
 const ex=c.window.FORME_DATA.exercises.find(ex=>ex.id==='Parallel_Bar_Dips');
 const html=context.renderVideo(ex);assert.match(html,/https:\/\/coverr\.co\/license/);assert.match(html,/Coverr/);assert.match(html,/Съкратено, компресирано, без звук/);assert.doesNotMatch(html,/autoplay|onerror=/);
});
test('cards and details carry no visible AI overlay badge while alt text keeps the AI disclosure',()=>{
 const fs=require('node:fs');const app=fs.readFileSync('app.js','utf8');
 assert.doesNotMatch(app,/class="media-ai-tag"/);
 assert.match(app,/alt="[^"]*\$\{textFor\('media\.aiVisual','AI визуализация'\)\}" data-media-fallback="exercise"/);
 assert.match(app,/alt="[^"]*\$\{textFor\('media\.aiVisual','AI визуализация'\)\}" data-media-fallback="food"/);
 assert.match(app,/exercise-photo-credit/);
});
