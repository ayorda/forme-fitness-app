# FORME Quiz — настройване при бюджет 0 €

**Актуално 13.12.2026:** Публичното събиране остава изключено; [публичната launch чернова с BG/EN/DE текстове и условия за приемане](./QUIZ-PUBLIC-LAUNCH-REVIEW.md) е готова за преглед. Защитеният Owner Quiz тест достигна D1 и Resend `delivered` на 12.12.2026, без да включва публични заявки. Следващите раздели запазват исторически checkpoints.

**12.12.2026 — Owner тест:** [Защитен режим през реалния Quiz](./QUIZ-OWNER-TEST.md). Отделен краткотраен test grant, без публично събиране или Dashboard admin права; production резултат се отчита само след действително подаване.

## Актуална чернова — 11.12.2026 / v0.19.4

Собственикът предостави **Angel Yordanov**, публичния privacy контакт и **90/30/30 дни**. Стойностите са записани и прочетени обратно в съществуващия Worker като чернова; frontend ги показва на BG/EN/DE. `CONTACT_ENABLED=false`, `POLICY_APPROVED=false`, `contactEnabled:false` и `retentionApproved:false` пазят изключеното изпращане, докато реалният owner достъп и backup/mailbox/vault процесът са непроверени. Двата server флага бяха поставени в този режим изрично при подготовката, за да не активира попълването на липсващите стойности публично събиране. `OWNER_EMAIL_VERIFIED=true` и всички несвързани bindings са запазени.

Това е технически приложена **чернова на стойностите**, не активен автоматичен purge или правно одобрение. SQL проверките на 90/30/30, cascade, rollback/retry и policy OFF са успешни в RAM SQLite. Реални D1 контакти/SQL writes/имейли не са създавани. [Прегледът](./QUIZ-PRIVACY-REVIEW.md) описва ежедневния cleanup прозорец, винаги включения 7-дневен D1 Free Time Travel и оставащия външен deletion log/restore процес.

Owner UID вече е предоставен и е в защитената операторска подготовка. **Не го искайте повторно и не го публикувайте в frontend.** Остават легитимен Firebase Admin/ADC достъп за `getUser`, проверка на активен verified account и очаквания owner email, одобрен срок на ролята, после същият helper за claim и съответният private D1 grant. Cloudflare/Resend връзките не дават Firebase Admin права. Проверени са липсата на GCP identity/ADC/CLI/SDK в текущата среда и официалният keyless вариант; следвай [точните Cloud Shell/ADC инструкции](./QUIZ-OWNER-ADC.md). Не се избира първият регистриран потребител и не се маха изискването за подписана claim.

Плъгините Cloudflare и Resend вече са действително свързани. Resend потвърди **delivered** за стария статичен test ID `01a2619a-cbd7-779f-8984-95dac347fb9b`; той не се изпраща повторно. Няма собствен домейн по изричен owner отговор. **На този етап не се изисква покупка:** `onboarding@resend.dev` остава само за разрешено тестване към потвърдената собствена поща. Public email остава OFF и ограниченията на Resend се запазват. Това не е доказан Quiz production flow.

При следваща активация проверете текущите стойности, не прилагайте стар template или helper с предположение, че всички флагове са OFF. `RESEND_API_KEY` остава съществуващата Production Variable (`plain_text`); стойността не се печата, логва или записва. Account/domain verification и email flags не стават true само защото старото писмо е доставено. Предишният 1010 не е повторно пробван или заобикалян в тази задача. Пълният production критерий остава BLOCKED.


## Production статус и точни действия — 11.12.2026 / v0.19.3

**Production end-to-end: BLOCKED, не е завършен.** Кодът вече съдържа точния съществуващ API endpoint `https://forme-quiz.yordanovangel.workers.dev` и само този допълнителен origin в production `connect-src`. `contactEnabled`, `retentionApproved`, analytics и server flags остават false. Празните legal/owner стойности не се заместват с измислени данни; познаването на URL не разрешава събиране.

