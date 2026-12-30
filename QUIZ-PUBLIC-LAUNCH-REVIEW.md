# FORME Quiz — публично активиране: текстове за приемане

30.12.2026 · **ЧЕРНОВА ЗА СОБСТВЕНИКА — публичното събиране е ИЗКЛЮЧЕНО.**

Този документ подготвя публичното уведомление и операторските решения. Той не е публикувана правна политика, не заменя [PRIVACY.md](./PRIVACY.md) и не представлява правно одобрение. Избраните от собственика срокове 90/30/30 дни са записани като техническа чернова. `CONTACT_ENABLED`, `POLICY_APPROVED`, `EMAIL_ENABLED`, `EMAIL_POLICY_APPROVED` и frontend `contactEnabled`/`retentionApproved` остават `false` до изрично приемане и проверка на условията по-долу. Защитеният Owner тест е отделен.

Планираният канал без собствен домейн е Gmail API с разрешение `gmail.send` за работната поща. OAuth връзката е записана криптирано в private D1. Собственикът съобщи, че Google OAuth приложението е In production, и потвърди получаването на един контролен Gmail Owner тест. Това доказва доставката на този тест, но не е реална публична кандидатура или приемане на политиката. Общият provider остава `resend`, а публичното изпращане е изключено.

## Текст за контактния екран — BG

**Искаш ли персонални насоки за калистеника?** Оценката ти е готова. Ако искаш личен отговор, можеш доброволно да оставиш Instagram потребителско име или имейл; първото име е по желание. Можеш да пропуснеш тази стъпка и да видиш безплатния си резултат без регистрация.

Ако изпратиш заявка, Angel Yordanov (FORME; coaching.angelyordanov@gmail.com) ще използва предоставения канал, седемте ти отговора и резултата само за обработване на заявката и евентуален личен отговор. За съхранението и уведомлението се планират Cloudflare и Google Gmail API. Не те записваме за бюлетин или реклама. Постави отделна отметка, ако искаш да се свържем с теб, и потвърди, че си навършил/а 18 години. Полетата и отметките не са предварително избрани. Можеш да оттеглиш разрешението или да поискаш достъп, корекция или изтриване на посочения имейл; при изпратена заявка запази получената разписка.

**Предложени срокове, предмет на окончателно приемане:** заявката, контактът, отговорите и резултатът — 90 дни от изпращането; отделни измервателни събития — 30 дни само при отделно разрешено измерване; минимални маркери след изтриване — 30 дни от изтриването. Ежедневното изтриване се изпълнява след срока, обичайно до още 24 часа при работещ график. Възстановими копия в Cloudflare D1 могат да останат до 7 дни; имейл копията в Gmail се обработват отделно. Подробности и права: [политика за поверителност](./PRIVACY.md).

## Contact-screen text — EN

**Want personal calisthenics guidance?** Your assessment is complete. If you would like a personal reply, you may optionally provide an Instagram username or email address; your first name is optional. You can skip this step and view your free result without an account.

If you submit a request, Angel Yordanov (FORME; coaching.angelyordanov@gmail.com) will use your chosen contact channel, seven answers and assessment result solely to handle your request and possibly reply personally. Cloudflare and Google Gmail API are planned for storage and notification. This does not sign you up for a newsletter or advertising. Tick a separate box if you want to be contacted, and confirm that you are at least 18. Fields and boxes are not preselected. You may withdraw permission or request access, correction or deletion at the address above; keep your receipt if you submit a request.

**Proposed periods, subject to final approval:** request, contact, answers and result — 90 days from submission; separate measurement events — 30 days only if measurement is separately permitted; minimal post-deletion markers — 30 days from deletion. Daily deletion runs after the period, normally within a further 24 hours while scheduling works. Recoverable Cloudflare D1 copies may remain for up to 7 days; copies in the owner's Gmail mailbox are handled separately. Details and rights: [privacy policy](./PRIVACY.md).

## Text für den Kontaktbildschirm — DE

**Möchtest du persönliche Calisthenics-Hilfe?** Deine Auswertung ist fertig. Für eine persönliche Antwort kannst du freiwillig deinen Instagram-Benutzernamen oder deine E-Mail-Adresse angeben; der Vorname ist optional. Du kannst diesen Schritt überspringen und dein kostenloses Ergebnis ohne Konto ansehen.

