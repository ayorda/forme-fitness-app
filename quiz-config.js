/* Public configuration only. No secret, role, notification recipient or provider token.
   The owner-chosen privacy contact is public. Activation requires QUIZ-SETUP.md. */
(function(root){'use strict';root.FORME_QUIZ_CONFIG=Object.freeze({
 schema:1,apiBase:'https://forme-quiz.yordanovangel.workers.dev',calendlyUrl:'',contactEnabled:false,analyticsEnabled:false,
 heroImage:'',controllerName:'Angel Yordanov',privacyContact:'coaching.angelyordanov@gmail.com',retentionText:Object.freeze({
  bg:'При активирана услуга Quiz заявките, контактите и отговорите се пазят 90 дни от изпращането; събитията от отделно разрешено измерване — 30 дни; маркерите след изтриване — 30 дни от изтриването. Изтеклите записи се премахват при следващото ежедневно почистване, обичайно до още 24 часа при работещ график. Имейлите и възстановимите копия се управляват отделно по описания процес.',
  en:'When the service is enabled, Quiz requests, contacts and answers are kept for 90 days from submission; separately permitted measurement events for 30 days; deletion markers for 30 days from deletion. Expired records are removed at the next daily cleanup, normally within a further 24 hours while scheduling is operational. Emails and recoverable copies are handled separately under the documented process.',
  de:'Bei aktiviertem Dienst werden Quiz-Anfragen, Kontakte und Antworten 90 Tage ab Übermittlung gespeichert; gesondert erlaubte Messereignisse 30 Tage; Löschmarker 30 Tage ab Löschung. Abgelaufene Datensätze werden beim nächsten täglichen Bereinigungslauf entfernt, bei funktionierendem Zeitplan normalerweise innerhalb weiterer 24 Stunden. E-Mails und wiederherstellbare Kopien werden nach dem beschriebenen Verfahren gesondert behandelt.'
 }),noticeVersion:'quiz-contact-2',retentionApproved:false
});})(typeof window==='undefined'?globalThis:window);