Read-only production проверката потвърди: Worker `forme-quiz`, `workers.dev` enabled, account subdomain `yordanovangel`, private D1 `forme-quiz-private`/`DB`, ledger `001.sql` + `002_notifications.sql`, 0 FK нарушения, 0 Leads/outbox/events и 0 активни owner grants. Няма SQL запис, повторена миграция, изтриване или нов ресурс. Съществуващият Resend key е наличен като **Production Variable (`plain_text`)** и остава такъв. Всички четири app secrets се запазват.

Една нормална `OPTIONS /challenge` проверка на 11.12.2026 17:13:12 UTC върна **HTTP403/Cloudflare1010**, без CORS allow-origin; Ray ID **a6861e5c58246f46-DFW**. Това е отказ преди Worker обработчика от тази среда, не доказателство за отказ за всеки реален посетител или конкретна account rule. Няма User-Agent override, redirect, промяна на security rules или допълнителен retry. Account Rulesets read върна 403/10000, Access Apps read — 403/9999. Не е установено кое account-level правило причинява отказа; не се препоръчва произволно изключване на защита.

| Къде | Точна настройка / действие | Потвърдено текущо състояние |
| --- | --- | --- |
| Firebase Console → Authentication → Users | Собствен активен потребител с verified email; копирай неговия User UID, без пароли/токени | Owner UID и легитимен Admin SDK достъп не са предоставени в работната среда |
| Защитена operator среда, `quiz-server/owner-role.mjs` | `FORME_QUIZ_OWNER_UID`, изрично одобрен бъдещ `FORME_QUIZ_OWNER_UNTIL`, Admin ADC за проекта; official helper пази всички други claims | Няма owner credentials/UID; не се задава роля от Pro/localStorage или по предположение |
| Същата private D1, таблица `grants` | Провереният UID, валидни `expires`, `min_iat`, `active=1`, съответстващи на подписаната claim | 0 активни grants; не се създава без проверен собственик |
| Cloudflare → Workers & Pages → forme-quiz → Settings → Variables and Secrets | Реални `CONTROLLER_NAME`, `PRIVACY_CONTACT`, `RETENTION_TEXT`, `LEAD_DAYS`, `EVENT_DAYS`, `TOMBSTONE_DAYS` | Всички са празни; owner трябва да одобри стойностите и процеса |
| `quiz-config.js` | Същите одобрени `controllerName`, `privacyContact`, BG/EN/DE `retentionText`; после `retentionApproved` | Празни/false; endpoint вече е зададен |
| Resend Dashboard → Emails | Провери старото тестово писмо `01a2619a-cbd7-779f-8984-95dac347fb9b` и Inbox/Spam | API POST200; delivery/Inbox не са потвърдени. Sending-only key отказва logs с401; не се сменя и не се изпраща повторно |
| Resend Dashboard → Domains / проверен sender | За публични клиентски известия е нужен реален owner-supplied verified sender domain, без покупка или платен план от агента | Няма потвърден такъв домейн. `onboarding@resend.dev` остава само account-only testing |
| Worker Variables | `RESEND_SENDER_MODE=verified_domain`, `RESEND_SENDER_DOMAIN` = точния доказано потвърден домейн, `RESEND_DOMAIN_VERIFIED`, `SENDER_EMAIL` от него; съществуващият key трябва да има нужния sender scope | Няма измислен sender/domain или автоматична verification стойност. При несъвместим key scope това остава външен блокер; не се генерира нов ключ |
| Worker Variables, след доказани условия | `OWNER_EMAIL_VERIFIED`, `SENDER_VERIFIED`, `EMAIL_POLICY_APPROVED`, `EMAIL_ENABLED`, `POLICY_APPROVED`, `CONTACT_ENABLED` и съответните frontend flags | Всички са false; не се превключват само защото кодът е публикуван |
| Cloudflare → forme-quiz → Settings → Domains & Routes | `workers.dev` URL трябва да сочи този Worker | Вече е enabled и съвпада; не е нужен нов Worker или custom domain за API |
| Легитимен браузър / Cloudflare owner диагностика | Провери достъпа без лични данни. Ако 1010 остава, предостави часа/Ray ID/URL на наличната за Free Cloudflare диагностика/Community; идентифицирай конкретната причина преди промяна | Не е доказан достъпен публичен application response от тази среда |