Wenn du eine Anfrage sendest, verwendet Angel Yordanov (FORME; coaching.angelyordanov@gmail.com) deinen gewählten Kontaktweg, deine sieben Antworten und dein Ergebnis ausschließlich zur Bearbeitung deiner Anfrage und für eine mögliche persönliche Antwort. Cloudflare und Google Gmail API sind für Speicherung und Benachrichtigung vorgesehen. Du wirst dadurch nicht für einen Newsletter oder Werbung angemeldet. Setze ein eigenes Häkchen, wenn du kontaktiert werden möchtest, und bestätige, dass du mindestens 18 Jahre alt bist. Felder und Häkchen sind nicht vorausgewählt. Unter der genannten Adresse kannst du deine Einwilligung widerrufen oder Auskunft, Berichtigung oder Löschung verlangen; bewahre bei einer Anfrage die Bestätigung auf.

**Vorgeschlagene Fristen, vorbehaltlich der endgültigen Freigabe:** Anfrage, Kontakt, Antworten und Ergebnis — 90 Tage ab Übermittlung; getrennte Messereignisse — 30 Tage nur bei gesondert erlaubter Messung; minimale Löschmarker — 30 Tage ab Löschung. Die tägliche Löschung erfolgt nach Ablauf der Frist, bei funktionierendem Zeitplan normalerweise innerhalb weiterer 24 Stunden. Wiederherstellbare Cloudflare-D1-Kopien können bis zu 7 Tage bestehen bleiben; Kopien im Gmail-Postfach des Betreibers werden gesondert behandelt. Einzelheiten und Rechte: [Datenschutzerklärung](./PRIVACY.md).

## Проверки и решения преди включване

| Условие | Проверено / остава |
| --- | --- |
| Седем въпроса, доброволен контакт, Skip, 18+ и отделно съгласие | Съществуват; не се променят от тази чернова. |
| Worker, D1, CORS и ограничения | Съществуващият Worker приема публични заявки само от точния origin `https://ayorda.github.io`; `OPTIONS` и JSON грешките са отделни. Публичните `/challenge` и `/leads` са изключени. Има лимит 20/час за доверен Cloudflare IP и 10 000/ден за съответния route, idempotent request/session и атомен D1 lead/outbox. Това не е доказателство за публичен Production тест или защита срещу разпределен спам. |
| Отговор и известие | След D1 ACK клиентът получава разписка; D1 outbox има ограничени опити и стабилен ID. `sent` означава приемане от доставчика, а `delivered` изисква отделна проверка. Отделният еднократен Gmail Owner тест е приет от API и получен според собственика; той не е създал кандидатура или outbox запис. Публичен тест не е правен. |
| Граница за публичен email | **Затворено във v0.19.9:** `/challenge` и `/leads` изискват `CONTACT_ENABLED==='true'` и fail-closed `publicSenderReady(env)` преди издаване на предизвикателство и преди приемане на заявка. Публичен Submit с неподготвен Resend или Gmail sender се отказва с 503 `disabled` без запис. Gmail пътят изисква отделните policy/email флагове и точния работен sender/recipient. Историческият Resend Owner Quiz тест има отделен `ownerTestSenderReady()`; текущата Gmail стойност на `SENDER_EMAIL` не го подготвя за ново изпращане. |
| Срокове в D1 | Избрани 90/30/30 дни и ежедневен cron 02:17 UTC; purge остава спрян при `POLICY_APPROVED=false`. Нужно е наблюдение на реалното му изпълнение след включване. |
| Restore и права | D1 Time Travel Free пази възстановими състояния до 7 дни. **Остава:** защитен траен deletion/revocation log извън възстановяваната D1, vault за ключовете, проверена процедура за restore и повторно прилагане на изтривания/отнети права; стар outbox не бива да се изпраща повторно. Реален production restore не е правен. |
| Поща и обработващи | **Остава:** собственикът да приеме срок/изтриване за Gmail, Trash/архиви и да прегледа действителните договори, региони и трансфери с Cloudflare/Google. |
| Публичен изпращач | Gmail връзката и контролният тест са проверени, но `EMAIL_PROVIDER=resend`, `EMAIL_ENABLED=false`, `EMAIL_POLICY_APPROVED=false`, `OWNER_EMAIL_VERIFIED=false` и `SENDER_VERIFIED=false`. След правно и операторско приемане Gmail трябва да се избере изрично като общ provider. Няма закупен домейн или платено ниво. |
| Собственик в Dashboard | Новият работен Firebase Owner е проверен с HTTP 200 и активни claim/D1 grant. Те имат срок; подновяване и проверка на отнемане остават операторски процес. Старият администратор не е премахнат. |
| Правно приемане | Собственикът трябва да потвърди окончателния BG/EN/DE текст, основанието за обработване на контакт и тренировъчни отговори, 90/30/30 дни и операторските процедури. Техническата чернова не е правно становище. |

## Последователност след изрично одобрение

