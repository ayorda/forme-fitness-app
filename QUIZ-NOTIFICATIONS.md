# FORME Quiz Addendum 1.1 — контакти и известия

Публичният Quiz остава безплатен, без регистрация и с **точно седемте одобрени въпроса**. След Q7 има отделен незадължителен контакт екран на BG/EN/DE. „Пропусни — покажи резултата ми“ работи и при празни или невалидни полета. Instagram, имейл и име са незадължителни; за **контактна заявка** са нужни поне един валиден канал, изрично непредварително избрано съгласие и 18+. При един канал той е предпочитаният; при два посетителят избира. Няма автоматични Instagram DM, бюлетин или рекламен списък.

**Текущо live:** локален Quiz, контакт екран/Skip, резултат и офлайн достъп. На 09.12.2026 е внедрен реалният backend в съществуващия `forme-quiz` с private D1 `forme-quiz-private`, binding `DB`, миграции 001/002 и четирите app secrets. **NEEDS SETUP:** owner role/grant, одобрена политика, email sender/binding и проверен публичен HTTP достъп. Всички collection/email флагове остават OFF; няма изпратен истински имейл или събрани production контакти. [Проверено внедряване и оставащи ограничения](./QUIZ-SETUP.md#проверено-внедряване--09122026).

В настоящия Worker няма `EMAIL` binding и `SENDER_EMAIL` е празен. Verification флаговете са false. Токенът е валиден за Workers/D1, но Email Routing destination read връща 403/10000; акаунтните домейни и verified recipients остават непотвърдени, а не обявени за несъществуващи. Публичният Worker URL връща Cloudflare 1010 за тази работна среда; отказът не е заобикалян и няма end-to-end или inbox потвърждение.

## Избрано решение при 0 €

Избран е **Cloudflare Email Service, native Workers `EMAIL.send` binding**, само до фиксирания верифициран собствен адрес. Получателят е server configuration `OWNER_EMAIL` с предложена стойност `yordanovangel@web.de`; публичният клиент не може да го задава. Съществуващи публични бизнес контакти в старото приложение не се променят. Няма SMTP/API тайна във frontend, HTML или Service Worker.

Официалната документация, проверена на 09.12.2026, допуска Workers Free изпращане **само до verified destination addresses** в същия акаунт, без такса за тези изпращания. Този структуриран binding изисква реален sending domain на Cloudflare DNS и onboarding за изпращане. Sender адресът не е измислен: `SENDER_EMAIL` остава празен, verification флаговете false. Не се купува домейн и не се включва Workers Paid. Наличието на собствен подходящ домейн още не е потвърдено.

| Вариант | Проверени Free ограничения | Необходими настройки |
| --- | --- | --- |
| Cloudflare — избран | Само verified destination addresses; тези изпращания са безплатни | Cloudflare DNS/sending domain, истински sender, verified owner inbox, ограничен binding, Free runtime QA |
| Brevo — оценен резервен вариант, не е интегриран | Free forever, до 300 имейла/ден, sending approval | Акаунт, потвърден sender; domain authentication/DKIM/DMARC според изпращача и правилата на получателите. API key само като Worker secret |
| Resend — оценен резервен вариант, не е интегриран | Free до 100/ден и 3000/месец; idempotency key 24 часа | За собствен production sender — verified domain/DNS и private API key. `resend.dev` тестовият sender е ограничен до собствения адрес на акаунта |

Ако няма подходящ домейн/право за Cloudflare Sending, избраният sender остава изключен. Резервните доставчици не се активират автоматично и не се обещава работещ имейл без реалните им настройки.

## Какво прави сървърът

`002_notifications.sql` е **добавъчна миграция** след непроменената `001.sql`; съществуващите записи, ID, разписки и отговори се пазят. Новият `notifications.mjs` е server-only. Нов lead и един encrypted outbox snapshot се записват в обща D1 batch transaction. Изпращането се планира след потвърдения durable запис чрез `waitUntil`, с cron резервен път на пет минути. HTTP ACK не чака доставчика. Неуспех на имейла не изтрива lead и не изисква повторен Quiz.

- Стабилен notification ID: `lead:<requestId>` или `anonymous:<sessionId>`. D1 unique key и атомен lease спират повторни request/event/cron доставки и паралелни изпращания.
- Състояния: `pending`, `sent`, `retryable_failure`, `permanent_failure`. `sent` означава **прието от доставчика**, не прочетено или получено от човека.
- Cloudflare binding не документира идемпотентен send key. Само явен отказ `E_RATE_LIMIT_EXCEEDED`/`E_DAILY_LIMIT_EXCEEDED` се опитва отново: общо максимум **3 provider опита**, с 5/10-минутно изчакване. Timeout, неизвестен отговор, crash след започнат dispatch или проблем след provider ACK спират повторното изпращане като `acceptance_unknown`. Това избягва сляп дубликат, но **не обещава exactly-once доставка**. Операторът проверява Activity log, без да пуска ръчно повторно същото съобщение на сляпо.
- Сървърен дневен лимит до 100 опита, общ за контактни и анонимни известия; изчерпването оставя чакащите записи. Free квоти на Workers/D1/Queues могат също да спрат обработката; не включват автоматично платен план.
- Outbox payload е AES-GCM; след provider acceptance или окончателно спиране се премахва. Последната грешка е само allowlisted технически код, без provider body, контакти или тайни. Ретенцията/изтриването на parent lead/event премахва и съответния outbox ред.
- Уведомлението за lead включва сървърна дата, наличните контакти, цел, всички седем отговора, focus, next step, coarse source, contact permission, notice version и вътрешен lead ID. Линкът до `#coach-dashboard` изисква истинска owner авторизация. Няма receipt, Auth token или публична частна страница в имейла. Instagram-only работи по същия път.
- Валидни legacy `quiz-contact-1` заявки/разписки остават съвместими, но **не получават ново имейл известие със старото уведомление**. Няма ретроактивно изпращане за съществуващите записи. Новият UI използва `quiz-contact-2`; версията на самия assessment остава `1.0`.

## Потвърждение за доставка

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

## Точни действия на собственика за бъдещо активиране

1. Защитената Workers/D1 връзка вече е проверена. За owner авторизация са нужни проверен Firebase UID, срок на ролята и отделно разрешен Firebase Admin достъп; Cloudflare токенът не дава Firebase права. Изпълни controller/retention/mailbox/backup стъпките от QUIZ-SETUP, включително защитено owner копие на DATA_KEY. Не изпращай пароли, API ключове или tokens в чат. Calendly още няма реален event и не е условие за безплатния резултат или контактната заявка.
2. Миграциите **001 и 002** и deploy OFF са изпълнени в съществуващата база/Worker. Първо провери Cloudflare 1010 отказа и публичния endpoint от нормален браузър; ако отказът остава, прегледай приложимите Cloudflare security настройки/потърси Cloudflare support. Не заобикаляй блокировката. След достъпен endpoint измери Worker CPU/D1 usage и отказите на чужди/неавторизирани заявки в реалната Free среда.
3. Ако имаш собствен подходящ домейн на Cloudflare DNS, Email Service → Email Sending → **Onboard Domain**. Провери съществуващите SPF/DKIM/DMARC/MX настройки; не презаписвай чужда пощенска конфигурация. Не купувай нов домейн или план. Избери действителния sender от този домейн и изключи неодобрения Email Preview.
4. Добави `yordanovangel@web.de` като **destination address** и потвърди полученото писмо сам. Постави истинския sender в private `SENDER_EMAIL`; потвърди `OWNER_EMAIL` и verification флаговете само след реалната проверка.
5. Добави `send_email` binding с `name:"EMAIL"`, `allowed_destination_addresses:["yordanovangel@web.de"]` и `allowed_sender_addresses:[<реалния потвърден sender>]`. Няма нужда от SMTP парола или външен API token за native binding. `remote:true` в локална разработка изпраща действителни писма — не го включвай за автоматичните тестове.
6. След одобрения mailbox/provider процес и реален ограничен test lead включи private `EMAIL_POLICY_APPROVED`, `EMAIL_ENABLED`, проверките и дневния cap. Провери D1 ACK → outbox → provider ACK → действително получено писмо, Instagram-only, повторен request, provider refusal, отнет owner grant и изтриване. След това активирай контактния frontend/backend според QUIZ-SETUP, с точния API origin в CSP. Не включвай email само с фиктивни verification флагове.
7. По желание, при реални Free права: създай отделна private Queue и Email Sending Event Subscription за същия домейн; настрой consumer `max_retries:3`, queue/account/subscription/zone/domain IDs в private vars. Едва тогава включи `EMAIL_DELIVERY_EVENTS_ENABLED`. `deliveredAt` трябва да идва от реално доверено събитие.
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

Когато Cloudflare developer страниците отказаха директен fetch, съответният актуален source беше проверен чрез официалното [cloudflare/cloudflare-docs production дърво](https://github.com/cloudflare/cloudflare-docs/tree/production/src/content/docs/email-service) и споделените partials. Условията се проверяват отново при реалното активиране.