**Предложение за owner преглед, не одобрена политика:** Lead/отговори до 90 дни; measurement events до 30 дни само при отделно opt-in; deletion tombstones до 30 дни; обработка на корекция/износ/изтриване и email/backup копия. Реалният Free D1 restore window, owner mailbox retention, Resend 30-day content retention, deletion replay след restore и защитен vault/restore на съществуващите app keys трябва да са изрично одобрени. Анонимното измерване и известия не се включват с контактното съгласие. Не се обещава незабавно изтриване на всички платформени backups или zero storage при Resend Free.

Backend JWK и Calendly fetch използват `redirect:manual` и отказват всички non-2xx, преди обработване на данни. Това отстранява доказаното ограничение на Workers compatibility `2026-12-01`; не променя подписи, claims, issuer/audience/expiry, grants или Firebase SDK. `account.access()` вече подновява Firebase token; visitor `/leads` не изисква Firebase вход. Няма промяна на глобалните Auth/Firestore/sync механизми.

Wrangler примерът има `keep_vars:true`, за да не премахне неописания в Git съществуващ Production Variable. **Никога не добавяй стойността на key в `vars`, JSON, shell аргументи или output.** Преди deploy замести останалите template defaults с действително одобрената конфигурация; `keep_vars` не отменя изрично зададени `vars`. Автоматичният operator upload пази `plain_text`/`secret_text` bindings, сравнява key само в RAM и отказва при паралелна промяна на изходния код.

До изпълняване на горното е разрешен изолиран browser → реален HTTP → Worker изходен код в Node → RAM SQLite → HTTP Resend stand-in тест. Той използва истинските form/adapter/validator/encryption/outbox/idempotency части и непроменения production CSP; реалният Worker hostname е локално intercept-нат. **Това не е production Cloudflare/D1/Resend тест.** Нов реален Lead или имейл не се създават. Пълният критерий остава непокрит до разрешен и доказан реален запис и email acceptance/delivery.


## Исторически deploy checkpoint — 09.12.2026

Публичният Quiz работи локално и офлайн. Онлайн контакти, analytics, owner данни и Calendly са **изключени** в `quiz-config.js`. На 09.12.2026 реалният backend е внедрен в съществуващия Cloudflare Worker, с изключено събиране и изпращане. Frontend още не е свързан към него; owner и email настройките остават незавършени. Не са активирани billing, Firebase Blaze, Functions, платени планове или нови Firebase правила.

**Addendum 1.1 / v0.19.1:** контакт екран след Q7, Instagram или имейл без задължително име, notice `quiz-contact-2`, private notification outbox и изключен email sender. Миграциите **001 и 002** вече са приложени в съществуващата D1; не се изпълняват сляпо повторно. Новият server-only Resend адаптер допуска тестов sender без собствен домейн само към потвърдения account email. [Известия, Free условия и точни owner стъпки](./QUIZ-NOTIFICATIONS.md).

## Resend без собствен домейн — следващо активиране

Собственикът изрично посочи, че `forme-fitness.com` не е негов домейн. Той не се използва и DNS не се променя. Избраният тесен вариант е Resend Free тестов sender `onboarding@resend.dev`, разрешен само до имейла на самия Resend акаунт. Нужен е Free акаунт точно на `yordanovangel@web.de`, потвърдена поща и `RESEND_API_KEY` с Sending access, поставен само в защитена operator среда/Worker secret. Текущо такъв ключ няма; контактите и email остават OFF. Първоначалният Cloudflare sender остава поддържан, но неговите domain/binding изисквания не блокират Resend варианта.