1. Довърши и провери външния deletion log, vault, mailbox/provider cleanup и owner Dashboard достъпа; при нужда уточни текста за доставчиците и трансферите. Публикувай приетия BG/EN/DE текст в приложението и `PRIVACY.md` с версия на уведомлението.
2. **Готово за този етап:** работният Owner има проверен claim/D1 grant, Gmail OAuth е свързан с `gmail.send`, Google app е In production според собственика и един контролен Owner имейл е получен. Следи срока на Owner grant и състоянието на Gmail връзката; refresh token може да бъде отнет независимо от Testing режима. Остани в безплатните квоти.
3. ~~Добави и тествай fail-closed публичен guard за production sender~~ **Готово във v0.19.9:** `publicSenderReady()` пази `/challenge` и `/leads` (503 `disabled` при неподготвен production изпращач, без запис); изолирани Node и браузерни тестове доказват отказа и запазения Owner път. При активиране: сверѝ актуалния remote `main`, Worker bindings и D1; провери, че няма непознат чакащ outbox. След останалите условия задай `EMAIL_PROVIDER=gmail`, `OWNER_EMAIL_VERIFIED=true`, `SENDER_VERIFIED=true`, `EMAIL_POLICY_APPROVED=true`, `EMAIL_ENABLED=true`, `POLICY_APPROVED=true` и `CONTACT_ENABLED=true`, заедно с клиентските `contactEnabled` и `retentionApproved`. Проверѝ окончателния текст на екрана. Запази публичното измерване и анонимните известия изключени без самостоятелно одобрение.
4. Изпълни един контролиран **публичен** Quiz със собствените данни на собственика през реалното приложение; провери HTTP ACK, точно един D1 lead и outbox, Gmail API приемане и отделно потвърдено получаване в пощата. Gmail outbox `sent` сам по себе си не доказва доставка. Повтори същия request ID само за доказване на липса на дублаж. При грешка изключи публичния флаг, без да триеш приета заявка или да изпращаш сляпо повторен имейл.

## Спиране при проблем без загуба на приети данни

Следващите стъпки важат за Worker с проверката `publicSenderReady()` от v0.19.9. Преди промени провери коя версия работи в Cloudflare. Публикуването на интерфейса в GitHub Pages не обновява Worker.

- За да спреш новите публични заявки, задай `CONTACT_ENABLED=false`. При активна политика `/challenge` и `/leads` връщат 503 с код `disabled`. Вече приетите заявки и известията в опашката се запазват. При готов изпращач обработката на опашката продължава.
- За да спреш и изпращането на публични известия, задай `EMAIL_ENABLED=false`. Само тази настройка също блокира новите публични заявки, защото `publicSenderReady()` изисква активен имейл. Вече приетите заявки остават в базата. Ново изпращане от опашката не започва, докато каналът е изключен. Вече започнало изпращане може да приключи.
- При възстановяване остави `CONTACT_ENABLED=false`, провери получателя и записите в `notification_outbox`, `audit` и `leads`. Не преизпращай ръчно известия с неизвестен резултат. При `sent` доставчикът е приел съобщението. Само потвърдената доставка позволява статус `delivered`.
- След одобрение възстанови първо имейл канала и провери обработката на чакащите известия. Отвори приема на нови заявки отделно, след проверките за публично пускане. Настройките за защитения тест на собственика остават отделни.

## Проверки преди публичното пускане

- **Приемане на уведомлението и сроковете:** преди активиране собственикът потвърждава BG/EN/DE текста, основанието, 90/30/30 дни и ежедневния cron 02:17 UTC; проверка на реалното purge изпълнение след включване.
- **Поща и архиви:** собственикът приема срока/изтриването за Gmail, Trash/архиви и преглежда договорите/регионите на Cloudflare/Google.
- **Изтриване и възстановяване:** проверена процедура за restore и повторно прилагане на изтривания/отнети права; защитен траен deletion/revocation log извън възстановяваната D1; vault за ключовете.
- **Достъп до таблото:** отделно проверена Firebase owner самоличност, одобрен claim (`formeQuizAdmin`) и частен D1 grant; проверка на достъп/отнемане; изход/смяна на акаунт изчиства частните данни от екрана.
- **Контролирана заявка:** след всички gates — една заявка със собствените данни на собственика, проверка на разписката, точно един D1 lead + outbox, Gmail API приемане и отделно потвърждение от пощата.

**Граница на текущия етап:** няма разрешение за публично събиране; няма реален публичен Quiz → D1 → Gmail тест. Еднократният Gmail Owner тест е приключил и не се повтаря. Защитеният Owner Quiz тест от 12.12.2026 достигна D1 и Resend `delivered`, но също не изпълнява последната публична проверка. Техническият fail-closed guard е готов и тестван изолирано (v0.19.9); активирането остава операторско решение.
