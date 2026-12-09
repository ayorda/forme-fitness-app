# FORME Quiz — настройване при бюджет 0 €

Публичният Quiz работи локално и офлайн. Онлайн контакти, analytics, owner данни и Calendly са **изключени** в `quiz-config.js`. Това е подготвена и локално тествана интеграция, без конфигуриран Cloudflare endpoint, зададен owner или активиран webhook. Не са активирани billing, Firebase Blaze, Functions, платени планове или нови Firebase правила.

**Addendum 1.1 / v0.19.1:** контакт екран след Q7, Instagram или имейл без задължително име, notice `quiz-contact-2`, private notification outbox и изключен Cloudflare email sender. Приложи **и `002_notifications.sql`** след непроменената `001.sql`; съществуващите записи се пазят. [Известия, Free условия и точни owner стъпки](./QUIZ-NOTIFICATIONS.md).

## Какво се публикува

Седем въпроса, пет цели, 18 детерминистични насоки, реални съществуващи упражнения/тренировки според оборудването, BG/EN/DE, `#quiz`, device result/Retake и контрол за изчистване в Privacy. Препоръката е самооценка, без удостоверяване на техника, автоматична програма, абонамент или контактно съгласие. Wall Handstand има изрично уточнение за стена. Старият Handstand Push-Ups не се връща.

`#coach-dashboard` е отделен маршрут без публично меню. При изключен backend показва „Не е активирано“, без фиктивни нули, заявки или графики. При активиране всеки частен read/write изисква Firebase ID token и сървърна owner проверка.

## Точно какво липсва за активиране

1. Собственикът потвърди, че има **Cloudflare Free акаунт**. В текущата среда няма Cloudflare plugin, Wrangler login или предоставена защитена връзка към него. Остава owner-controlled Workers Free + D1 Free endpoint. Не преминавай на Paid. Free към 09.12.2026: 100 000 Worker заявки/ден и 10 ms CPU/заявка; D1 5 млн. прочетени реда/ден, 100 000 записани/ден и 5 GB общо. При изчерпване връщаме отказ, без автоматично платено надграждане. Измери действителния CPU и D1 разход в Free среда преди live: тестовете с SQLite не доказват Worker runtime/квотите при реален товар.
2. Реален собственик/администратор: проверен Firebase UID, signed `formeQuizAdmin:{schema:1,validUntil:<epoch seconds>}` **и** отделен активен ред в private D1 `grants`. Pro и trainer не дават тази роля.
3. Одобрена конкретна политика за срокове, администратор на данните и работещ контакт за достъп/корекция/изтриване/оттегляне. Настрой всички полета от секцията по-долу и публикувай еднаквите BG/EN/DE notice текстове. Не приемаме мълчаливо одобрение.
4. Реален безплатен **30-минутен Calendly event URL**. Собственикът потвърди на 09.12.2026, че още няма. До тогава CTA е скрит.
5. За автоматично броене на резервации: действителен достъп на този Calendly акаунт до подписани webhook subscriptions/API, owner/event-type URI и signing secret. Публичният pricing към 09.12.2026 показва custom webhooks във Free колоната; developer/help страниците върнаха 403 от работната среда. Това не е потвърдено право на конкретен акаунт. Не е необходим платен API за обикновена външна booking връзка. Ако акаунтът не допуска webhooks безплатно, остави автоматичните KPI „Не е налично“ и използвай изрично ръчно потвърждение; click никога не е booking.

## Private backend и deploy

`quiz-server/worker.mjs` използва само Web APIs и private D1. Няма публичен GET за заявки. SQL schema е `quiz-server/migrations/001.sql`, с добавъчна `002_notifications.sql` за известията. Общите `quiz-data.js`, `quiz-resources.js`, `quiz-engine.js`, `quiz-platform.js` се използват и от сървъра; клиентът не определя доверения резултат. Реалният contact snapshot съдържа седемте канонични отговора, резултат, версия на теста и notice, сървърно време и съгласие 18+/контакт. Клиентски timestamps, роли, verified bookings и допълнителни полета се отказват.

В operator среда, извън GitHub/public assets:

1. Влез в собствения Cloudflare Free акаунт с Wrangler. Създай private D1 и приложи 001, после 002 migration. Копирай `wrangler.example.jsonc` в собствен конфигурационен файл извън публикуваната директория; сложи реалния D1 ID. Няма команда, която автоматично купува план.
2. Създай четири независими cryptographically random 32-byte secrets. `DATA_KEY` е base64url на точно 32 bytes за AES-GCM; `RECEIPT_KEY`, `ABUSE_KEY`, `CHALLENGE_KEY` са поне 43 случайни символа. Постави ги с `wrangler secret put`, без токени в чат, repo, URL или логове. Загубата на DATA_KEY прави контактите нечетими; защити operator копие. Не включвай request-body logging/observability.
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
