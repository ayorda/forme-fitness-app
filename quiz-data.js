/* Approved seven-question assessment and localized copy; no user data. */
(function(root){
'use strict';
const VERSION='1.0';
const GOALS=Object.freeze(['first_muscle_up','clean_muscle_up','front_lever','handstand','general_strength']);
const EQUIPMENT=Object.freeze(['bar','parallel','bands','rings','none']);
const NEXT=Object.freeze(['free','plan','coaching']);
const FIELDS=Object.freeze(['goal','q2','q3','struggle','frequency','equipment','nextStep']);
const STRUGGLES=Object.freeze({first_muscle_up:['pull_strength','explosiveness','transition','technique','not_sure'],clean_muscle_up:['pull_strength','explosiveness','transition','technique','not_sure'],front_lever:['pull_strength','body_tension','straight_arm','technique','not_sure'],handstand:['balance','shoulder_strength','confidence','alignment','not_sure'],general_strength:['strength','consistency','mobility','technique','not_sure']});
const BANDS=Object.freeze({pullups:[[0,3],[4,7],[8,12],[13,null]],tuck:[[0,0],[1,5],[6,12],[13,null]],wall:[[0,0],[1,15],[16,30],[31,null]],dips:[[0,0],[1,5],[6,10],[11,null]],balance:[[0,0],[1,3],[4,10],[11,null]]});
const PROFILE_STEPS={"foundation":["pull","dip","tension"],"explosive":["explosive","pull","control"],"transition":["transition","control","pull"],"clean_strength":["pull","dip","control"],"clean_height":["explosive","control","transition"],"clean_transition":["transition","control","tension"],"clean_consistency":["control","transition","pull"],"tuck_foundation":["pull","tuck","tension"],"body_tension":["tension","tuck","control"],"straight_control":["straight","tuck","tension"],"lever_progression":["tuck","straight","control"],"wall_foundation":["wall","shoulders","alignment"],"shoulder_control":["shoulders","wall","alignment"],"alignment":["alignment","wall","control"],"balance":["balance","alignment","shoulders"],"general_strength":["control","pull","tension"],"regularity":["regularity","control","tension"],"mobility":["mobility","control","regularity"]};
const ROWS={
 "hero.title": [
  "Колко близо си до целта си в калистениката?",
  "How Close Are You to Your Calisthenics Goal?",
  "Wie nahe bist du deinem Calisthenics-Ziel?"
 ],
 "hero.intro": [
  "Направи кратка самооценка, открий текущия си фокус и следващата стъпка.",
  "Take a quick assessment, discover your current level, and find your next step.",
  "Mach eine kurze Selbsteinschätzung und entdecke deinen aktuellen Schwerpunkt und nächsten Schritt."
 ],
 "hero.free": [
  "Безплатна самооценка",
  "Free Assessment",
  "Kostenlose Einschätzung"
 ],
 "hero.questions": [
  "7 въпроса",
  "7 Questions",
  "7 Fragen"
 ],
 "hero.time": [
  "Около 1–2 минути",
  "Around 1–2 Minutes",
  "Etwa 1–2 Minuten"
 ],
 "hero.account": [
  "Без регистрация",
  "No Account Required",
  "Kein Konto erforderlich"
 ],
 "hero.start": [
  "НАПРАВИ БЕЗПЛАТНИЯ ТЕСТ",
  "START FREE QUIZ",
  "KOSTENLOSEN QUIZ STARTEN"
 ],
 "book.short": [
  "БЕЗПЛАТЕН 30-МИНУТЕН РАЗГОВОР",
  "BOOK A FREE 30-MIN CALL",
  "KOSTENLOSES 30-MIN-GESPRÄCH BUCHEN"
 ],
 "book.full": [
  "ЗАПАЗИ БЕЗПЛАТНА 30-МИНУТНА КОНСУЛТАЦИЯ",
  "BOOK A FREE 30-MINUTE CONSULTATION",
  "KOSTENLOSES 30-MINÜTIGES BERATUNGSGESPRÄCH BUCHEN"
 ],
 "quiz.title": [
  "Самооценка в калистениката",
  "Calisthenics assessment",
  "Calisthenics-Selbsteinschätzung"
 ],
 "quiz.welcome": [
  "Седем кратки въпроса за твоята следваща стъпка",
  "Seven quick questions about your next step",
  "Sieben kurze Fragen zu deinem nächsten Schritt"
 ],
 "quiz.intro": [
  "Резултатът е предварителна насока по твоите отговори, без регистрация или имейл. Той не удостоверява техника и не е индивидуална тренировъчна програма.",
  "Your answers give you preliminary guidance, without registration or email. This does not verify technique or create an individual training plan.",
  "Deine Antworten ergeben eine erste Orientierung, ohne Registrierung oder E-Mail. Sie bestätigt keine Technik und erstellt keinen individuellen Trainingsplan."
 ],
 "quiz.storage": [
  "Последният резултат се пази на това устройство. Отговорите за текущия опит остават само в тази браузърна сесия; контактни данни не се записват локално.",
  "Your latest result is saved on this device. Answers for the current attempt stay in this browser session; contact details are not saved locally.",
  "Dein letztes Ergebnis wird auf diesem Gerät gespeichert. Antworten des aktuellen Versuchs bleiben in dieser Browsersitzung; Kontaktdaten werden nicht lokal gespeichert."
 ],
 "quiz.begin": [
  "Започни",
  "Begin",
  "Beginnen"
 ],
 "quiz.next": [
  "Напред",
  "Next",
  "Weiter"
 ],
 "quiz.previous": [
  "Назад",
  "Previous",
  "Zurück"
 ],
 "quiz.finish": [
  "Виж резултата",
  "See my result",
  "Ergebnis ansehen"
 ],
 "quiz.step": [
  "Въпрос {current} от {total}",
  "Question {current} of {total}",
  "Frage {current} von {total}"
 ],
 "quiz.progress": [
  "Напредък в теста",
  "Quiz progress",
  "Quiz-Fortschritt"
 ],
 "quiz.retake": [
  "Направи теста отново",
  "Retake Quiz",
  "Quiz wiederholen"
 ],
 "quiz.last": [
  "Последен резултат на устройството",
  "Last result on this device",
  "Letztes Ergebnis auf diesem Gerät"
 ],
 "quiz.clear": [
  "Изтрий Quiz резултата на устройството",
  "Clear this device’s Quiz result",
  "Quiz-Ergebnis auf diesem Gerät löschen"
 ],
 "quiz.discardTitle": [
  "Да изтрия ли незавършения опит?",
  "Discard this unfinished attempt?",
  "Diesen unvollständigen Versuch verwerfen?"
 ],
 "quiz.discardBody": [
  "Отговорите от текущия опит ще се изгубят. Последният завършен резултат се пази до изрично изтриване или нов завършен опит.",
  "Your current answers will be lost. Your last completed result stays until you clear it or complete another attempt.",
  "Deine aktuellen Antworten gehen verloren. Das letzte abgeschlossene Ergebnis bleibt, bis du es löschst oder einen neuen Versuch abschließt."
 ],
 "quiz.keep": [
  "Продължи теста",
  "Keep working",
  "Quiz fortsetzen"
 ],
 "quiz.discard": [
  "Изтрий опита",
  "Discard attempt",
  "Versuch verwerfen"
 ],
 "quiz.multi": [
  "Можеш да избереш повече от един отговор. „Нито едно“ отменя другите избори.",
  "You can select more than one answer. “None of These” clears other selections.",
  "Mehrere Antworten sind möglich. „Nichts davon“ hebt die anderen Auswahlen auf."
 ],
 "quiz.invalid": [
  "Избери валиден отговор, за да продължиш.",
  "Select a valid answer to continue.",
  "Wähle eine gültige Antwort, um fortzufahren."
 ],
 "q.goal": [
  "Каква е основната ти цел в калистениката?",
  "What's your main calisthenics goal?",
  "Was ist dein wichtigstes Calisthenics-Ziel?"
 ],
 "q.pullups": [
  "Колко стриктни набирания можеш да направиш?",
  "How many strict pull-ups can you do?",
  "Wie viele saubere Klimmzüge schaffst du?"
 ],
 "q.tuck": [
  "Колко дълго можеш да задържиш Tuck Front Lever?",
  "How long can you hold a Tuck Front Lever?",
  "Wie lange kannst du einen Tuck Front Lever halten?"
 ],
 "q.wall": [
  "Колко дълго можеш да задържиш стойка на ръце до стена?",
  "How long can you hold a Wall Handstand?",
  "Wie lange kannst du einen Handstand an der Wand halten?"
 ],
 "q.dips": [
  "Можеш ли да правиш кофички на прав лост?",
  "Can you do straight bar dips?",
  "Schaffst du Dips an einer geraden Stange?"
 ],
 "q.balance": [
  "Можеш ли да балансираш в свободна стойка на ръце?",
  "Can you balance in a freestanding handstand?",
  "Kannst du im freien Handstand balancieren?"
 ],
 "q.struggle": [
  "Кое те затруднява най-много?",
  "What's your biggest struggle?",
  "Was fällt dir am schwersten?"
 ],
 "q.frequency": [
  "Колко често тренираш?",
  "How often do you train?",
  "Wie oft trainierst du?"
 ],
 "q.equipment": [
  "С какво оборудване разполагаш?",
  "What equipment do you have?",
  "Welche Ausrüstung hast du?"
 ],
 "q.next": [
  "Каква следваща стъпка предпочиташ?",
  "What's your preferred next step?",
  "Was wäre dein bevorzugter nächster Schritt?"
 ],
 "goal.first_muscle_up": [
  "Първо силово възлизане",
  "Get My First Muscle-up",
  "Meinen ersten Muscle-up schaffen"
 ],
 "goal.clean_muscle_up": [
  "По-добра техника на силовото възлизане",
  "Improve My Muscle-up Technique",
  "Meine Muscle-up-Technik verbessern"
 ],
 "goal.front_lever": [
  "Научаване на Front Lever",
  "Learn Front Lever",
  "Front Lever lernen"
 ],
 "goal.handstand": [
  "Усъвършенстване на стойката на ръце",
  "Master Handstand",
  "Handstand meistern"
 ],
 "goal.general_strength": [
  "Обща сила в калистениката",
  "Build General Calisthenics Strength",
  "Allgemeine Calisthenics-Kraft aufbauen"
 ],
 "option.notYet": [
  "Все още не",
  "Not Yet",
  "Noch nicht"
 ],
 "option.never": [
  "Все още не / не съм опитвал",
  "Not Yet / Never Tried",
  "Noch nicht / noch nie versucht"
 ],
 "option.no": [
  "Не",
  "No",
  "Nein"
 ],
 "option.seconds": [
  "{range} секунди",
  "{range} Seconds",
  "{range} Sekunden"
 ],
 "struggle.pull_strength": [
  "Сила при дърпане",
  "Pulling Strength",
  "Zugkraft"
 ],
 "struggle.explosiveness": [
  "Експлозивност",
  "Explosiveness",
  "Explosivität"
 ],
 "struggle.transition": [
  "Преходът над лоста",
  "Transition",
  "Übergang über die Stange"
 ],
 "struggle.technique": [
  "Техника",
  "Technique",
  "Technik"
 ],
 "struggle.not_sure": [
  "Не съм сигурен",
  "Not Sure",
  "Nicht sicher"
 ],
 "struggle.body_tension": [
  "Корем и напрежение в тялото",
  "Core & Body Tension",
  "Rumpf- und Körperspannung"
 ],
 "struggle.straight_arm": [
  "Контрол с изпънати ръце",
  "Straight-Arm Control",
  "Kontrolle mit gestreckten Armen"
 ],
 "struggle.balance": [
  "Баланс",
  "Balance",
  "Balance"
 ],
 "struggle.shoulder_strength": [
  "Сила в раменете",
  "Shoulder Strength",
  "Schulterkraft"
 ],
 "struggle.confidence": [
  "Страх и увереност",
  "Fear & Confidence",
  "Angst und Selbstvertrauen"
 ],
 "struggle.alignment": [
  "Подреждане на тялото",
  "Body Alignment",
  "Körperausrichtung"
 ],
 "struggle.strength": [
  "Сила",
  "Strength",
  "Kraft"
 ],
 "struggle.consistency": [
  "Редовност",
  "Consistency",
  "Regelmäßigkeit"
 ],
 "struggle.mobility": [
  "Мобилност",
  "Mobility",
  "Beweglichkeit"
 ],
 "frequency.0": [
  "В момента не тренирам",
  "Not Currently Training",
  "Ich trainiere derzeit nicht"
 ],
 "frequency.1": [
  "1–2 дни седмично",
  "1–2 Days per Week",
  "1–2 Tage pro Woche"
 ],
 "frequency.2": [
  "3–4 дни седмично",
  "3–4 Days per Week",
  "3–4 Tage pro Woche"
 ],
 "frequency.3": [
  "5+ дни седмично",
  "5+ Days per Week",
  "5+ Tage pro Woche"
 ],
 "equipment.bar": [
  "Лост за набиране",
  "Pull-up Bar",
  "Klimmzugstange"
 ],
 "equipment.parallel": [
  "Успоредка",
  "Parallel Bars",
  "Barren"
 ],
 "equipment.bands": [
  "Ластици",
  "Resistance Bands",
  "Widerstandsbänder"
 ],
 "equipment.rings": [
  "Халки",
  "Rings",
  "Ringe"
 ],
 "equipment.none": [
  "Нито едно от изброените",
  "None of These",
  "Nichts davon"
 ],
 "next.free": [
  "Безплатни насоки за тренировки",
  "Free Training Guidance",
  "Kostenlose Trainingshinweise"
 ],
 "next.plan": [
  "Структуриран тренировъчен план",
  "Structured Training Plan",
  "Strukturierter Trainingsplan"
 ],
 "next.coaching": [
  "Личен треньор",
  "Personal Coaching",
  "Persönliches Coaching"
 ],
 "next.notice": [
  "Интересът към план или треньор не е поръчка или съгласие за контакт. Индивидуални програми не се създават автоматично.",
  "Interest in a plan or coach is not an order or contact consent. Individual programs are not created automatically.",
  "Interesse an einem Plan oder Coach ist weder eine Bestellung noch eine Kontaktzustimmung. Individuelle Programme werden nicht automatisch erstellt."
 ],
 "result.title": [
  "Твоята самооценка в калистениката",
  "Your Calisthenics Assessment",
  "Deine Calisthenics-Selbsteinschätzung"
 ],
 "result.focus": [
  "Предложен текущ фокус",
  "Suggested Current Training Focus",
  "Vorgeschlagener aktueller Trainingsschwerpunkt"
 ],
 "result.steps": [
  "До три следващи стъпки",
  "Up to three next steps",
  "Bis zu drei nächste Schritte"
 ],
 "result.resources": [
  "Налични безплатни ресурси във FORME",
  "Existing free resources in FORME",
  "Vorhandene kostenlose Inhalte in FORME"
 ],
 "result.explore": [
  "РАЗГЛЕДАЙ СЛЕДВАЩИТЕ СТЪПКИ",
  "EXPLORE MY NEXT STEPS",
  "MEINE NÄCHSTEN SCHRITTE ANSEHEN"
 ],
 "result.consult": [
  "Искаш персонална насока? Нека обсъдим целта, текущото ти ниво и следващите стъпки в тренировките.",
  "Want personalized guidance? Let’s talk about your goals, current level and the next steps in your training.",
  "Möchtest du persönliche Unterstützung? Lass uns über deine Ziele, deinen aktuellen Stand und die nächsten Trainingsschritte sprechen."
 ],
 "result.provisional": [
  "Това е предварителна насока по самооценка. Отговорите не удостоверяват техника, усвоено умение или готовност за напреднало движение.",
  "This is preliminary self-reported guidance. Answers do not verify technique, mastery or readiness for an advanced movement.",
  "Dies ist eine erste Orientierung anhand deiner Selbstauskunft. Die Antworten bestätigen weder Technik noch Können oder Bereitschaft für eine fortgeschrittene Bewegung."
 ],
 "result.instructions": [
  "Виж инструкциите",
  "View instructions",
  "Anleitung ansehen"
 ],
 "result.workout": [
  "Разгледай тренировката",
  "Explore workout",
  "Training ansehen"
 ],
 "result.nextCoach": [
  "Избра личен треньор като следваща стъпка. Това е само отбелязан избор — заявка не е изпращана и нищо не е записано.",
  "You chose personal coaching as your next step. This is only a noted choice — no request was sent and nothing was recorded.",
  "Du hast persönliches Coaching als nächsten Schritt gewählt. Dies ist nur eine notierte Auswahl — keine Anfrage gesendet, nichts gespeichert."
 ],
 "result.nextPlan": [
  "Избра структуриран тренировъчен план като следваща стъпка. Това е само отбелязан избор — тук няма автоматично създадена индивидуална програма.",
  "You chose a structured training plan as your next step. This is only a noted choice — no individual program has been generated here.",
  "Du hast einen strukturierten Trainingsplan als nächsten Schritt gewählt. Dies ist nur eine notierte Auswahl — hier wurde kein individueller Plan erstellt."
 ],
 "warning.contradictory": [
  "Някои отговори не са съгласувани. Провери ги; резултатът не определя категорично нивото или техническата ти трудност.",
  "Some answers are inconsistent. Review them; this result does not conclusively determine your level or technical difficulty.",
  "Einige Antworten passen nicht zusammen. Prüfe sie; das Ergebnis bestimmt dein Niveau oder deine technische Schwierigkeit nicht abschließend."
 ],
 "warning.bar": [
  "За специфичната работа на лост е необходим сигурен лост. Без него започни с наличните упражнения за обща сила и напрежение на тялото.",
  "Bar-specific work needs a secure pull-up bar. Without one, begin with the available general strength and body-tension exercises.",
  "Für stangenspezifisches Training brauchst du eine sichere Klimmzugstange. Ohne sie beginne mit den vorhandenen Übungen für allgemeine Kraft und Körperspannung."
 ],
 "warning.wall": [
  "Упражненията до стена изискват подходяща стабилна стена и свободно пространство.",
  "Wall exercises require a suitable stable wall and clear space.",
  "Wandübungen erfordern eine geeignete stabile Wand und freien Platz."
 ],
 "warning.uncertain": [
  "Посочената трудност не може да се потвърди само с този тест. Използвай насоките като отправна точка.",
  "The reported difficulty cannot be confirmed by this quiz alone. Use the guidance as a starting point.",
  "Die angegebene Schwierigkeit lässt sich mit diesem Quiz allein nicht bestätigen. Nutze die Hinweise als Ausgangspunkt."
 ],
 "step.pull": [
  "Развивай контролирани стриктни набирания с подходяща по-лесна прогресия.",
  "Develop controlled strict pull-ups using a suitable easier progression.",
  "Entwickle kontrollierte, saubere Klimmzüge mit einer passenden leichteren Progression."
 ],
 "step.dip": [
  "Изгради контрол в подходяща прогресия на кофичките.",
  "Build control with an appropriate dip progression.",
  "Baue Kontrolle mit einer passenden Dip-Progression auf."
 ],
 "step.tension": [
  "Тренирай стабилно напрежение на тялото с контролирана базова позиция.",
  "Practice stable body tension with a controlled foundation hold.",
  "Übe stabile Körperspannung in einer kontrollierten Grundposition."
 ],
 "step.explosive": [
  "Разгледай прогресиите за по-високо дърпане, без да жертваш контролираното изпълнение.",
  "Explore higher-pulling progressions without sacrificing controlled execution.",
  "Sieh dir Progressionen für höheres Ziehen an, ohne die kontrollierte Ausführung aufzugeben."
 ],
 "step.transition": [
  "Прегледай описаните технически етапи на прехода над лоста.",
  "Review the documented technical stages of the transition over the bar.",
  "Sieh dir die beschriebenen technischen Phasen des Übergangs über die Stange an."
 ],
 "step.control": [
  "Използвай контролирани повторения и ясна, повторяема техника.",
  "Use controlled repetitions and clear, repeatable technique.",
  "Nutze kontrollierte Wiederholungen und eine klare, wiederholbare Technik."
 ],
 "step.tuck": [
  "Развивай подходяща Tuck Front Lever основа, без да прескачаш по-лесните прогресии.",
  "Develop an appropriate Tuck Front Lever foundation without skipping easier progressions.",
  "Entwickle eine passende Tuck-Front-Lever-Grundlage, ohne leichtere Progressionen zu überspringen."
 ],
 "step.straight": [
  "Работи върху контрол с изпънати ръце и избягвай загуба на подреждането.",
  "Work on straight-arm control while maintaining body alignment.",
  "Arbeite an der Kontrolle mit gestreckten Armen und bewahre die Körperausrichtung."
 ],
 "step.wall": [
  "Изгради контролирана стойка до подходяща стена.",
  "Build a controlled handstand at a suitable wall.",
  "Entwickle einen kontrollierten Handstand an einer geeigneten Wand."
 ],
 "step.shoulders": [
  "Развивай стабилна раменна опора чрез подходящи прогресии.",
  "Develop stable shoulder support through suitable progressions.",
  "Entwickle stabile Schulterstützkraft durch passende Progressionen."
 ],
 "step.alignment": [
  "Обърни внимание на подреждането на китки, рамене, таз и крака.",
  "Pay attention to wrist, shoulder, hip and leg alignment.",
  "Achte auf die Ausrichtung von Handgelenken, Schultern, Hüfte und Beinen."
 ],
 "step.balance": [
  "Използвай постепенна практика на баланса с контролирано излизане от позицията.",
  "Use gradual balance practice with a controlled exit from the position.",
  "Übe das Gleichgewicht schrittweise mit einem kontrollierten Verlassen der Position."
 ],
 "step.regularity": [
  "Избери реалистичен ритъм на тренировки и го увеличавай постепенно.",
  "Choose a realistic training routine and increase it gradually.",
  "Wähle einen realistischen Trainingsrhythmus und steigere ihn schrittweise."
 ],
 "step.mobility": [
  "Включи подходящите налични упражнения за мобилност и контрол.",
  "Include suitable existing mobility and control exercises.",
  "Ergänze passende vorhandene Beweglichkeits- und Kontrollübungen."
 ],
 "contact.title": [
  "Поискай насока от треньор",
  "Ask a coach for guidance",
  "Bitte einen Coach um Orientierung"
 ],
 "contact.open": [
  "Искам треньор да се свърже с мен",
  "I'd like a coach to contact me",
  "Ich möchte von einem Coach kontaktiert werden"
 ],
 "contact.notice": [
  "По твое желание FORME ще обработи контактите и седемте ти отговора в защитения регистър за заявката и евентуален отговор. При активирано известяване собственикът получава тези данни по имейл. Това не е абонамент за бюлетин или реклама. Уведомление quiz-contact-2.",
  "With your permission, FORME will process your contact details and seven answers in its private register to handle and possibly respond to your request. When notifications are enabled, the owner receives these details by email. This is not a newsletter or advertising subscription. Notice quiz-contact-2.",
  "Mit deiner Einwilligung verarbeitet FORME deine Kontaktdaten und sieben Antworten im geschützten Register zur Bearbeitung und möglichen Beantwortung deiner Anfrage. Bei aktivierten Benachrichtigungen erhält der Inhaber diese Angaben per E-Mail. Kein Newsletter- oder Werbeabonnement. Hinweis quiz-contact-2."
 ],
 "contact.name": [
  "Име — незадължително",
  "First Name — optional",
  "Vorname — optional"
 ],
 "contact.email": [
  "Имейл — незадължително",
  "Email Address — optional",
  "E-Mail-Adresse — optional"
 ],
 "contact.instagram": [
  "Instagram потребителско име — незадължително",
  "Instagram Username — optional",
  "Instagram-Benutzername — optional"
 ],
 "contact.method": [
  "Предпочитан контакт",
  "Preferred contact",
  "Bevorzugter Kontakt"
 ],
 "contact.adult": [
  "Потвърждавам, че съм навършил/а 18 години.",
  "I confirm that I am at least 18 years old.",
  "Ich bestätige, dass ich mindestens 18 Jahre alt bin."
 ],
 "contact.consent": [
  "Искам да се свържете с мен относно персонални насоки за калистеника.",
  "I would like to be contacted about personal calisthenics guidance.",
  "Ich möchte bezüglich persönlicher Calisthenics-Beratung kontaktiert werden."
 ],
 "contact.send": [
  "Изпрати контактите",
  "Submit Contact Details",
  "Kontaktdaten senden"
 ],
 "contact.sending": [
  "Изпращане…",
  "Sending…",
  "Wird gesendet…"
 ],
 "contact.sent": [
  "Заявката е записана в защитения регистър. Имейл известието до собственика е отделен канал и не е потвърждение за доставка.",
  "Your request is saved in the private register. The owner email notification is a separate channel and is not a delivery confirmation.",
  "Deine Anfrage ist im geschützten Register gespeichert. Die E-Mail-Benachrichtigung an den Inhaber ist ein separater Kanal und keine Zustellbestätigung."
 ],
 "contact.error": [
  "Заявката не е приета. Провери валиден Instagram или имейл, съгласието и 18+. Данните остават тук за повторен опит; можеш да пропуснеш и да видиш безплатния резултат.",
  "Request not accepted. Check a valid Instagram or email, contact permission and 18+. Your draft stays here for retry; you can skip to your free result.",
  "Anfrage nicht angenommen. Prüfe Instagram oder E-Mail, Kontakteinwilligung und 18+. Dein Entwurf bleibt für einen erneuten Versuch erhalten; du kannst zum kostenlosen Ergebnis springen."
 ],
 "contact.pending": [
  "Контактът с треньор предстои да бъде активиран. Резултатът и безплатните ресурси са достъпни сега.",
  "Coach contact is pending setup. Your result and free resources are available now.",
  "Der Coach-Kontakt wartet auf die Einrichtung. Ergebnis und kostenlose Ressourcen sind jetzt verfügbar."
 ],
 "privacy.title": [
  "Самооценка и заявки към треньор",
  "Assessment and coach requests",
  "Selbsteinschätzung und Coach-Anfragen"
 ],
 "privacy.local": [
  "Отговорите от теста остават в текущия раздел на браузъра. На устройството се пази само последният обобщен резултат, отделно от тренировъчния JSON архив. На споделено устройство го изчисти с бутона по-долу. Контактни данни не се пазят локално.",
  "Quiz answers stay in this browser tab. Only your last result summary is saved on the device, separately from workout JSON backups. Clear it below on a shared device. Contact details are not saved locally.",
  "Quiz-Antworten bleiben in diesem Browser-Tab. Nur die letzte Ergebnisübersicht wird auf dem Gerät gespeichert, getrennt von Trainings-JSON-Archiven. Lösche sie unten auf gemeinsam genutzten Geräten. Kontaktdaten werden nicht lokal gespeichert."
 ],
 "privacy.off": [
  "Онлайн заявки и измерване на Quiz в момента са изключени. Не изпращаме отговори или контактни данни. Calendly предстои да бъде настроен.",
  "Online requests and quiz measurement are currently disabled. We do not send answers or contact details. Calendly is pending setup.",
  "Online-Anfragen und Quiz-Messung sind derzeit deaktiviert. Antworten oder Kontaktdaten werden nicht gesendet. Calendly wartet auf die Einrichtung."
 ],
 "privacy.selected": [
  "Избрани настройки за бъдещи онлайн заявки. Изпращането в момента е изключено.",
  "Selected settings for future online requests. Submission is currently disabled.",
  "Gewählte Einstellungen für künftige Online-Anfragen. Die Übermittlung ist derzeit deaktiviert."
 ],
 "privacy.backups": [
  "D1 Free запазва възстановими състояния за 7 дни; приложното изтриване не ги премахва незабавно. Възстановяването изисква повторно прилагане на изтриванията. Копията в пощата и при имейл доставчика се управляват отделно.",
  "D1 Free retains recoverable states for 7 days; application deletion does not remove them immediately. Restoring requires reapplying deletions. Mailbox and email-provider copies are handled separately.",
  "D1 Free bewahrt wiederherstellbare Zustände 7 Tage auf; die Löschung in der App entfernt sie nicht sofort. Nach einer Wiederherstellung müssen Löschungen erneut angewendet werden. Postfach- und E-Mail-Anbieterkopien werden gesondert behandelt."
 ],
 "privacy.clear": [
  "Изчисти данните от Quiz на това устройство",
  "Clear quiz data on this device",
  "Quiz-Daten auf diesem Gerät löschen"
 ],
 "privacy.analytics": [
  "Разрешавам измерване на Quiz и, при активирани известия, уведомление до собственика за анонимно завършване — без контакти или сурови отговори. Мога да изключа това разрешение по всяко време.",
  "Allow Quiz measurement and, when notifications are enabled, an owner notification for anonymous completion — without contact details or raw answers. I can turn this permission off at any time.",
  "Quiz-Messung und bei aktivierten Benachrichtigungen eine Mitteilung an den Inhaber über anonyme Abschlüsse erlauben — ohne Kontaktdaten oder Rohantworten. Ich kann diese Einwilligung jederzeit ausschalten."
 ],
 "privacy.rights": [
  "Управление на изпратена заявка",
  "Manage a submitted request",
  "Gesendete Anfrage verwalten"
 ],
 "privacy.receipt": [
  "Код от разписката (не го споделяй)",
  "Receipt code (keep private)",
  "Belegcode (vertraulich halten)"
 ],
 "privacy.export": [
  "Изтегли данните по заявката",
  "Download request data",
  "Anfragedaten herunterladen"
 ],
 "privacy.delete": [
  "Изтрий заявката и оттегли контакта",
  "Delete request and withdraw contact",
  "Anfrage löschen und Kontakt widerrufen"
 ],
 "privacy.correct": [
  "Коригирай контактните данни",
  "Correct contact information",
  "Kontaktdaten berichtigen"
 ],
 "privacy.done": [
  "Операцията е потвърдена от сървъра.",
  "The server confirmed the operation.",
  "Der Server hat den Vorgang bestätigt."
 ],
 "privacy.deleteConfirm": [
  "Да се изтрие окончателно тази заявка и да се оттегли контактът?",
  "Permanently delete this request and withdraw contact?",
  "Diese Anfrage endgültig löschen und den Kontakt widerrufen?"
 ],
 "dashboard.title": [
  "Треньорско табло",
  "Coach dashboard",
  "Coach-Dashboard"
 ],
 "dashboard.locked": [
  "Само за оторизирания собственик. Впиши се с потвърден акаунт; сървърът проверява отделна администраторска роля.",
  "Authorized owner only. Sign in with a verified account; the server checks a separate administrator role.",
  "Nur für den autorisierten Eigentümer. Melde dich mit einem bestätigten Konto an; der Server prüft eine separate Administratorrolle."
 ],
 "dashboard.pending": [
  "Не е активирано: защитеният backend, ролята и политиката за съхранение предстоят. Няма показани примерни заявки или измислени показатели.",
  "Not enabled: the protected backend, role and retention policy are pending setup. No sample leads or invented metrics are displayed.",
  "Nicht aktiviert: Geschütztes Backend, Rolle und Aufbewahrungsregel warten auf Einrichtung. Es werden keine Beispielanfragen oder erfundenen Kennzahlen angezeigt."
 ],
 "dashboard.refresh": [
  "Провери достъпа / Обнови",
  "Check access / Refresh",
  "Zugriff prüfen / Aktualisieren"
 ],
 "dashboard.denied": [
  "Достъпът не е потвърден. Частните данни са изчистени от екрана.",
  "Access not confirmed. Private data has been cleared from this screen.",
  "Zugriff nicht bestätigt. Private Daten wurden aus dieser Ansicht entfernt."
 ],
 "dashboard.filters": [
  "Филтри",
  "Filters",
  "Filter"
 ],
 "dashboard.all": [
  "Всички",
  "All",
  "Alle"
 ],
 "dashboard.period": [
  "Период (UTC)",
  "Period (UTC)",
  "Zeitraum (UTC)"
 ],
 "dashboard.source": [
  "Източник",
  "Source",
  "Quelle"
 ],
 "dashboard.goal": [
  "Цел",
  "Goal",
  "Ziel"
 ],
 "dashboard.focus": [
  "Фокус",
  "Focus",
  "Schwerpunkt"
 ],
 "dashboard.interest": [
  "Интерес",
  "Interest",
  "Interesse"
 ],
 "dashboard.status": [
  "Статус",
  "Status",
  "Status"
 ],
 "dashboard.leads": [
  "Заявки",
  "Leads",
  "Anfragen"
 ],
 "dashboard.details": [
  "Виж заявката",
  "View request",
  "Anfrage ansehen"
 ],
 "dashboard.notes": [
  "Лични бележки на треньора",
  "Private coach notes",
  "Private Coach-Notizen"
 ],
 "dashboard.save": [
  "Запази",
  "Save",
  "Speichern"
 ],
 "dashboard.csv": [
  "CSV: текущата страница",
  "CSV: current page",
  "CSV: aktuelle Seite"
 ],
 "dashboard.next": [
  "Следваща страница",
  "Next page",
  "Nächste Seite"
 ],
 "dashboard.empty": [
  "Няма заявки за този филтър.",
  "No requests match these filters.",
  "Keine passenden Anfragen."
 ],
 "dashboard.manual": [
  "Ръчно потвърдена консултация",
  "Manually confirmed consultation",
  "Manuell bestätigtes Gespräch"
 ],
 "dashboard.consultation": [
  "Статус на консултацията",
  "Consultation status",
  "Gesprächsstatus"
 ],
 "dashboard.scope": [
  "Събитията обхващат само сесиите с разрешено измерване. Разпределенията по цел/трудност и филтрите за фокус/интерес/статус се отнасят само за доброволно изпратените заявки. Незавършен означава без завършване към края на периода, а не потвърдено напускане.",
  "Events cover measurement-enabled sessions only. Goal/struggle distributions and focus/interest/status filters apply only to voluntarily submitted leads. Unfinished means no completion by period end, not a confirmed abandonment.",
  "Ereignisse umfassen nur Sitzungen mit erlaubter Messung. Ziel-/Schwierigkeitsverteilungen sowie Schwerpunkt-/Interessen-/Statusfilter gelten nur für freiwillig gesendete Anfragen. Unvollständig bedeutet ohne Abschluss bis zum Periodenende, keinen bestätigten Abbruch."
 ],
 "status.new": [
  "Нова",
  "New",
  "Neu"
 ],
 "status.contacted": [
  "Потърсен",
  "Contacted",
  "Kontaktiert"
 ],
 "status.call_requested": [
  "Поискан разговор",
  "Call requested",
  "Gespräch angefragt"
 ],
 "status.call_scheduled": [
  "Насрочен разговор",
  "Call scheduled",
  "Gespräch vereinbart"
 ],
 "status.call_completed": [
  "Проведен разговор",
  "Call completed",
  "Gespräch geführt"
 ],
 "status.client": [
  "Клиент",
  "Client",
  "Kunde"
 ],
 "status.closed": [
  "Приключена",
  "Closed",
  "Geschlossen"
 ],
 "metric.impressions": [
  "Показвания на Quiz картата",
  "Quiz card impressions",
  "Quiz-Kartenaufrufe"
 ],
 "metric.starts": [
  "Започнати тестове",
  "Quiz starts",
  "Quiz-Starts"
 ],
 "metric.completions": [
  "Завършени тестове",
  "Quiz completions",
  "Quiz-Abschlüsse"
 ],
 "metric.completionRate": [
  "Завършване / започване",
  "Completion / start",
  "Abschluss / Start"
 ],
 "metric.dropoff": [
  "Незавършени по последен въпрос",
  "Unfinished by last question",
  "Unvollständig nach letzter Frage"
 ],
 "metric.resultViews": [
  "Прегледи на резултат",
  "Result views",
  "Ergebnisaufrufe"
 ],
 "metric.formOpens": [
  "Отворени формуляри",
  "Lead form opens",
  "Geöffnete Kontaktformulare"
 ],
 "metric.leads": [
  "Приети заявки",
  "Accepted leads",
  "Angenommene Anfragen"
 ],
 "metric.calClicks": [
  "Кликвания към Calendly",
  "Calendly clicks",
  "Calendly-Klicks"
 ],
 "metric.bookings": [
  "Потвърдени от Calendly резервации",
  "Calendly-verified bookings",
  "Von Calendly bestätigte Buchungen"
 ],
 "metric.cancellations": [
  "Потвърдени анулирания",
  "Verified cancellations",
  "Bestätigte Stornierungen"
 ],
 "metric.manual": [
  "Ръчно потвърдени разговори",
  "Manually confirmed calls",
  "Manuell bestätigte Gespräche"
 ],
 "metric.completedCalls": [
  "Проведени консултации",
  "Completed consultations",
  "Geführte Beratungen"
 ],
 "metric.clients": [
  "Отбелязани клиенти",
  "Leads marked client",
  "Als Kunde markierte Anfragen"
 ],
 "chart.funnel": [
  "Фуния",
  "Funnel",
  "Trichter"
 ],
 "chart.trend": [
  "Завършвания по дни (UTC)",
  "Completions by day (UTC)",
  "Abschlüsse nach Tagen (UTC)"
 ],
 "chart.goals": [
  "Цели в заявките",
  "Lead goals",
  "Ziele der Anfragen"
 ],
 "chart.struggles": [
  "Трудности в заявките",
  "Lead struggles",
  "Schwierigkeiten der Anfragen"
 ],
 "chart.sources": [
  "Източници на заявките",
  "Lead sources",
  "Quellen der Anfragen"
 ],
 "chart.conversion": [
  "Консултация → клиент",
  "Consultation → client",
  "Beratung → Kunde"
 ],
 "label.unavailable": [
  "Не е налично",
  "Not available",
  "Nicht verfügbar"
 ],
 "label.pending": [
  "Предстои настройка",
  "Pending setup",
  "Einrichtung ausstehend"
 ],
 "label.error": [
  "Операцията не е потвърдена. Опитай отново.",
  "Operation not confirmed. Try again.",
  "Vorgang nicht bestätigt. Versuche es erneut."
 ],
 "label.home": [
  "Начало",
  "Home",
  "Startseite"
 ],
 "label.account": [
  "Акаунт",
  "Account",
  "Konto"
 ],
 "rate.leadPerCompletion": [
  "Заявки / завършвания в измерваната кохорта",
  "Leads / completions in measured cohort",
  "Anfragen / Abschlüsse in gemessener Kohorte"
 ],
 "rate.verifiedBookingPerCompletion": [
  "Потвърдени резервации / завършвания в кохортата",
  "Verified bookings / cohort completions",
  "Bestätigte Buchungen / Kohortenabschlüsse"
 ],
 "rate.clientPerConsultation": [
  "Клиенти / проведени консултации",
  "Clients / completed consultations",
  "Kunden / geführte Beratungen"
 ],
 "consultation.none": [
  "Без потвърдена резервация",
  "No confirmed booking",
  "Keine bestätigte Buchung"
 ],
 "consultation.manual_confirmed": [
  "Ръчно потвърдено",
  "Manually confirmed",
  "Manuell bestätigt"
 ],
 "consultation.verified": [
  "Потвърдено от Calendly",
  "Calendly verified",
  "Von Calendly bestätigt"
 ],
 "consultation.canceled": [
  "Анулирано",
  "Canceled",
  "Storniert"
 ],
 "contact.invalidName": ["Името може да е до 60 знака, без HTML или контролни символи.", "Use up to 60 characters for the name, without HTML or control characters.", "Verwende höchstens 60 Zeichen für den Namen, ohne HTML oder Steuerzeichen."],
 "contact.invalidEmail": ["Въведи валиден имейл, например name@example.com, или остави полето празно при контакт чрез Instagram.", "Enter a valid email, such as name@example.com, or leave it empty when using Instagram.", "Gib eine gültige E-Mail-Adresse ein, z. B. name@example.com, oder lasse das Feld bei Instagram-Kontakt leer."],
 "contact.invalidInstagram": ["Въведи Instagram потребителско име до 30 знака, без линк, интервали или две последователни точки.", "Enter an Instagram username of up to 30 characters, without a link, spaces or consecutive dots.", "Gib einen Instagram-Benutzernamen mit höchstens 30 Zeichen ein, ohne Link, Leerzeichen oder aufeinanderfolgende Punkte."],
 "contact.channelRequired": ["Въведи имейл или Instagram потребителско име. Достатъчен е един канал.", "Enter an email address or Instagram username. One contact method is enough.", "Gib eine E-Mail-Adresse oder einen Instagram-Benutzernamen ein. Ein Kontaktweg genügt."],
 "contact.invalidMethod": ["Избери имейл или Instagram за предпочитан контакт.", "Choose email or Instagram as your preferred contact method.", "Wähle E-Mail oder Instagram als bevorzugten Kontaktweg."],
 "contact.permissionRequired": ["За изпращане потвърди, че искаш да се свържем с теб. Можеш да пропуснеш без съгласие.", "To submit, confirm that you would like to be contacted. You can skip without giving permission.", "Bestätige zum Absenden, dass du kontaktiert werden möchtest. Du kannst ohne Einwilligung überspringen."],
 "contact.adultRequired": ["За изпращане потвърди, че си навършил/а 18 години. Безплатният резултат остава достъпен.", "To submit, confirm that you are at least 18. Your free result remains available.", "Bestätige zum Absenden, dass du mindestens 18 Jahre alt bist. Dein kostenloses Ergebnis bleibt verfügbar."],
 "contact.checkFields": ["Провери отбелязаните полета. Можеш и да пропуснеш към безплатния резултат.", "Check the marked fields. You can also skip to your free result.", "Prüfe die markierten Felder. Du kannst auch zum kostenlosen Ergebnis springen."],
 "contact.unavailable": ["Изпращането към треньор още не е активирано. Бутонът е изключен за всички посетители, независимо от попълнените полета. Избери „Пропусни — покажи резултата ми“.", "Sending to a coach is not active yet. This button is disabled for all visitors, regardless of the fields entered. Choose “Skip — Show My Results”.", "Das Senden an einen Coach ist noch nicht aktiviert. Die Schaltfläche ist für alle Besucher unabhängig von den Eingaben deaktiviert. Wähle „Überspringen — Ergebnis anzeigen“."],
 "contact.serviceDisabled": ["Услугата не приема заявки в момента. Няма потвърждение за запис. Можеш да видиш безплатния резултат чрез „Пропусни“.", "The service is not accepting requests right now. Saving is not confirmed. You can use Skip to see your free result.", "Der Dienst nimmt derzeit keine Anfragen an. Die Speicherung ist nicht bestätigt. Über „Überspringen“ erhältst du dein kostenloses Ergebnis."],
 "contact.timeout": ["Изчакването изтече без потвърждение. Данните остават тук; опитай отново със същите данни или виж безплатния резултат.", "The request timed out without confirmation. Your draft stays here; retry with the same details or see your free result.", "Zeitüberschreitung ohne Bestätigung. Dein Entwurf bleibt hier; versuche es mit denselben Angaben erneut oder sieh dein kostenloses Ergebnis an."],
 "contact.rateLimited": ["Твърде много опити за кратко време. Изчакай и опитай отново. Безплатният резултат е достъпен чрез „Пропусни“.", "Too many attempts in a short time. Wait before retrying. Your free result is available through Skip.", "Zu viele Versuche in kurzer Zeit. Warte vor einem erneuten Versuch. Dein kostenloses Ergebnis ist über „Überspringen“ verfügbar."],
 "contact.refused": ["Сървърът отказа заявката. Няма потвърждение за запис; данните остават тук. Можеш да пропуснеш към безплатния резултат.", "The server refused the request. Saving is not confirmed; your draft stays here. You can skip to your free result.", "Der Server hat die Anfrage abgelehnt. Die Speicherung ist nicht bestätigt; dein Entwurf bleibt hier. Du kannst zum kostenlosen Ergebnis springen."],
 "contact.unconfirmed": ["Не получихме потвърждение за запис. Данните остават тук за повторен опит със същите данни. Можеш да пропуснеш към безплатния резултат.", "We did not receive confirmation that your request was saved. Your draft stays here for retry with the same details. You can skip to your free result.", "Wir haben keine Speicherbestätigung erhalten. Dein Entwurf bleibt für einen erneuten Versuch mit denselben Angaben hier. Du kannst zum kostenlosen Ergebnis springen."],
 "contact.acceptedBefore": [
  "Тази заявка вече е изпратена. Използвай запазената разписка за управление; за нова самооценка започни теста отново.",
  "This request has already been submitted. Use your saved receipt to manage it; retake the quiz for a new assessment.",
  "Diese Anfrage wurde bereits gesendet. Nutze deinen gespeicherten Beleg zur Verwaltung; starte das Quiz für eine neue Einschätzung erneut."
 ],
 "quiz.persistenceIssue": [
  "Браузърът отказва локално запазване. Тестът работи в този отворен изглед; опитът или резултатът може да не се възстановят след презареждане.",
  "Your browser refuses local saving. The quiz works in this open view; your attempt or result may not return after a reload.",
  "Dein Browser verweigert lokales Speichern. Das Quiz funktioniert in dieser offenen Ansicht; Versuch oder Ergebnis sind nach einem Neuladen eventuell nicht mehr verfügbar."
 ],
 "profile.foundation": [
  "Изграждане на основа",
  "Foundation Builder",
  "Grundlagen aufbauen"
 ],
 "reason.foundation": [
  "Отговорите насочват първо към стабилна основа в дърпането, кофичките и контрола на тялото.",
  "Your answers suggest first building a stable pulling, dipping and body-control foundation.",
  "Deine Antworten sprechen zunächst für eine stabile Grundlage in Zugkraft, Dips und Körperkontrolle."
 ],
 "profile.explosive": [
  "Експлозивна сила",
  "Explosive Strength",
  "Explosive Kraft"
 ],
 "reason.explosive": [
  "Заявената базова сила и трудността с експлозивността насочват към по-високо, контролирано дърпане.",
  "Your reported strength foundation and difficulty with explosiveness suggest higher, controlled pulling work.",
  "Deine angegebene Kraftgrundlage und Schwierigkeit mit Explosivität sprechen für höheres, kontrolliertes Ziehen."
 ],
 "profile.transition": [
  "Преход и техника",
  "Transition & Technique",
  "Übergang und Technik"
 ],
 "reason.transition": [
  "При заявената основа има смисъл да разгледаш прехода и повторяемата техника.",
  "Given your reported foundation, exploring the transition and repeatable technique is a useful next focus.",
  "Bei deiner angegebenen Grundlage sind der Übergang und eine wiederholbare Technik ein sinnvoller nächster Schwerpunkt."
 ],
 "profile.clean_strength": [
  "Контролирана сила за чисто възлизане",
  "Controlled Muscle-up Strength",
  "Kontrollierte Muscle-up-Kraft"
 ],
 "reason.clean_strength": [
  "За целта по-чиста техника разгледай контролираното дърпане и опора; тестът не потвърждава настоящата ти техника.",
  "For cleaner technique, focus on controlled pulling and support; the quiz does not verify your current technique.",
  "Für eine sauberere Technik konzentriere dich auf kontrolliertes Ziehen und Stützen; das Quiz bestätigt deine aktuelle Technik nicht."
 ],
 "profile.clean_height": [
  "Височина на дърпането",
  "Pulling Height",
  "Zughöhe"
 ],
 "reason.clean_height": [
  "Посочената трудност насочва към височината на дърпането и контрола преди прехода.",
  "Your reported difficulty points toward pulling height and control before the transition.",
  "Deine angegebene Schwierigkeit weist auf die Zughöhe und Kontrolle vor dem Übergang hin."
 ],
 "profile.clean_transition": [
  "Контрол на прехода",
  "Transition Control",
  "Kontrolle im Übergang"
 ],
 "reason.clean_transition": [
  "Насоката е за по-контролиран преход, без да се приема, че техниката е проверена.",
  "The focus is a more controlled transition, without assuming verified technique.",
  "Der Schwerpunkt liegt auf einem kontrollierteren Übergang, ohne eine bestätigte Technik anzunehmen."
 ],
 "profile.clean_consistency": [
  "Повторяема техника",
  "Technique Consistency",
  "Wiederholbare Technik"
 ],
 "reason.clean_consistency": [
  "Насоката е да направиш заявената техника по-ясна и повторяема.",
  "The focus is making your reported technique clearer and repeatable.",
  "Der Schwerpunkt liegt darauf, deine angegebene Technik klarer und wiederholbarer zu machen."
 ],
 "profile.tuck_foundation": [
  "Основа за Tuck Front Lever",
  "Tuck Front Lever Foundation",
  "Tuck-Front-Lever-Grundlage"
 ],
 "reason.tuck_foundation": [
  "Започни с подходяща основа за дърпане и компактно задържане.",
  "Start with an appropriate pulling and compact-hold foundation.",
  "Beginne mit einer passenden Grundlage für Zugkraft und die kompakte Halteposition."
 ],
 "profile.body_tension": [
  "Напрежение на тялото",
  "Body Tension",
  "Körperspannung"
 ],
 "reason.body_tension": [
  "Посочената трудност е контролът на тялото в компактната позиция.",
  "Your reported difficulty is body control in the compact position.",
  "Deine angegebene Schwierigkeit ist die Körperkontrolle in der kompakten Position."
 ],
 "profile.straight_control": [
  "Контрол с изпънати ръце",
  "Straight-Arm Control",
  "Kontrolle mit gestreckten Armen"
 ],
 "reason.straight_control": [
  "Фокусирай се върху контролирана раменна позиция и подходяща прогресия с изпънати ръце.",
  "Focus on controlled shoulder positioning and a suitable straight-arm progression.",
  "Konzentriere dich auf eine kontrollierte Schulterposition und eine passende Progression mit gestreckten Armen."
 ],
 "profile.lever_progression": [
  "Контролирани Lever прогресии",
  "Controlled Lever Progressions",
  "Kontrollierte Lever-Progressionen"
 ],
 "reason.lever_progression": [
  "Заявената основа позволява да разгледаш следващи прогресии, без автоматично прескачане на етапи.",
  "Your reported foundation suggests exploring progressions without automatically skipping stages.",
  "Deine angegebene Grundlage spricht dafür, Progressionen anzusehen, ohne Stufen automatisch zu überspringen."
 ],
 "profile.wall_foundation": [
  "Основа със стойка до стена",
  "Wall Handstand Foundation",
  "Grundlage an der Wand"
 ],
 "reason.wall_foundation": [
  "Изгради стабилна раменна опора и подреждане в подходяща стойка до стена.",
  "Build stable shoulder support and alignment in an appropriate wall handstand.",
  "Entwickle stabile Schulterstützkraft und Ausrichtung in einem passenden Wandhandstand."
 ],
 "profile.shoulder_control": [
  "Контрол на раменната опора",
  "Shoulder Control",
  "Schulterkontrolle"
 ],
 "reason.shoulder_control": [
  "Посочената трудност насочва към раменната опора и контролираното подреждане.",
  "Your reported difficulty points toward shoulder support and controlled alignment.",
  "Deine angegebene Schwierigkeit weist auf Schulterstützkraft und kontrollierte Ausrichtung hin."
 ],
 "profile.alignment": [
  "Подреждане на тялото",
  "Body Alignment",
  "Körperausrichtung"
 ],
 "reason.alignment": [
  "Фокусът е подреждането на тялото, а не само по-дългото задържане.",
  "The focus is body alignment, rather than hold duration alone.",
  "Der Schwerpunkt liegt auf der Körperausrichtung und nicht allein auf der Haltedauer."
 ],
 "profile.balance": [
  "Свободен баланс",
  "Freestanding Balance",
  "Freies Gleichgewicht"
 ],
 "reason.balance": [
  "Посочената опора до стена насочва към постепенен и контролиран баланс.",
  "Your reported wall support suggests gradual, controlled balance practice.",
  "Deine angegebene Wandstütze spricht für schrittweises, kontrolliertes Gleichgewichtstraining."
 ],
 "profile.general_strength": [
  "Обща калистенична сила",
  "General Calisthenics Strength",
  "Allgemeine Calisthenics-Kraft"
 ],
 "reason.general_strength": [
  "Използвай наличната си основа и оборудване за постепенно развитие на общата сила.",
  "Use your existing foundation and equipment to build general strength gradually.",
  "Nutze deine vorhandene Grundlage und Ausrüstung, um allgemeine Kraft schrittweise aufzubauen."
 ],
 "profile.regularity": [
  "Редовна основна практика",
  "Consistent Foundation Practice",
  "Regelmäßiges Grundlagentraining"
 ],
 "reason.regularity": [
  "Посочената честота и трудност насочват към устойчив, реалистичен тренировъчен ритъм.",
  "Your reported frequency and difficulty suggest a sustainable, realistic training routine.",
  "Deine angegebene Häufigkeit und Schwierigkeit sprechen für einen nachhaltigen, realistischen Trainingsrhythmus."
 ],
 "profile.mobility": [
  "Мобилност и контрол",
  "Mobility & Control",
  "Beweglichkeit und Kontrolle"
 ],
 "reason.mobility": [
  "Комбинирай основната сила с подходяща мобилност и контролирани движения.",
  "Combine foundation strength with suitable mobility and controlled movement.",
  "Verbinde grundlegende Kraft mit passender Beweglichkeit und kontrollierten Bewegungen."
 ],
 "contact.guidance": [
  "Искаш ли персонални насоки за калистеника?",
  "Want Personal Calisthenics Guidance?",
  "Möchtest du persönliche Calisthenics-Beratung?"
 ],
 "contact.intro": [
  "Оценката ти е готова! Ако искаш лична обратна връзка, можеш по желание да оставиш Instagram потребителско име или имейл.",
  "Your assessment is complete! If you’d like personal feedback, you can optionally leave your Instagram username or email address.",
  "Deine Einschätzung ist fertig! Wenn du persönliches Feedback möchtest, kannst du freiwillig deinen Instagram-Benutzernamen oder deine E-Mail-Adresse hinterlassen."
 ],
 "contact.emailChannel": [
  "Имейл",
  "Email",
  "E-Mail"
 ],
 "contact.channelHint": [
  "За заявка е нужен поне един валиден канал. При един попълнен канал той се избира автоматично; при два избери предпочитания.",
  "A request needs at least one valid channel. A single provided channel is selected automatically; with both, choose your preference.",
  "Eine Anfrage benötigt mindestens einen gültigen Kontaktweg. Ein einzelner Kontaktweg wird automatisch gewählt; bei beiden wähle deinen bevorzugten Weg."
 ],
 "contact.skip": [
  "Пропусни — покажи резултата ми",
  "Skip — Show My Results",
  "Überspringen — Ergebnis anzeigen"
 ],
 "privacy.contactDetails": [
  "Контактът е доброволен: Instagram или имейл, име по желание, изрично съгласие и 18+. Заявката и отговорите се пазят само при активиран защитен backend според показания срок. Когато известяването е включено, копие отива в служебната поща на собственика; корекцията или изтриването включва и операторска обработка на пощата и архивите. Износ, корекция и изтриване: с разписката по-долу или чрез посочения контакт за поверителност. Анонимно завършване се отчита само при включено измерване и отделно разрешение, без контакти и сурови отговори.",
  "Contact is optional: Instagram or email, optional name, explicit permission and 18+. Requests and answers are stored only with an enabled private backend for the displayed retention period. When notifications are enabled, a copy goes to the owner’s work mailbox; correction or deletion also requires operator handling of mailbox copies and backups. Export, correction and deletion: use your receipt below or the stated privacy contact. Anonymous completion is measured only with enabled measurement and separate permission, without contact details or raw answers.",
  "Kontakt ist freiwillig: Instagram oder E-Mail, optionaler Name, ausdrückliche Einwilligung und 18+. Anfragen und Antworten werden nur bei aktiviertem geschütztem Backend für die angezeigte Frist gespeichert. Bei Benachrichtigungen geht eine Kopie an das geschäftliche Postfach des Inhabers; Berichtigung oder Löschung umfasst auch die Bearbeitung von Postfachkopien und Backups durch den Betreiber. Export, Berichtigung und Löschung: mit dem Beleg unten oder über den angegebenen Datenschutzkontakt. Anonyme Abschlüsse werden nur bei aktivierter Messung und separater Einwilligung ohne Kontakte oder Rohantworten erfasst."
 ],
 "label.notProvided": [
  "Не е предоставено",
  "Not provided",
  "Nicht angegeben"
 ],
 "label.yes": [
  "Да",
  "Yes",
  "Ja"
 ],
 "label.no": [
  "Не",
  "No",
  "Nein"
 ],
 "dashboard.instagramProvided": [
  "Instagram предоставен",
  "Instagram Provided",
  "Instagram vorhanden"
 ],
 "dashboard.emailProvided": [
  "Имейл предоставен",
  "Email Provided",
  "E-Mail vorhanden"
 ],
 "dashboard.permission": [
  "Разрешение за контакт",
  "Contact Permission",
  "Kontakteinwilligung"
 ],
 "dashboard.notification": [
  "Имейл известие",
  "Notification Status",
  "Benachrichtigungsstatus"
 ],
 "dashboard.attemptTime": [
  "Последен опит",
  "Notification Attempt Time",
  "Letzter Sendeversuch"
 ],
 "dashboard.notificationNotice": [
  "Имейлът е допълнителен канал. „Прието от доставчика“ не означава доставено; регистърът остава основният източник.",
  "Email is an additional channel. “Accepted by provider” does not mean delivered; this register remains the primary record.",
  "E-Mail ist ein zusätzlicher Kanal. „Vom Anbieter angenommen“ bedeutet nicht zugestellt; dieses Register bleibt die maßgebliche Quelle."
 ],
 "notification.pending": [
  "Чака изпращане",
  "Pending",
  "Ausstehend"
 ],
 "notification.sent": [
  "Прието от доставчика",
  "Accepted by provider",
  "Vom Anbieter angenommen"
 ],
 "notification.retryable_failure": [
  "Временен отказ — ограничен повторен опит",
  "Temporary failure — bounded retry",
  "Vorübergehender Fehler — begrenzte Wiederholung"
 ],
 "notification.permanent_failure": [
  "Опитите са спрени — нужно е операторско действие",
  "Attempts stopped — operator action required",
  "Versuche gestoppt — Betreiberaktion erforderlich"
 ],
 "notification.disabled": [
  "Изпращането е изключено",
  "Sending is disabled",
  "Versand ist deaktiviert"
 ],
 "notification.deliveryUnknown": [
  "Доставката не е потвърдена",
  "Delivery not confirmed",
  "Zustellung nicht bestätigt"
 ],
 "delivery.delivered": [
  "Доставено до пощенския сървър",
  "Delivered to recipient mail server",
  "An Empfänger-Mailserver zugestellt"
 ],
 "delivery.deferred": [
  "Доставката се отлага от доставчика",
  "Delivery deferred by provider",
  "Zustellung vom Anbieter verzögert"
 ],
 "delivery.bounced": [
  "Върнато от пощенския сървър",
  "Bounced by recipient mail server",
  "Vom Empfänger-Mailserver zurückgewiesen"
 ],
 "delivery.failed": [
  "Доставката е неуспешна",
  "Delivery failed",
  "Zustellung fehlgeschlagen"
 ],
 "delivery.rejected": [
  "Отхвърлено от доставчика",
  "Rejected by provider",
  "Vom Anbieter abgelehnt"
 ],
 "delivery.complained": [
  "Получено оплакване за спам",
  "Recipient spam complaint",
  "Spam-Beschwerde des Empfängers"
 ],
 "dashboard.emailHealth": [
  "Състояние на имейл известията",
  "Email notification health",
  "Status der E-Mail-Benachrichtigungen"
 ],
 "dashboard.emailHealthScope": [
  "Контактни и анонимни известия за избрания период, всички източници и цели. Анонимните събития не са заявки за контакт.",
  "Lead and anonymous notifications for the selected period, across all sources and goals. Anonymous events are not leads.",
  "Kontakt- und anonyme Benachrichtigungen im gewählten Zeitraum, für alle Quellen und Ziele. Anonyme Ereignisse sind keine Kontaktanfragen."
 ],
 "notificationKind.lead": [
  "Контактна заявка",
  "Contact request",
  "Kontaktanfrage"
 ],
 "notificationKind.quiz_completed_anonymous": [
  "Анонимно завършване",
  "Anonymous completion",
  "Anonymer Abschluss"
 ]
};
const index={bg:0,en:1,de:2};
function get(key,language='bg',values={}){if(!Object.hasOwn(index,language)||!Object.hasOwn(ROWS,key))return null;let missing=false;const text=ROWS[key][index[language]].replace(/\{([A-Za-z]+)\}/g,(_,name)=>{if(!Object.hasOwn(values,name)){missing=true;return '';}return String(values[name]);});return missing?null:text;}
function branch(goal){return goal==='front_lever'?'lever':goal==='handstand'?'handstand':'pull';}
function kind(number,goal){return number===2?(goal==='front_lever'?'tuck':goal==='handstand'?'wall':'pullups'):(goal==='handstand'?'balance':goal==='front_lever'?'pullups':'dips');}
function bandLabel(type,value,language){const range=BANDS[type]?.[value];if(!range)return null;if(value===0&&type!=='pullups')return get(type==='tuck'?'option.never':type==='dips'?'option.no':'option.notYet',language);const label=range[1]===null?range[0]+'+':range[0]+'–'+range[1];return ['tuck','wall','balance'].includes(type)?get('option.seconds',language,{range:label}):label;}
function question(number,goal,language='bg'){
 if(!Number.isInteger(number)||number<1||number>7||!Object.hasOwn(index,language))return null;
 const field=FIELDS[number-1],type=(number===2||number===3)?kind(number,goal):null;
 let title=type?get('q.'+type,language):get('q.'+({goal:'goal',struggle:'struggle',frequency:'frequency',equipment:'equipment',nextStep:'next'}[field]),language);
 const values=number===1?GOALS:type?[0,1,2,3]:number===4?(STRUGGLES[goal]||[]):number===5?[0,1,2,3]:number===6?EQUIPMENT:NEXT;
 const options=values.map(value=>({value,label:type?bandLabel(type,value,language):get((number===1?'goal.':number===4?'struggle.':number===5?'frequency.':number===6?'equipment.':'next.')+value,language)}));
 return {number,field,title,multiple:number===6,kind:type,options};
}
root.FORME_QUIZ_DATA=Object.freeze({VERSION,GOALS,EQUIPMENT,NEXT,FIELDS,STRUGGLES,BANDS,PROFILE_STEPS,get,question,branch,kind,bandLabel,keys:Object.freeze(Object.keys(ROWS)),languages:Object.freeze(Object.keys(index))});
})(typeof window!=='undefined'?window:globalThis);
