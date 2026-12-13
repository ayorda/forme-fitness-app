# FORME Quiz Addendum 1.1 — контакти и известия

**Актуално 13.12.2026:** Защитеният Owner Quiz тест от 12.12.2026 има реален D1 запис и Resend статус `delivered`; това не е публична клиентска заявка. Публичното изпращане остава изключено. [Условията и BG/EN/DE текстовете за публично приемане](./QUIZ-PUBLIC-LAUNCH-REVIEW.md) са чернова. Бележките по-долу отразяват предишни етапи.

**12.12.2026 — Owner тест:** [Защитен режим през реалния Quiz](./QUIZ-OWNER-TEST.md). Отделен краткотраен test grant, без публично събиране или Dashboard admin права; production резултат се отчита само след действително подаване.

## Актуално — избрани срокове и разрешен testing, v0.19.4

Resend вече е свързан чрез плъгина и старият отделен тест `01a2619a-cbd7-779f-8984-95dac347fb9b` има provider статус **delivered**. Това потвърждава доставката на това писмо; няма нов имейл и няма доказан Quiz → D1 → notification production тест. Worker key остава същата Production `plain_text` Variable с непроменена стойност и права. Плъгинът използва отделната си разрешена връзка за четенето; не е разширяван Worker key.

Собственикът няма закупен домейн и изрично избра засега **само testing** с `onboarding@resend.dev` към потвърдената си собствена поща. Няма покупка, нов sender/key или публично включване, което нарушава Resend ограниченията. Provider usage показва 100/day, 3000/month, 1 старо писмо общо и 0 домейна. Избраната политика е 90 дни за заявки, 30 за measurement и 30 за deletion markers; controller/notice са записани като неактивна чернова. `POLICY_APPROVED`/`CONTACT_ENABLED` и email flags остават false по време на проверката.

В D1 cleanup изтрива свързаните outbox rows чрез FK cascade. Това не изтрива писмото от mailbox или provider history. Възстановен стар outbox не трябва да се dispatch-ва автоматично: нужни са външен deletion/revocation log и сверка преди отваряне след restore. [Точни граници и преглед](./QUIZ-PRIVACY-REVIEW.md). Предходните раздели описват по-ранните статуси и механизмите; current delivery статусът е този по-горе.


## Актуална sender/activation граница — 11.12.2026

Реалният endpoint и CSP са подготвени, но публичното събиране и изпращане остават OFF; [точните настройки и owner действия](./QUIZ-SETUP.md) са описани с текущи стойности. D1 read-only: миграции001/002, 0 активни owner grants/Leads/outbox, без запис/изтриване. Публичен preflight от тази среда е403/Cloudflare1010; конкретна account rule не е установена с наличните ограничени права. Не е извършен нов production Quiz submission или истински email send.

Същият notification adapter поддържа два изрични Resend sender режима:

- `account_test` (също legacy default при липса на mode): само `onboarding@resend.dev`, verified Resend account email точно равен на owner inbox; разрешен контролен тест, **не разрешение за публичен launch**.
- `verified_domain`: реални, предоставени от собственика `RESEND_SENDER_DOMAIN` и matching `SENDER_EMAIL`, `RESEND_DOMAIN_VERIFIED=true` само след действително потвърждение, плюс съществуващите sender/owner/policy/email gates. `resend.dev` и негови поддомейни се отказват в този режим. Съществуващият key трябва да е разрешен за този sender; не се създава/сменя ключ и не се купува домейн.

Mode/domain/sender/recipient никога не идват от публичния payload. Resend URL, server-only credential, durable Lead/outbox ACK, encryption, stable ID, ограничени отказ/retry и отделното acceptance/delivery се запазват. `RESEND_API_KEY` остава `plain_text` Production Variable; `keep_vars:true` в Wrangler и safe multipart binding preservation предотвратяват случайното му премахване при deploy. Това не е предложение да се записва key в repository или operator config.

Предишното статично писмо е прието с HTTP200, Message ID `01a2619a-cbd7-779f-8984-95dac347fb9b`; logs API отказва с HTTP401/sending-only. Inbox/delivered не са потвърдени и тестът не се повтаря. Новите sender тестове са синтетични HTTP тестове без действителни писма. Реална клиентска интеграция **не е обявена за завършена**.