Няма нова миграция, втори Worker, промяна на седемте въпроса, дизайн, Auth или данни. Resend adapter пази същите atomic lead/outbox ACK, лимити и не-повторение на ambiguous dispatch; добавя стабилен provider idempotency key, HTTP timeout/abort и ограничени безопасни грешки. Provider ACK не доказва получено писмо. Новият доставчик/неговата Free 30-day retention и mailbox процесът трябва да бъдат включени в одобрената политика преди реални клиентски данни. [Точни бутони и настройки](./QUIZ-NOTIFICATIONS.md#точни-действия-на-собственика-за-бъдещо-активиране).

## Проверено първоначално внедряване — 09.12.2026

- Удостоверяването с ограничените защитени Cloudflare променливи е успешно. Стойностите им не се извеждат и не са в Git.
- Обновен е съществуващият `forme-quiz` на `https://forme-quiz.yordanovangel.workers.dev`; запазени са `forme-quiz-private` и binding `DB`. Не е създаван дубликат на Worker или база.
- `001.sql` и `002_notifications.sql` са приложени и присъстват в `d1_migrations`. Базата няма leads, notification записи, events или owner grants. Повторната проверка не открива foreign-key нарушения.
- Седемте внедрени модула съвпадат байт по байт с проверения source от main `2c80ae50703e60b6582924b3ce86018f7f4ab1cd`. Hello World е заменен чрез официалния Workers API; Wrangler конфигурацията с реалните съществуващи IDs е подготвена само в защитената operator среда.
- Инсталирани са `DATA_KEY`, `RECEIPT_KEY`, `ABUSE_KEY`, `CHALLENGE_KEY`; преди това Worker няма app secrets. Стойностите са запазени извън repo и не се публикуват. Не ги генерирай отново при следващ deploy; прехвърли operator backup в одобрено защитено хранилище преди приемане на лични данни.
- Настроени са cron `17 2 * * *` и `*/5 * * * *`. Обработчиците не извършват purge/send при изключена основна политика. Contact, analytics, webhook, email и delivery флаговете остават false; request-body observability/logpush не е включен.
- **Външната HTTP проверка е BLOCKED:** тази работна среда получава Cloudflare 1010 (`browser_signature_banned`, HTTP 403) преди приложението. Отказът не е заобикалян. Успешният API upload и сравнението на source не доказват работещ публичен HTTP път. След отстраняване на отказа изключеният backend трябва да връща JSON `not_enabled`/503; това още не е потвърдено отвън.
- **Email и owner са NEEDS SETUP:** няма `EMAIL` binding, действителен sender или owner grant. Email Routing read с текущия токен връща 403/10000; състоянието на домейн/verified destination в акаунта не може да бъде установено с тези права. Това не е доказателство, че такива настройки липсват в целия акаунт.

Това приключва 2 от 4 етапа на текущия deploy обхват: достъп/ресурси и миграции/deploy OFF. Owner/secrets и email/live подготовката са частично изпълнени. Няма production контактна заявка, изпратен имейл или end-to-end live приемане. Runtime остава v0.19.1; не се променят приложение, CSP, кеш или работата на rrusev548.

## Какво се публикува

Седем въпроса, пет цели, 18 детерминистични насоки, реални съществуващи упражнения/тренировки според оборудването, BG/EN/DE, `#quiz`, device result/Retake и контрол за изчистване в Privacy. Препоръката е самооценка, без удостоверяване на техника, автоматична програма, абонамент или контактно съгласие. Wall Handstand има изрично уточнение за стена. Старият Handstand Push-Ups не се връща.

`#coach-dashboard` е отделен маршрут без публично меню. При изключен backend показва „Не е активирано“, без фиктивни нули, заявки или графики. При активиране всеки частен read/write изисква Firebase ID token и сървърна owner проверка.

## Точно какво липсва за активиране

1. Провери публичния HTTP достъп след отстраняване на наблюдавания Cloudflare 1010 и измери Worker CPU/D1 usage в действителния Free акаунт. Текущият токен удостоверява Workers/D1 операциите; няма потвърдени Email Routing права. Не преминавай на Paid. Free към 09.12.2026: 100 000 Worker заявки/ден и 10 ms CPU/заявка; D1 5 млн. прочетени реда/ден, 100 000 записани/ден и 5 GB общо. При изчерпване връщаме отказ, без автоматично платено надграждане. Локалните SQLite тестове и успешният deploy не доказват Free CPU/квотите при реален товар.
2. Реален собственик/администратор: проверен Firebase UID, signed `formeQuizAdmin:{schema:1,validUntil:<epoch seconds>}` **и** отделен активен ред в private D1 `grants`. Pro и trainer не дават тази роля.
3. Одобрена конкретна политика за срокове, администратор на данните и работещ контакт за достъп/корекция/изтриване/оттегляне. Настрой всички полета от секцията по-долу и публикувай еднаквите BG/EN/DE notice текстове. Не приемаме мълчаливо одобрение.
4. Реален безплатен **30-минутен Calendly event URL**. Собственикът потвърди на 09.12.2026, че още няма. До тогава CTA е скрит.
5. За автоматично броене на резервации: действителен достъп на този Calendly акаунт до подписани webhook subscriptions/API, owner/event-type URI и signing secret. Публичният pricing към 09.12.2026 показва custom webhooks във Free колоната; developer/help страниците върнаха 403 от работната среда. Това не е потвърдено право на конкретен акаунт. Не е необходим платен API за обикновена външна booking връзка. Ако акаунтът не допуска webhooks безплатно, остави автоматичните KPI „Не е налично“ и използвай изрично ръчно потвърждение; click никога не е booking.

## Private backend и deploy

`quiz-server/worker.mjs` използва само Web APIs и private D1. Няма публичен GET за заявки. SQL schema е `quiz-server/migrations/001.sql`, с добавъчна `002_notifications.sql` за известията. Общите `quiz-data.js`, `quiz-resources.js`, `quiz-engine.js`, `quiz-platform.js` се използват и от сървъра; клиентът не определя доверения резултат. Реалният contact snapshot съдържа седемте канонични отговора, резултат, версия на теста и notice, сървърно време и съгласие 18+/контакт. Клиентски timestamps, роли, verified bookings и допълнителни полета се отказват.

В operator среда, извън GitHub/public assets:

1. Използвай съществуващите Worker и private D1, защитената operator конфигурация и migration ledger. Миграциите 001 и 002 вече са приложени; не създавай втора база и не изпълнявай сляпо DDL повторно. При нова среда копирай `wrangler.example.jsonc` извън публикуваната директория и използвай реалните IDs на същите ресурси. Няма команда, която автоматично купува план.
2. Запази четирите вече инсталирани независими cryptographically random 32-byte secrets. `DATA_KEY` е base64url на точно 32 bytes за AES-GCM; `RECEIPT_KEY`, `ABUSE_KEY`, `CHALLENGE_KEY` са поне 43 случайни символа. Само при първоначално изграждане на отделна празна среда се създават нови ключове. Използвай `wrangler secret put` или официалния Secrets API, без стойности в чат, repo, URL или логове. Загубата на DATA_KEY прави контактите нечетими; защити operator копие. Не включвай request-body logging/observability.
3. Настрой одобрените `LEAD_DAYS`, `EVENT_DAYS`, `TOMBSTONE_DAYS` (1–365), `RETENTION_TEXT`, `CONTROLLER_NAME`, `PRIVACY_CONTACT`. За discussion може да се разгледа **неодобрено предложение** 90 дни за заявки, 30 дни за събития и 30 дни за deletion tombstones. Това **не е действаща политика**. Изтриването обхваща всички lead statuses след избрания срок; няма скрито безкрайно съхранение на clients. Ако трябва отделна клиентска система, тя е бъдеща задача с отделни правила.
4. Първо deploy с всички флагове false. Провери live отказите за guest/Pro/unverified/role expired/revoked/чужд Origin и schema/size/rate ограниченията. Test contact само с `example.test`, не реални клиентски данни. Провери D1 няма public sharing/REST key за браузъра.
5. Дай owner role само след проверка на собственика. `owner-role.mjs` е operator-only dry run по подразбиране; при `--apply` използва ADC + официалния firebase-admin, пази всички други claims. Изисква `FORME_QUIZ_OWNER_UID` и `FORME_QUIZ_OWNER_UNTIL`. Подготви D1 grant с `uid`, `expires`, `min_iat`, `active=1` чрез параметризирания private D1 операторски интерфейс. Не прави първия регистриран потребител admin. При отнемане: **първо `active=0` в D1**, после махни само quiz claim. Claim токените са максимум 5 минути стари; това не проверява незабавно произволна Firebase Auth revocation. D1 grant дава незабавния quiz отказ при operator revocation.
6. В `quiz-config.js` постави само публичния `apiBase`, одобрените `retentionText:{bg,en,de}`, `controllerName`, `privacyContact`, `retentionApproved:true`. В production CSP добави **само точния реален origin** в connect-src, след security QA. Няма wildcard, remote script, iframe, eval или втори Auth. `account.access()` подновява token; същият `initializeAuth` с идентични dependencies връща вече създадената официална Auth instance.
7. След проверки включи `CONTACT_ENABLED`/`contactEnabled`, а measurement отделно с `ANALYTICS_ENABLED`/`analyticsEnabled`. Analytics е opt-in в Privacy, checkbox не е предварително избран. Не изпраща предишни събития отпреди съгласието.

## Поверителност и реални ограничения

Контактите/отговорите/owner notes се криптират AES-GCM в D1; metadata за филтри са в private таблицата. Admin API проверява RS256 Google JWK, issuer/audience/project, signature, expiry, fresh iat, verified email, отделния claim и D1 grant. Browser token е само в RAM/Authorization; no-store, credentials omit, redirect error. Logout/account switch/offline/скриване изчистват owner данните от UI/RAM. Няма coach достъп до дневници, архиви, Firebase workspace или плащания.

Последният **обобщен** Quiz резултат е устройствена UI настройка (`forme-quiz-result-v1`), отделна от тренировъчния JSON/auto-sync; не съдържа седемте отговора, контакт или interest. На споделено устройство има видим clear control в Privacy. Текущите отговори са само в sessionStorage, отделени по текущия UID/guest; не са cloud backup. Контактният draft е само RAM. Browser session restore може да възстанови sessionStorage според браузъра; това не е гарантирано изтриване при затваряне на прозореца. Clear премахва всички quiz session keys на това устройство.

Lead receipt е bearer secret, показан веднъж след реален server ACK; пази го лично. Няма PII/receipt в URL/история/analytics/localStorage. `POST /subject` с receipt поддържа реален export, contact correction, delete и withdrawal; owner notes не са видими през receipt. Изтриването премахва lead, notes, audit и booking rows; запазва само минимален псевдонимен ID/session маркер без контактни данни за одобрения срок, който блокира стар retry/webhook. При изтичане на tombstone не се обещава вечна replay защита. Обикновените anonymous events се пазят по отделния одобрен срок.

Почасовият rate limiter обработва trusted Cloudflare connecting IP само за HMAC security bucket, изтрива го след най-много 48 часа; raw IP не се записва в app DB/събития или използва за идентичност. Cloudflare като инфраструктура може да обработва connection metadata според своите условия. Няма fingerprinting, full UA, fbclid или произволни query параметри. CORS не заменя rate limits, CAPTCHA или идентичност; публичен неавтентикиран contact endpoint остава податлив на разпределен spam. При реално натоварване спри CONTACT_ENABLED и прегледай Free квотите; не включвай платена защита автоматично.

Daily scheduled purge е реализиран. **D1 Time Travel/платформени резервни копия не изчезват мигновено при app delete.** Преди live операторът трябва да одобри реалния Free restore window, място за защитен deletion log извън възстановяваното копие и процес: спиране на collection, restore в изолирана DB, повторно прилагане на всички последващи deletion requests/purge, проверка и едва тогава включване. Без тези конкретни правила няма retention approval и collection остава OFF. Това не е правна гаранция за GDPR.

## Calendly

Настрой един 30-minute Free event, реалната timezone и availability. Препоръки: 15-minute buffer и 12-hour notice **само ако действителният Free интерфейс ги позволява**. Google Meet/календар само ако акаунтът ги поддържа безплатно. Не създаваме фалшив event URL.

Връзките се отварят външно с noopener/noreferrer; няма embed/script/iframe. Валидаторът допуска HTTPS calendly.com/<owner>/<event>, изхвърля предоставени query/hash и добавя само allowlisted coarse source/medium/campaign. След lead ACK може да добави opaque request ID в utm_content; име, имейл и отговори не се prefill-ват. Booking без lead correlation не се приписва на случаен клиент.

Ако API/webhooks са реално достъпни безплатно, configure signing secret и token само в Worker, trusted owner URI и event-type URI. Подпиши subscription към `/webhook`; HTTPS endpoint не е GitHub Pages. Кодът проверява HMAC върху raw body, ±5-minute timestamp, provider event metadata/owner, idempotency и реалния event URI. Duplicate, cancellation-before-create и rescheduled invitees не създават дубликат; cancellation е монотонно маркирана за старото invitee, новото е отделен ledger row. Не се прави auto client/program. При изключени webhooks „verified“ показатели са unavailable, а manual confirmed е отделен от verified.

## Метрики и export

14 KPI + 6 bar графики с числови стойности с действителни server данни, без mock production values. UTC календарни 7/30/90/all периоди до текущото сървърно време. Event funnel е само opt-in session cohort; starts са в периода и completions са завършванията им до края на периода. Trend е event completion day. Dropoff е „незавършен към края на периода“, не доказан abandonment. Goal/struggle/interest/status/focus филтри и разпределения са само върху доброволни заявки; не поставяме сурови отговори в обикновени analytics.

Completion rate е cohort completed/started. Lead/complete и booking/complete са пресечението с **същата measured completion cohort**, не всички leads върху несъвместим denominator; при lead-only segmentation са unavailable. Client/call е текущото състояние на същата submission cohort (client може само след call_completed). Zero denominator = unavailable/—. Manual schedule и provider verify са различни полета. Няма автоматично потвърдени clients.

Table е странирана по 50 реда; CSV ясно е „текущата страница“, UTF-8 BOM/RFC4180/formula protection. Detail/export съдържат целите седем отговора и consent snapshot; correction променя само контактите, assessment остава неизменен. Status/notes са owner-only, revision guard отказва stale update. Собственикът проверява самоличността при искане без receipt, преди да използва admin export/correction/delete.

## Официални източници, проверени 09.12.2026

- https://developers.cloudflare.com/workers/platform/pricing/
- https://developers.cloudflare.com/d1/platform/pricing/
- https://calendly.com/pricing
- https://firebase.google.com/docs/auth/admin/verify-id-tokens
- https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com

Developer/help Calendly URLs върнаха 403; не ги използваме като доказателство за акаунтни права. Източниците/квотите трябва да се проверят повторно при реалното активиране.
