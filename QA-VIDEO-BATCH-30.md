# Видео QA — довършване на същата партида, v0.17.0

**Обхват:**5 нови допълнения към предходните5 от заявени10. Общо31 от48 активни упражнения с демонстрация;17 остават. Задача2.4 остава частична; целият план остава13/20 основи +7 недовършени и общо приемане. Без автоматична следваща партида.

| Упражнение | Автор / източник | Интервал | Краен MP4 |
|---|---|---|---|
| `Tuck_Front_Lever` | [Uncommon](https://vimeo.com/172836001) | 0.000–15.750s | 700×720, 378 кадъра, 928301B |
| `Hip_Circles_prone` | [Spacer Mobility](https://vimeo.com/1122153338) | 0.000–9.000s | 960×540, 216 кадъра, 545017B |
| `Kneeling_Forearm_Stretch` | [Uncommon](https://vimeo.com/510228780) | 119.000–130.500s | 854×640, 276 кадъра, 901788B |
| `Toes_to_Bar` | [Rugby Renegade](https://vimeo.com/106370063) | 11.000–16.500s | 640×500, 132 кадъра, 526896B |
| `Chinups` | [The Art of Coaching](https://vimeo.com/235258413) | 0.000–5.750s | 720×720, 138 кадъра, 928352B |

Общо **3830354B / 1140 кадъра /47.500s**,24fps,MP4/H264Main3.1/yuv420p/faststart/noaudio, всеки файл<1MiB. CRF22/24/26 са сравнени със същата lossless референция след crop/grade/scale/FPS с изравнени кадри. SSIM оценява компресията, не техниката; VMAF не е измерван. Постерите са действителният първи кадър.

## Изпълнение, ракурс и ограничения

### Tuck_Front_Lever

Continuous standing/grip setup, controlled compact tuck-front-lever entry, roughly twelve-second hold and return to the floor; source video ends at15.782s, so the selected15.750s remains inside actual video duration.

Side view: straight arms, hips raised and compact knees; the far arm/hand and feet partly overlap in projection. Feet pass close to background rack rungs; no support contact is observed during the entry/hold/return. This internal review does not certify clearance in depth or perfect biomechanics. Safe horizontal crop keeps both grips, head and feet throughout. Black clothes/rubber floor and gray rack; sunlit tan garage walls differ from the dark catalogue gym. No relighting/background replacement.

![Tuck_Front_Lever — снимка/start/working/end](./qa/evidence/tuck-front-lever-real-v1.jpg)

### Hip_Circles_prone

Two continuous bent-knee tabletop hip circles, one in each direction, returning the knee to the floor between/after the circles.

Both palms and the supporting knee/foot remain on the floor; the active knee stays bent while the hip moves through extension/abduction/flexion. Mild trunk/pelvis movement is visible, so this is not a claim of zero compensation or trainer-certified technique. Head, near joints and supports remain readable; far limbs overlap naturally. Neutral gray wall, dark floor and gray/navy clothing fit the muted photographic palette, without claiming an identical room or athlete.

![Hip_Circles_prone — снимка/start/working/end](./qa/evidence/hip-circles-prone-real-v1.jpg)

### Kneeling_Forearm_Stretch

Continuous kneeling palm placement with fingers toward the knees and a gentle backward weight shift/hold. The release is excluded because the original camera clips the head during that later phase; only119.000–130.500s is retained. This is a bounded entry/hold demonstration, not a complete entry/hold/exit lesson.

The selected phase has palms down, fingers facing the knees, extended elbows and a gentle hip shift backward. Hands, elbows, head, knees and feet remain inside the safe horizontal crop. Outdoor tiled terrace, hat/bare torso and bright sun differ from the dark gym photograph; important hand contacts stay readable in shade. Mild brightness/desaturation only, no false dark gym or guarantee of individual pain-free range. One orientation shown, not the entire warm-up. Release/exit is not shown and this limitation is visible in all three player cue translations; fullMovement is explicitly false for this bounded static stretch phase.

![Kneeling_Forearm_Stretch — снимка/start/working/end](./qa/evidence/kneeling-forearm-stretch-real-v1.jpg)

### Toes_to_Bar

Two continuous natural hang-to-toes-contact-to-hang repetitions; only11.000–16.500s is retained, after the source fade-in and before fade-out.

Both grips and two feet contacting the bar are visible; knees bend slightly and a small natural backswing is present. This is not labelled a perfectly motionless straight-leg strict variation. No extra load, assistant or generated movement. Safe crop removes empty side/floor space without cutting the athlete/supports or a required credit. Black clothes and steel rig, with a warmer busy gym/posters/yellow floor marker different from the catalogue photograph. Moderate desaturation, no fake green grading.

![Toes_to_Bar — снимка/start/working/end](./qa/evidence/toes-to-bar-real-v1.jpg)

### Chinups

Two continuous supinated-grip pull-and-lower repetitions, beginning and ending with extended arms;5.750s ends before the next pull.

Rear view clearly shows underhand grips and elbow flexion; the far grip/face partly overlap the head at the top. The crown reaches the original upper edge at peak and feet partly leave the original lower edge during the hang; no additional vertical crop, no claim of an entirely uncropped body or frontal chin-clearance measurement. Both arm paths, working near wrist/shoulder/elbow, trunk and knees remain readable. Neutral black/gray clothes; red/gray commercial gym differs from the catalogue. Horizontal crop removes much empty red wall; moderate desaturation does not recolour it green. No obvious kip or added load; trainer acceptance remains pending.

![Chinups — снимка/start/working/end](./qa/evidence/chinups-real-v1.jpg)

## Подбор и граници на приемането

Всички1140 крайни кадъра са прегледани хронологично, с native key/contact кадри, CRF и сравнение с действителната каталожна снимка. Не се твърди еднакъв човек/фон/осветление. Не са приети Tuck Planche със съмнителен заключен лакът, клипове за планч на други уреди, supine hip rotations вместо четири опори, масаж вместо правилното разтягане, нискорезолюционни GIF и static-only hollow без подходящ пълен сегмент. Skin-the-cat резултат със същото заглавие се оказа несвързан комедиен клип и е отхвърлен. Заглавието/thumbnail не доказват правилно движение.

Китки: приемането е **само за показаното влизане/задържане**, без показано освобождаване. Манифестът изрично пази `fullMovement:false`, `phase:stretch-entry-and-hold`, `exitShown:false`. Тясното изключение в gate не разрешава непълни динамични повторения; публичните BG/EN/DE указания показват ограничението. Това следва описаното ограничено приемане на статични фази от предходните доставки, без твърдение за пълен вход/задържане/изход.

CC BY3.0 е отделен строг Vimeo договор: exact canonical clip/player/лиценз, автор/clip ID, публичност/без парола, source hash/размери и HLS proof без encryption. Отказва други домейни, NC, неизвестни източници, несъответстващи автори/хешове или private/whitelist. Това е проверка на записаните доказателства, не автоматично доказване на авторство/анатомия. [Права и acquisition](./VIDEO-SOURCES.md).

## Проверки и доставка

Локално:888 Node теста,21 Python video-policy +14 image-gate проверки,38 JS parse,31 codec/hash/faststart audits,300 axe изгледа с0 нарушения,54 защитени DOM сравнения +3 offline/data случая. Native playback/cache:186 online +186 offline случая,31 пълни естествени възпроизвеждания, BG/EN/DE и390/1280px;0 JS/CSP errors/production Firebase requests. Native Play/Pause/Replay/Seek,206/416/If-Range, lazy loading, fallback и реален SW upgrade запазват видео/снимки/аудио и данни. При публикуване се проверяват отделно exact-head CI/Pages и публичните байтове; финалният отчет дава commit линка. Реални iPhone/Android и независим треньор остават **pending**; браузърната емулация не ги замества.

Всички26 предходни video entries/assets,156 изображения и media manifest остават непроменени. App извън нашия `exerciseVideo()`, целият CSS/DOCS и защитените rrusev548 компоненти се сравняват с baseline `f2d6332f970e5db95602c8ef40c899fbe1d40896`. HSPU остава премахнат, историята и потребителските данни се пазят. Няма Auth/backend/sync/storage миграции, AI/credits/покупки. VIDEO_CACHE0143 се запазва за добавените immutable URL; нов shell0170/app-data-interface?v0170,62 lazy video/poster URL, без precache на библиотеката.
