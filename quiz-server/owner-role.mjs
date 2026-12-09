/* Operator-only. Dry run by default. Never bundle into the public shell.
   Install firebase-admin in an operator environment, use ADC, preserve ALL other claims.
   Revoke the D1 grant FIRST before removing a claim; see QUIZ-SETUP.md. */
const args=process.argv.slice(2),apply=args.includes('--apply'),revoke=args.includes('--revoke'),uid=process.env.FORME_QUIZ_OWNER_UID,until=Number(process.env.FORME_QUIZ_OWNER_UNTIL);
if(!uid||uid.length>128||/[\x00-\x1f]/.test(uid)||!Number.isInteger(until)||until<=Date.now()/1000)throw Error('Set the verified owner UID and a future role expiry in the operator environment.');
if(!apply){process.stdout.write('Dry run only. Existing claims will be preserved. Requires the matching private D1 grant.\n');process.exit(0);}
const {initializeApp,applicationDefault}=await import('firebase-admin/app'),{getAuth}=await import('firebase-admin/auth');
const app=initializeApp({credential:applicationDefault(),projectId:'forme-fitness-83c13'}),auth=getAuth(app),user=await auth.getUser(uid);if(!user.emailVerified||user.disabled)throw Error('Owner must be verified and active.');const claims={...user.customClaims};if(revoke)delete claims.formeQuizAdmin;else claims.formeQuizAdmin={schema:1,validUntil:until};await auth.setCustomUserClaims(uid,claims);process.stdout.write('Quiz claim updated; unrelated claims preserved. Re-authenticate in the app.\n');