Публичният Quiz остава безплатен, без регистрация и с **точно седемте одобрени въпроса**. След Q7 има отделен незадължителен контакт екран на BG/EN/DE. „Пропусни — покажи резултата ми“ работи и при празни или невалидни полета. Instagram, имейл и име са незадължителни; за **контактна заявка** са нужни поне един валиден канал, изрично непредварително избрано съгласие и 18+. При един канал той е предпочитаният; при два посетителят избира. Няма автоматични Instagram DM, бюлетин или рекламен списък.

**Текущо live:** локален Quiz/Skip/резултат/офлайн и deployed Worker с private D1. Съществуващият Resend key е Production Variable; публичното събиране/email flags остават OFF. Липсват потвърден owner grant, legal/retention процес и production sender; пълен live flow не е доказан.

Новата server-only добавка поддържа **Resend Free в ограничен тестов режим без собствен домейн**. Няма наличен Resend API ключ или потвърден Resend акаунт и изпращането остава OFF. Cloudflare `EMAIL` binding не е нужен за този вариант. Публичният Worker URL преди това върна Cloudflare 1010 за тази работна среда; отказът не се заобикаля и няма end-to-end или inbox потвърждение.

## Избрано решение при 0 €

За заявката „без собствен домейн“ е избран **Resend Free, `POST https://api.resend.com/emails` само от съществуващия Worker**. Получателят остава server configuration `OWNER_EMAIL=yordanovangel@web.de`; публичният клиент не може да го задава. `RESEND_API_KEY` остава съществуващата Production Variable по изричното owner указание; стойността никога не влиза в Git/frontend/logs. Няма provider SDK, SMTP парола или API тайна във frontend, HTML или Service Worker.

Официалните Resend страници, проверени на 09.12.2026, разрешават споделения тестов sender **`onboarding@resend.dev` само до имейла, свързан със собствения Resend акаунт**. Акаунтът трябва да е регистриран и потвърден точно с `yordanovangel@web.de`. Кодът изисква `RESEND_ACCOUNT_EMAIL===OWNER_EMAIL`, `RESEND_ACCOUNT_VERIFIED`, останалите verification/policy флагове и реален API ключ. Чужд получател или друг sender затваря изпращането. Доставчикът допълнително отказва непозволен recipient. Това е ограничен тестов режим, не разрешение за писма към произволни клиенти. `forme-fitness.com` не е домейн на собственика и не се използва; не се купува домейн.

| Вариант | Проверени Free ограничения | Необходими настройки |
| --- | --- | --- |
| Resend — избран ограничен тестов режим | Free до 100/ден и 3000/месец; idempotency key 24 часа; `resend.dev` само до имейла на акаунта | Free акаунт на owner адреса, потвърдена поща, private sending-only API key; собствен домейн не е нужен за този тесен режим |
| Cloudflare — запазен вариант за собствен sending domain | Само verified destination addresses; тези изпращания са безплатни | Cloudflare DNS/sending domain, истински sender, verified owner inbox, ограничен EMAIL binding, Free runtime QA |
| Brevo — оценен резервен вариант, не е интегриран | Free forever, до 300 имейла/ден, sending approval | Акаунт, потвърден sender; domain authentication/DKIM/DMARC според изпращача и правилата на получателите. API key само като Worker secret |
| EmailJS — не е интегриран | REST документацията върна 403 при този преглед; не е доказан подходящ безплатен план за конкретния акаунт | Не се местят provider credentials в браузъра и не се използва като автоматичен обход |

Resend Free е $0 с твърди квоти; платените pay-as-you-go overages не се включват. Други приложения в същия акаунт също използват квотата. При изчерпване остава записан lead и отчетен отказ, без покупка/надграждане. Няма обещание за production SLA или безкрайна възможност за ползване на тестов домейн. Преди разширяване към други получатели е нужен проверен собствен sender domain или отделно одобрен доставчик.

## Какво прави сървърът

`002_notifications.sql` е **добавъчна миграция** след непроменената `001.sql`; съществуващите записи, ID, разписки и отговори се пазят. Новият `notifications.mjs` е server-only. Нов lead и един encrypted outbox snapshot се записват в обща D1 batch transaction. Изпращането се планира след потвърдения durable запис чрез `waitUntil`, с cron резервен път на пет минути. HTTP ACK не чака доставчика. Неуспех на имейла не изтрива lead и не изисква повторен Quiz.

