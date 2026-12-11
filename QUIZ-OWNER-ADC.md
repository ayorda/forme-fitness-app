# FORME Quiz — официален owner достъп чрез ADC

11.12.2026 · **Подготовка; owner роля и D1 grant още не са приложени.**

Проверената Codex конфигурация няма готова GCP outbound identity/manifest, ADC файл, `gcloud` в PATH или Firebase Admin SDK, достъпен от проекта. Наличните връзки са Cloudflare и Resend. Средата позволява защитени файлове; за директен ADC в нея е нужна отделно конфигурирана официална Google идентичност. Не се иска Service Account JSON, refresh token, API key или парола в чата.

## Препоръчан метод: Cloud Shell + service account impersonation

Официалната Firebase документация предупреждава, че обикновените user ADC от стандартния gcloud OAuth client не се приемат за Firebase Authentication. Официалният keyless вариант по-долу използва **ADC с impersonation на вече разрешен service account**; Google поддържа такъв ADC за Node.js. Не се изтегля service-account private key.

1. Отвори [официалния Google Cloud Shell за проекта](https://shell.cloud.google.com/?project=forme-fitness-83c13). Влез с Google акаунта, който действително има административен достъп до този Firebase проект. Не променяй Firebase sign-in providers и не активирай billing.
2. Създай отделна частна папка за тази операция, за да запазиш останалите gcloud настройки:

```bash
FORME_OPERATOR_DIR="$(mktemp -d -t forme-quiz-owner.XXXXXX)"
chmod 700 "$FORME_OPERATOR_DIR"
mkdir -m 700 "$FORME_OPERATOR_DIR/gcloud"
export CLOUDSDK_CONFIG="$FORME_OPERATOR_DIR/gcloud"
gcloud auth login
gcloud config set project forme-fitness-83c13
```

Завърши входа само в официалния Google прозорец/Cloud Shell. Не публикувай authorization code или credential файл.

3. В **Google Cloud Console → IAM & Admin → Service Accounts** избери съществуваща одобрена служебна идентичност. За нужните Auth операции тя трябва да има `roles/firebaseauth.admin` в `forme-fitness-83c13`, а твоят Google оператор — `roles/iam.serviceAccountTokenCreator` върху тази идентичност. IAM Credentials API трябва да е достъпен. Това са предпоставки, не права, които Codex е предоставил. Ако липсват, проектният администратор трябва да ги прегледа; спри, вместо да добавяш Owner/Editor или да генерираш ключ за обход.
4. Въведи адреса на тази служебна идентичност в терминала и извърши официалния ADC вход:

```bash
read -r -p 'Approved service account email: ' FORME_ADMIN_SA
gcloud auth application-default login --impersonate-service-account="$FORME_ADMIN_SA"
export GOOGLE_APPLICATION_CREDENTIALS="$CLOUDSDK_CONFIG/application_default_credentials.json"
```

Този файл съдържа чувствителна OAuth конфигурация/refresh credential и остава само в частната Cloud Shell папка. Не го показвай с `cat`, не го комитвай и не го изпращай тук. При IAM/API отказ не продължавай до owner ролята; поправят се действителните проектни права, без платен upgrade.

5. Подготви официалния Admin SDK и вече прегледания helper извън repository checkout:

```bash
git clone --branch main --single-branch https://github.com/ayorda/forme-fitness-app.git "$FORME_OPERATOR_DIR/source"
npm install --prefix "$FORME_OPERATOR_DIR" firebase-admin --ignore-scripts --no-audit --no-fund
cp "$FORME_OPERATOR_DIR/source/quiz-server/owner-role.mjs" "$FORME_OPERATOR_DIR/owner-role.mjs"
cd "$FORME_OPERATOR_DIR"
read -r -p 'Your already supplied, console-verified owner UID: ' FORME_QUIZ_OWNER_UID
export FORME_QUIZ_OWNER_UID
read -r -p 'Temporary role expiry within 24h, UTC ISO YYYY-MM-DDTHH:MM:SSZ: ' FORME_QUIZ_OWNER_EXPIRY_ISO
export FORME_QUIZ_OWNER_EXPIRY_ISO
```

Въведи вече предоставения UID само в твоя терминал; не е нужен повторно в чата. Срокът се избира изрично от собственика, не е безсрочен и не се прилага от този документ автоматично.

6. Следващият wrapper първо проверява точния UID, очаквания verified email и активен акаунт. Само след успех извиква съществуващия helper, после проверява резултата и запазването на другите claims. Не извежда SDK credentials, ID/refresh токен или суров error response:

```bash
node --input-type=module <<'JS'
import {initializeApp, applicationDefault} from 'firebase-admin/app';
import {getAuth} from 'firebase-admin/auth';
import {spawnSync} from 'node:child_process';
try {
  const uid=process.env.FORME_QUIZ_OWNER_UID;
  const expiry=process.env.FORME_QUIZ_OWNER_EXPIRY_ISO;
  const until=Math.floor(Date.parse(expiry)/1000), now=Math.floor(Date.now()/1000);
  if(!uid || uid.length>128 || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(expiry||'') || !Number.isInteger(until) || until<=now || until-now>86400) throw Error('input');
  const auth=getAuth(initializeApp({credential:applicationDefault(),projectId:'forme-fitness-83c13'}));
  const before=await auth.getUser(uid);
  if(before.uid!==uid || before.disabled || !before.emailVerified || before.email?.toLowerCase()!=='yordanovangel@web.de') throw Error('identity');
  process.env.FORME_QUIZ_OWNER_UNTIL=String(until);
  const child=spawnSync(process.execPath,['./owner-role.mjs','--apply'],{env:process.env,encoding:'utf8',stdio:'pipe'});
  if(child.status!==0) throw Error('helper');
  const after=await auth.getUser(uid);
  const other=claims=>Object.fromEntries(Object.entries(claims||{}).filter(([k])=>k!=='formeQuizAdmin').sort(([a],[b])=>a.localeCompare(b)));
  if(after.disabled || !after.emailVerified || after.email?.toLowerCase()!=='yordanovangel@web.de' || after.customClaims?.formeQuizAdmin?.schema!==1 || after.customClaims.formeQuizAdmin.validUntil!==until || JSON.stringify(other(before.customClaims))!==JSON.stringify(other(after.customClaims))) throw Error('verification');
  console.log(JSON.stringify({uidVerified:true,emailVerified:true,active:true,quizClaimVerified:true,otherClaimsPreserved:true,roleExpiresAt:new Date(until*1000).toISOString()},null,2));
} catch {
  console.error('Owner setup not confirmed. Check UID, expiry, project, ADC and IAM in your private console. No credential details printed.');
  process.exitCode=1;
}
JS
```

Ако има отказ, **спри**; не продължавай със самостоятелен `--apply`, не махай проверките и не поставяй суровите credential/error logs в чата. За успешен резултат може да споделиш само горните boolean полета и `roleExpiresAt`.

7. След потвърдена проверка остава съответният **private D1 grant** за същия UID/срок, със свеж `min_iat`, и реален тест за разрешен/отказан owner достъп. Grant не е създаден от тази задача. Обнови входа във FORME след него; приложението трябва да получи нов подписан ID token. Не включвай публичен contact/email само от наличието на claim.
8. Окончателното backup/mailbox/vault приемане и [политиката](./QUIZ-PRIVACY-REVIEW.md) остават отделни условия. След края на разрешената операция управлявай/отмени само създадения за нея ADC чрез официалния `gcloud auth application-default revoke`, когато решиш, че повече не е нужен. Не изтривай несвързани credentials.

## Източници, прочетени 11.12.2026

- [Firebase Admin setup — gcloud end-user credential caveat](https://firebase.google.com/docs/admin/setup#testing_with_gcloud_end_user_credentials), HTTP200.
- [Google Cloud — ADC с service account impersonation и поддържани езици](https://cloud.google.com/docs/authentication/set-up-adc-local-dev-environment#sa-impersonation), HTTP200.
- [gcloud application-default login](https://cloud.google.com/sdk/gcloud/reference/auth/application-default/login), HTTP200.

Инструкциите са подготвени, а wrapper синтаксисът е проверен. Не са извършени Cloud Shell вход, Firebase Admin `getUser` или реално предоставяне на роля от Codex.