- Стабилен notification ID: `lead:<requestId>` или `anonymous:<sessionId>`. D1 unique key и атомен lease спират повторни request/event/cron доставки и паралелни изпращания.
- Състояния: `pending`, `sent`, `retryable_failure`, `permanent_failure`. `sent` означава **прието от доставчика**, не прочетено или получено от човека.
- Resend получава стабилен `Idempotency-Key: forme-quiz/<notificationId>` и идентично JSON съдържание при разрешен retry. Неговият прозорец е **24 часа**, а не вечна гаранция. И за двата доставчика се пази консервативното правило: само явен rate/daily отказ се повтаря, максимум **3 provider опита** с минимум 5/10 минути и спазен `Retry-After`, ограничен до един ден. Monthly quota/auth/recipient/validation/idempotency conflict спират с безопасен технически код. Timeout, 5xx, неизвестен отговор, crash след dispatch или проблем след provider ACK остават `acceptance_unknown`, без сляп resend и без нов idempotency key. Не се разчита на изтекъл provider прозорец и не се обещава exactly-once доставка.
- Resend HTTP timeout е 10 секунди с AbortController; redirects се отказват, URL е фиксиран, response е ограничен до 4096 bytes. Сурови provider error messages, контакти и secrets не се записват в error полетата. Дори при timeout lead остава достъпен в private Dashboard.
- Сървърен дневен лимит до 100 опита, общ за контактни и анонимни известия; изчерпването оставя чакащите записи. Free квоти на Workers/D1/Queues могат също да спрат обработката; не включват автоматично платен план.
- Outbox payload е AES-GCM; след provider acceptance или окончателно спиране се премахва. Последната грешка е само allowlisted технически код, без provider body, контакти или тайни. Ретенцията/изтриването на parent lead/event премахва и съответния outbox ред.
- Уведомлението за lead включва сървърна дата, наличните контакти, цел, всички седем отговора, focus, next step, coarse source, contact permission, notice version и вътрешен lead ID. Линкът до `#coach-dashboard` изисква истинска owner авторизация. Няма receipt, Auth token или публична частна страница в имейла. Instagram-only работи по същия път.
- Валидни legacy `quiz-contact-1` заявки/разписки остават съвместими, но **не получават ново имейл известие със старото уведомление**. Няма ретроактивно изпращане за съществуващите записи. Новият UI използва `quiz-contact-2`; версията на самия assessment остава `1.0`.

## Потвърждение за доставка

Resend API ACK попълва `acceptedAt` и provider ID, **не `deliveredAt`**. Няма публичен Resend delivery webhook в тази минимална добавка. Провери Resend Dashboard → Emails и действително полученото писмо в owner пощата. Cloudflare queue събития се отказват при избран Resend provider и не могат да потвърдят негово писмо. Не обявявай задачата за завършена само по HTTP 200 или status `sent`.

Cloudflare има private Event Subscriptions към Queues за `delivered`, `deferred`, `bounced`, `failed`, `rejected`, `complained`. Подготвен е **изключен** queue consumer. Той проверява конфигурираните queue, account, subscription, zone, domain, sender, recipient, schema и message ID. Публичен HTTP delivery callback няма. Повторни/закъснели събития не изпращат имейл. Сурови event payload/SMTP отговори не се пазят в D1.

`acceptedAt` и `deliveredAt` са различни полета; „delivered“ означава прието от пощенския сървър, не прочетено. Без configured subscription Dashboard честно показва „Доставката не е потвърдена“. При bounce остава историческият provider ACK, а delivery failure е отделно видим. Ако събитието изпревари записа на provider ID, consumer допуска ограничен retry; не гарантира възстановяване на всяко изгубено събитие.

Queues Free включва 10 000 операции/ден и 24 часа retention. Queue consumer трябва да има `max_retries:3`, без публичен producer или други приложения, които могат да фалшифицират lifecycle events. Потвърди действителните Free права/квоти преди включване; ако не са налични, остави потвържденията OFF и използвай Cloudflare Activity log.

## Анонимното завършване е отделно от lead

`quiz_completed_anonymous` се изпраща при изрично Skip без приета контактна заявка, **само** ако measurement е технически активно и посетителят вече е разрешил измерване в Privacy. Новата категория изисква notice `quiz-contact-2`. Новият device preference е `forme-quiz-measurement-v2`, по подразбиране OFF; старото разрешение v1 само за стъпки не се наследява за новата цел. Clear премахва и двата собствени measurement preference ключа. Няма контакти, сурови отговори, профил или lead. Имейлът съдържа само завършване, време, coarse source и „No contact details provided“; нужен е и отделният `ANON_EMAIL_ENABLED` флаг. Няма известие за всеки анонимен посетител при изключено измерване, липса на съгласие, прекъсване или недоставена заявка.

Повторно отваряне/refresh на резултат не създава ново anonymous completion. По-късна доброволна заявка е отделно действие: предишното събитие описва завършването без заявка **в онзи момент**. Сървърът не опашва anonymous email, когато session вече има lead. Обикновеният `quiz_completed` остава отделна, consent-scoped метрика.

## Dashboard и лични данни

Отвори [защитения Coach Dashboard](https://ayorda.github.io/forme-fitness-app/#coach-dashboard). Нужни са проверен Firebase owner UID, signed quiz role и активен D1 grant — локален флаг/Pro/trainer не стигат. Добавени са Instagram Provided, Email Provided, Contact Permission, Preferred Contact Method, Notification Status и Notification Attempt Time. Липсващи полета показват BG/EN/DE „Не е предоставено“. Отделни owner показатели обобщават състоянията и последния опит за контактни и анонимни известия в избрания период, за всички източници/цели; така и anonymous email failure е видим, без да се създава lead. Instagram е четим, копируем и линква само към строго валидирания `https://www.instagram.com/<username>/`.

Контактите се използват само за заявената персонална помощ, без маркетинг. Device storage/URL/history не пазят контактния draft, receipt или email token. Отговорите са tab-only; обобщеният локален резултат има съществуващия clear control. Износът с разписка не показва owner notes или вътрешна notification metadata.

Преди live операторът одобрява срокове за leads/events/tombstones, пощата и резервните копия. Export/correction/delete работят през разписката или истински owner API след проверка на заявителя. Корекцията спира още неизпратения стар notification snapshot; Dashboard пази поправените контакти. Вече приет/изпращан имейл не може да бъде отзован от приложението: операторът обработва копията в пощата и backup deletion log. Изключи Cloudflare Email Preview, ако не е изрично нужен и одобрен: новите sending domains могат да го включват по подразбиране, с приблизително седемдневни копия. За D1 restore повторно приложи deletion log, както е описано в [QUIZ-SETUP.md](./QUIZ-SETUP.md).

Resend Free pricing посочва **30-day data retention**. Изключването на message-content storage според текущата им документация изисква платен план и $50/mo add-on; такъв не се активира и не се обещава zero retention на Free. Преди реални клиентски писма одобри Resend като допълнителен обработващ, неговите условия/DPA, срока и процеса за корекция/изтриване на provider/пощенските копия и публикувай съответното BG/EN/DE уведомление. Контактното съгласие не разрешава marketing/open/click tracking.

## Точни действия на собственика за бъдещо активиране

1. Защитената Workers/D1 връзка вече е проверена. За owner авторизация са нужни проверен Firebase UID, срок на ролята и отделно разрешен Firebase Admin достъп; Cloudflare токенът не дава Firebase права. Изпълни controller/retention/mailbox/backup стъпките от QUIZ-SETUP, включително защитено owner копие на DATA_KEY. Не изпращай пароли, API ключове или tokens в чат. Calendly още няма реален event и не е условие за безплатния резултат или контактната заявка.
2. Миграциите **001 и 002** и deploy OFF са изпълнени в съществуващата база/Worker. Първо провери Cloudflare 1010 отказа и публичния endpoint от нормален браузър; ако отказът остава, прегледай приложимите Cloudflare security настройки/потърси Cloudflare support. Не заобикаляй блокировката. След достъпен endpoint измери Worker CPU/D1 usage и отказите на чужди/неавторизирани заявки в реалната Free среда.
3. Отвори [Resend Sign up](https://resend.com/signup), регистрирай **Free акаунт с `yordanovangel@web.de`** и потвърди писмото в тази поща. Не избирай платен план, add-on или overages. Ако ползваш друг account email, тестовият sender няма да изпраща до желания адрес.
4. В [Resend API Keys](https://resend.com/api-keys) провери **съществуващия** key и sender scope. Ключът вече е добавен в Production като Variable. Не създавай друг, не променяй типа/правата по предположение и не записвай стойността в Git, frontend или логове.
5. Операторът запазва съществуващите четири app secrets и базата. След реалното потвърждение настройва `EMAIL_PROVIDER=resend`, `SENDER_EMAIL=onboarding@resend.dev`, `OWNER_EMAIL=RESEND_ACCOUNT_EMAIL=yordanovangel@web.de`, verification флаговете и cap ≤100. За Resend не се добавят Cloudflare EMAIL binding, DNS записи или нов Worker. Докато липсва ключ/верификация/одобрена политика, sender остава OFF.
6. След одобрения mailbox/provider процес и контролиран test lead включи private `EMAIL_POLICY_APPROVED`, `EMAIL_ENABLED`, проверките и дневния cap. Провери D1 ACK → outbox → provider ACK → **действително получено писмо**, Instagram-only, повторен request, provider refusal, отнет owner grant и изтриване. След това активирай контактния frontend/backend според QUIZ-SETUP, с точния API origin в CSP. Не включвай email само с фиктивни verification флагове. Ако ключът е предоставен само като Worker secret, той не може да бъде прочетен обратно през API; тестът се прави през действителния Worker след останалите проверки.
7. Cloudflare EMAIL/Event Subscription е отделен запазен вариант за действително притежаван и проверен sending domain. Не се активира за Resend режима. В този тесен обхват Resend delivery се проверява в неговия Dashboard и owner inbox; няма измислено потвърждение за доставка.
8. Anonymous emails се включват отделно **само** след одобрено основание/уведомление и активно opt-in measurement: backend/frontend analytics плюс `ANON_EMAIL_ENABLED`. Пробвай и отказ от съгласие; тогава няма anonymous event/email.

## Проверки и източници

Автоматичните тестове използват истински in-memory SQLite/D1 SQL, WebCrypto и изрични provider/UI mocks. Те не са production email delivery или правно приемане. Точните тестове, браузърни резултати и ограничения са в [QA-QUIZ.md](./QA-QUIZ.md). Home/nav/More/themes/cards/accessibility, целият `app.js`, `styles.css`, DOCS, Auth/sync/дневници/медии и одобреният result engine са запазени.

- [Cloudflare Sending setup](https://developers.cloudflare.com/email-service/get-started/send-emails/)
- [Cloudflare Free sending pricing](https://developers.cloudflare.com/email-service/platform/pricing/)
- [Native binding и error codes](https://developers.cloudflare.com/email-routing/email-workers/send-email-workers/)
- [Sending Event Subscriptions](https://developers.cloudflare.com/email-service/reference/event-subscriptions/)
- [Activity log / accepted срещу delivered](https://developers.cloudflare.com/email-service/observability/logs/)
- [Queues Free quotas](https://developers.cloudflare.com/queues/platform/pricing/)
- [Brevo Free](https://www.brevo.com/pricing/) и [sender verification](https://help.brevo.com/hc/en-us/articles/208836149-Create-a-new-sender)
- [Resend Free](https://resend.com/pricing), [24-hour idempotency](https://resend.com/docs/dashboard/emails/idempotency-keys), [test sender restriction](https://resend.com/docs/knowledge-base/403-error-resend-dev-domain)
- [Resend Send Email API](https://resend.com/docs/api-reference/emails/send-email), [sending-only key](https://resend.com/docs/api-reference/api-keys/create-api-key), [documented errors](https://resend.com/docs/api-reference/errors), [message storage restrictions](https://resend.com/docs/knowledge-base/how-do-i-ensure-sensitive-data-isnt-stored-on-resend)

Когато Cloudflare developer страниците отказаха директен fetch, съответният актуален source беше проверен чрез официалното [cloudflare/cloudflare-docs production дърво](https://github.com/cloudflare/cloudflare-docs/tree/production/src/content/docs/email-service) и споделените partials. Условията се проверяват отново при реалното активиране.
