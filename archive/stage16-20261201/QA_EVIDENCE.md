# Stage 16 — Chronological QA evidence register

**Source:** Operator-pasted AWS terminal outputs and code/command history in the SBI Reconciliation conversation (2026-12-01). **Evidence quality:** observed command output as reported by operator; not independently reproduced through GitHub CI or direct AWS terminal access in this archival operation.

## Actual baseline, no deployment
- Stage 16 combined main/staging schema baseline: `DATABASE_BASELINES_PASSED=2`, `DATABASE_BASELINES_REVIEW=0`, `STAGE16_SCHEMA_COMBINED_QA=PASS`.
- Historical R31/B12 QA reused without rerun, final post-release acceptance pending, live owner binding not integrated, tenant isolation not verified on main/staging, live RLS not configured, report grants blocked.
- Main and staging PostgreSQL financial data writes: **none** throughout this sequence.

## Candidate and disposable-only SQL
- **16.26R:** `DB_CONNECTOR_FUNCTION=True`, `DIRECT_DB_CONNECT=True`, `SQL_EXECUTE=True`, `SQL_EXECUTEMANY=True`, `OWNER_GATE=True`, `MASTER_ONLY_CHECK=True`; write risk requires route review; adapter not integrated.
- **16.28:** `STAGE16_28_STATIC_QA=PASS`, including disposable guard, 4 policies, 4 forced-RLS tables, 2 invoker views, no write policies and no prior report-role grant. Candidate at `/tmp/sbi_stage16_28_rls_candidate.sql`; **not executed** at this stage.
- **16.29S:** attempted isolated runtime, detailed evidence incomplete.
- **16.29T:** disposable PostgreSQL test: `RLS_MIGRATION=PASS`, `RLS_ENABLED=4 RLS_FORCED=4`, `STAGE16_29T_MIGRATION_QA=PASS`, `TEST_EXIT=0`.
- **16.30:** disposable synthetic owners: `TENANT_A_ISOLATION=PASS`, `OWNER_SPOOFING_DENIAL=PASS`, `TENANT_B_ISOLATION=PASS`, `UNKNOWN_OWNER_DENIAL=PASS`, `STAGE16_30=PASS`, `TEST_EXIT=0`.
- **16.31A–C:** started existing local `postgres:16-alpine` isolated disposable container, created `sbi_stage16_disposable_qa`, applied RLS migration, `FORCED_RLS_TABLES=4`, `RLS_POLICIES=4`. No live DB changes.
- **16.31D:** password-authenticated disposable PostgreSQL logins A/B: `PASSWORD_AUTH_OWNER_A=PASS`, `OWNER_A_RLS_ISOLATION=PASS`, `PASSWORD_AUTH_OWNER_B=PASS`, `OWNER_B_RLS_ISOLATION=PASS`; `TEST_EXIT=0`.
- **16.31E:** `OWNER_A_CROSS_ACCESS_DENIED=PASS`, `FINANCIAL_INSERT_DENIED=PASS`, `SESSION_OWNER_SPOOFING_DENIED=PASS`, `OWNER_B_CROSS_ACCESS_DENIED=PASS`, `UNKNOWN_OWNER_DENIED=PASS`, `TEST_EXIT=0`. Data writes were to **disposable synthetic QA fixture only**.
- **16.32:** Firebase-session/DB identity source checks 7/7 PASS; `ADAPTER_INTEGRATED=NO`.
- **16.33:** guarded owner-scoped read syntax `PASS`; functional runtime then pending.
- **16.34:** offline fake DB tests all PASS: valid owner, foreign-owner, wrong DB, RLS off, write privilege, DB owner mismatch and missing session. No actual signed Firebase cookie tested.
- **16.35:** candidate has psycopg, Flask, Firebase Admin, and disposable Postgres ready — all PASS.
- **16.36:** real disposable PG connection with **synthetic identity injection**: `ACTUAL_PG_ADAPTER_OWNER_A=PASS`, `ACTUAL_PG_ADAPTER_OWNER_B=PASS`, `CROSS_OWNER_UID_MISMATCH=PASS`; `TEST_EXIT=0`.
- **16.37:** signed-cookie middleware source preflight 7/7 PASS; no signed E2E.
- **16.38:** Flask route registration in isolated fake app: disabled-default, missing middleware and missing session DENIED; `TEST_EXIT=0`.
- **16.39:** Flask route + actual disposable PG, **synthetic UID injection**: A/B success, identity mismatch denial, DB owner mismatch denial, missing session denial, disabled route denial; `TEST_EXIT=0`.
- **16.40:** actual middleware registered offline; anonymous/forged header/query identity/unauthorized POST requests DENIED; `STAGE16_40=PASS_OFFLINE`.
- **16.41:** candidate source integration points found in AWS image (`Flask`, `install_sessions`, `register_blueprint`, invoice blueprint and personal browser gate).
- **16.42–43R:** source inspection/extraction into `/tmp/sbi-stage16-integration`; exact output not completely supplied.
- **16.44:** source patch generated `/tmp/sbi-stage16-integration/app_stage16.py`; session ordering/default-off and fail-closed connector checks PASS; live app unchanged.
- **16.45:** non-production connector syntax PASS; no real secrets provisioned.
- **16.46:** integrated image built and tagged `sbi-stage16-integrated:qa-v1`, short image ID `fadbc7dbf883`, after retry; no live app modification.
- **16.47:** integrated candidate smoke: Firebase middleware PASS; owner route disabled PASS; no unauthorized route exposure; anonymous owner access denied; `TEST_EXIT=0`.
- **16.48:** existing login/candidate Firebase project `meghraj-reconciliation` and session-cookie name align; PASS. (No credentials or UID persisted in this archive.)
- **16.49:** isolated default-disabled route test under explicit feature flag: middleware/route PASS; anonymous/forged-header/query denial PASS; `TEST_EXIT=0`.
- **16.50:** live Firebase metadata enumeration: **2 authorized nonadmin test accounts**, 0 disabled, 1 admin; `TWO_DISTINCT_FIREBASE_USERS=PASS`; no user changes. Actual login not tested.
- **16.51:** private two-account UID→role mapping prepared on AWS `/tmp/sbi-stage16-integration/firebase-owners-private.json`, file mode 0600; **not archived**; two verified distinct owners PASS.
- **16.52:** operator reports two real Firebase UID values (not disclosed) mapped to restricted role names in **disposable PG**: `TWO_REAL_FIREBASE_OWNER_MAPPINGS=PASS`, `ISOLATED_FIXTURE_OWNER_ALIGNMENT=PASS`; no actual live app changes.
- **16.53:** `TWO_REAL_OWNER_MAPPINGS=PASS`, `REAL_OWNER_A_RLS=PASS`, `REAL_OWNER_B_RLS=PASS`, `TEST_EXIT=0`, `STAGE16_53_DATABASE_OWNER_QA=PASS`. **TEST_METHOD=SIMULATED_ROLE_SESSION**, not real signed Firebase HTTPS session.


- **16.54 (first attempted real signed-session test, operator terminal report):** `REAL_OWNER_1_SESSION=REVIEW`, `ERROR_CLASS=InvalidSessionCookieError`, `TEST_EXIT=1`. Account 2 was not tested in this attempt; `FIREBASE_TO_PG_E2E=PENDING`. The failure concerns the **submitted session-cookie value or session validation**; it does not reverse Stage 16.53 disposable-role RLS PASS or prove database isolation failure. No secret value was recorded; no live application/database writes occurred. Diagnose actual session issuance and cookie handling before attempting owner binding again.


- **16.55 (administrator browser authentication):** User opened the existing HTTPS `/auth/me` route while signed in and received an authenticated identity JSON with `administrator=true`. **ADMIN_SESSION=PASS**. This is *not* one of the required two non-administrator test accounts; **TWO_NONADMIN_SESSIONS=PENDING**, **FIREBASE_TO_PG_E2E=PENDING**. Email and display name intentionally omitted from this archive.


- **16.56 (first non-administrator browser authentication):** Operator opened the existing HTTPS `/auth/me` endpoint while logged in as a non-administrator and received an authenticated JSON response with `administrator=false`. **NONADMIN_TEST_USER_1_SESSION=PASS**. No email or UID archived. **NONADMIN_TEST_USER_2_SESSION=PENDING_CONFIRMATION**; **TWO_DISTINCT_NONADMIN_FIREBASE_TO_PG_E2E=PENDING**. Browser session validation alone does not prove PostgreSQL RLS enforcement through the app.


- **16.56 (second non-administrator HTTPS browser session):** A second, distinct non-administrator account returned successful identity JSON from the existing `/auth/me` endpoint, with `administrator=false`; the first distinct non-admin account was previously verified. **TWO_DISTINCT_NONADMIN_BROWSER_SESSIONS=PASS**. The operator did not share signed cookies or UIDs and none were archived. **REAL_FIREBASE_TO_POSTGRES_E2E=PENDING** because the integrated owner-read route is still not live/connected to the isolated QA PG database. No application, DNS or database changes caused by this archive update.


- **16.57A (protected mapping preparation):** Operator terminal reported `TWO_OWNER_CONNECTOR_MAPPING=PASS`, `PROTECTED_BINDING_FILE=READY`, `ORIGINAL_MAPPING_PRESERVED=YES`, `ROLE_PASSWORD_FILES=NOT_PROVISIONED`. A protected local connector mapping was prepared for two restricted test owners. Private mapping data **not committed**.
- **16.57B (protected credentials):** Operator terminal reported `TWO_RESTRICTED_ROLE_PASSWORDS=PASS`, `PASSWORD_FILES_PERMISSION=0600`, `PASSWORDS_DISCLOSED=NONE`, `OLD_QA_ROLE_PASSWORDS=ROTATED`, `STAGE16_57B=PASS`. Password files are server-local only; **no credentials or UIDs stored in GitHub**. Real signed Firebase-to-PG E2E still pending. No live application or main/staging DB writes.


- **16.57C (restricted connector integration to disposable PostgreSQL):** Operator terminal reported `OWNER_1_RESTRICTED_CONNECTION=PASS`, `OWNER_1_RLS_READONLY=PASS`, `OWNER_2_RESTRICTED_CONNECTION=PASS`, `OWNER_2_RLS_READONLY=PASS`, `STAGE16_57C=PASS`, `TEST_EXIT=0`; verified password-authenticated connections, role-to-UID mapping, 4 RLS checks, lack of write privileges and one-owner rows within disposable PostgreSQL. **REAL_SIGNED_FIREBASE_TO_PG_E2E=PENDING** because these connections were invoked from isolated candidate code using mapped UIDs and not from a verified browser Firebase session through the Flask route. **MAIN_STAGING_DATABASE_WRITES=NONE, FINANCIAL_APPLY=LOCKED, PRODUCTION_RELEASE=BLOCKED**. No credentials or UIDs archived.


- **16.58 (isolated Firebase E2E readiness):** Operator terminal: `LIVE_APPLICATION_RUNNING=PASS`, `DISPOSABLE_POSTGRES_RUNNING=PASS`, `DISPOSABLE_PG_NETWORK=none`, `CANDIDATE_IMAGE=FOUND`, `LIVE_FIREBASE_CREDENTIAL_ENV=PRESENT`, `CANDIDATE_FIREBASE_CREDENTIAL_ENV=PRESENT`, `LIVE_MOUNT_COUNT=1`, `CURRENT_ISOLATED_NETWORK=NO_EXTERNAL_ACCESS`, `REAL_FIREBASE_E2E_NETWORK=REQUIRES_DESIGN`, `STAGE16_58_PREFLIGHT=COMPLETE`. Read-only inventory only: `CONTAINERS_MODIFIED=NONE`, `CADDY_CHANGED=NO`, `DNS_CHANGED=NO`, `DATABASE_WRITES=NONE`, `FINANCIAL_APPLY=LOCKED`; production remains blocked by prior release gate. **Credentials environment-key presence does not prove that mounted credential files can be read**, and `none` network means the candidate cannot reach Firebase services during real end-to-end authentication. No secret values were stored in GitHub.


- **16.59 / 16.59R / 16.59S / 16.59T (disposable Docker network remediation):** The new labeled internal Docker bridge network `sbi_stage16_qa_db_net` was created with `Internal=true` and initially zero members. Docker refused attachment while the disposable PostgreSQL container was on `network=none` (`container cannot be connected to multiple networks with one of the networks in private (none) mode`). Operator then reported `NONE_NETWORK_DISCONNECTED=PASS`, `INTERNAL_NETWORK_ATTACHED=PASS`, `POSTGRES_READY=PASS`, `STAGE16_59T=PASS`. Disposable container/database NOT deleted or recreated, no changes to live application, Caddy, DNS, main or staging database. **Post-change data/RLS preservation not yet reverified**; Firebase external reachability and signed-session E2E still pending. `FINANCIAL_APPLY=LOCKED`; `PRODUCTION_RELEASE=BLOCKED`.


- **16.59U (post-network-change integrity):** Operator terminal reported `DATABASE_AND_RLS_INTEGRITY=PASS`, `OWNER_A_ISOLATION=PASS`, `OWNER_B_ISOLATION=PASS`, `TEST_EXIT=0`, `STAGE16_59U=PASS`. This rechecks disposable database owner mappings and 4 forced-RLS tables after Docker network recovery under **simulated PostgreSQL role sessions**. `REAL_FIREBASE_E2E=PENDING`; no live application or main/staging database writes. `FINANCIAL_APPLY=LOCKED` and `PRODUCTION_RELEASE=BLOCKED`.


- **16.60A (isolated Firebase outbound network creation):** Operator terminal reported `DATABASE_NETWORK_PREFLIGHT=PASS`, `FIREBASE_EGRESS_NETWORK=READY`, `DATABASE_NETWORK=ISOLATED`, `STAGE16_60A=PASS`, `APPLICATION_CONTAINER_CREATED=NO`, `PUBLIC_PORTS_ADDED=NONE`, `EXISTING_CONTAINERS_MODIFIED=NONE`. **The second Docker network exists but no isolated application has been attached or started at this stage.** External Firebase authentication, isolated route integration, and signed session→PostgreSQL E2E still pending. `FINANCIAL_APPLY=LOCKED`, `PRODUCTION_RELEASE=BLOCKED`.


- **16.60B (network-only candidate container):** Operator-reported terminal output: `SAFETY_PREFLIGHT=PASS`, `ISOLATED_CANDIDATE_STARTED=PASS`, `QA_DATABASE_NETWORK=CONNECTED`, `FIREBASE_EGRESS_NETWORK=CONNECTED`, `READONLY_CONTAINER=PASS`, `PUBLIC_PORTS=NONE`, `STAGE16_60B=PASS`, `APPLICATION_SERVING=NO`, `FIREBASE_CREDENTIALS_MOUNTED=NO`, `REAL_FIREBASE_TO_PG_E2E=PENDING`. This is a **non-serving** candidate container with internal PG plus egress Docker networks; no signed-session E2E or live app modifications were performed. `FINANCIAL_APPLY=LOCKED`, `PRODUCTION_RELEASE=BLOCKED`.


- **16.60C (database DNS and TCP connectivity):** Operator terminal reported `DISPOSABLE_POSTGRES_DNS=PASS`, `DISPOSABLE_POSTGRES_TCP=PASS`, `EXISTING_CONNECTOR_LOCALHOST=CONFIRMED`, `NEW_CONNECTOR_HOST=sbi-stage16-31-disposable`, `STAGE16_60C=PASS`, `TEST_EXIT=0`, `CONNECTOR_CODE_CHANGED=NO`, `CONTAINERS_MODIFIED=NONE`, `LIVE_APPLICATION_CHANGED=NO`; this establishes TCP reachability from the non-serving isolated candidate network but not an authenticated database connection via its application route. **REAL_FIREBASE_TO_PG_E2E=PENDING**; no actual production changes.


- **16.60D (network-ready connector image):** Operator terminal reported `SOURCE_IMAGE_VERIFIED=PASS`, `NETWORK_CONNECTOR_PATCH=PASS`, `NEW_CANDIDATE_IMAGE=BUILT`, `NEW_IMAGE_CONNECTOR=PASS`, `ORIGINAL_IMAGE_UNCHANGED=PASS`, `STAGE16_60D=PASS`, `RUNNING_CONTAINERS_CHANGED=NO`, `PUBLIC_PORTS_ADDED=NONE`, `LIVE_APPLICATION_CHANGED=NO`. AWS-local image tag: `sbi-stage16-integrated:qa-pg-net-v1`, based on `sbi-stage16-integrated:qa-v1`; candidate connector now uses host `sbi-stage16-31-disposable` rather than `127.0.0.1`. This is an **operator-reported image build and static source check**, not a GitHub-built image or deployed route. Actual restricted PG connector test from new image and signed Firebase E2E remain **PENDING**. No financial or production unlock.


- **16.60E (restricted PG connection through new network image):** Operator output: `OWNER_1_DATABASE_CONNECTION=PASS`, `OWNER_1_RLS_ISOLATION=PASS`, `OWNER_1_WRITE_ACCESS=DENIED`, `OWNER_2_DATABASE_CONNECTION=PASS`, `OWNER_2_RLS_ISOLATION=PASS`, `OWNER_2_WRITE_ACCESS=DENIED`, `STAGE16_60E=PASS`, `TEST_EXIT=0`. Verified password-authenticated restricted PG access from ephemeral network-ready image to disposable PostgreSQL, with four RLS tables and denied financial writes for each role. **No actual signed Firebase cookie or Flask route request was used**; `REAL_SIGNED_FIREBASE_TO_PG_E2E=PENDING`. Live app and main/staging database unchanged; `FINANCIAL_APPLY=LOCKED`; `PRODUCTION_RELEASE=BLOCKED`.


- **16.60F (isolated application runtime check):** Operator terminal reported `ISOLATED_APPLICATION_STARTED=PASS`, followed by `STAGE16_60F=REVIEW`, `ERROR_CLASS=RuntimeError`, `ERROR_DETAIL=ROUTE_RUNTIME_CHECK_FAILED`. This means at least one HTTP route assertion, or runtime startup, failed in the isolated application; **the exact HTTP codes and error reason were not shown**. The container may remain present/running and must be inspected without restart or deletion. `REAL_FIREBASE_SIGNED_SESSION_E2E=PENDING`, `FIREBASE_ADMIN_CREDENTIALS=NOT_PROVISIONED`, `PREVIOUS_QA_CONTAINERS=UNCHANGED`, `LIVE_APPLICATION_CHANGED=NO`, `MAIN_STAGING_DATABASE_WRITES=NONE`, `FINANCIAL_APPLY=LOCKED`, `PRODUCTION_RELEASE=BLOCKED`. Route QA **NOT PASSED**; preserve 16.60E and earlier PASS evidence.


- **16.60F-R1 (isolated application runtime diagnosis):** Operator terminal reports isolated container `sbi-stage16-60f-app` RUNNING=true, EXIT_CODE=0, RESTARTING=false; `/auth/csrf` HTTP 200, anonymous `/auth/me` HTTP 401, anonymous `/api/stage16/owner-invoices` HTTP 401; no exception classes found in last server logs. These three actual route responses match the assertions attempted in 16.60F. The initial `ROUTE_RUNTIME_CHECK_FAILED` in 16.60F remains unexplained (possible startup timing, not established). The R1 diagnostic passed read-only route expectations **at the later check**, but no authenticated signed Firebase→PG E2E yet. `CONTAINERS_MODIFIED=NONE`, previous QA preserved; financial apply and production release remain blocked.


- **16.60G (Firebase Admin credential preflight):** Operator output: `FIREBASE_PROJECT=meghraj-reconciliation`, `CREDENTIAL_ENV=SET`, `CREDENTIAL_FILE=NOT_ACCESSIBLE`, `STAGE16_60G=REVIEW`, `ERROR_CLASS=RuntimeError`, `TEST_EXIT=1`; `FIREBASE_CREDENTIALS_DISCLOSED=NONE`, `FIREBASE_USERS_MODIFIED=NO`, `LIVE_APPLICATION_CHANGED=NO`, `DATABASE_WRITES=NONE`. Firebase Admin API was **not reached** because the isolated app's referenced credential file was missing or unreadable. Preserve the existing QA container and perform read-only mount/identity diagnostics before changing credentials. `REAL_SIGNED_FIREBASE_TO_PG_E2E=PENDING`; `FINANCIAL_APPLY=LOCKED`, `PRODUCTION_RELEASE=BLOCKED`.


- **16.60G-R1 (credential mount accessibility):** Operator read-only diagnostic of live vs isolated containers found both `RUNNING=True`, `RUNTIME_UID=10001`, `CREDENTIAL_ENV_SET=True`, `MOUNT_COUNT=1`. Live login container had `CREDENTIAL_FILE_EXISTS=True`, `CREDENTIAL_FILE_READABLE=True`. Isolated QA app had `CREDENTIAL_FILE_EXISTS=False`, `CREDENTIAL_FILE_READABLE=False`. The QA mount is currently only the owner-binding secret directory, not the Firebase Admin credential path. **Diagnosis:** candidate's env points to a credential path unavailable inside its filesystem; no credential values/paths were disclosed or copied. `CONTAINERS_MODIFIED=NONE`, `LIVE_APPLICATION_CHANGED=NO`; signed Firebase session→PG E2E pending. Preserve current QA container and existing evidence. `FINANCIAL_APPLY=LOCKED`; `PRODUCTION_RELEASE=BLOCKED`.

## Remaining release gates
1. Actual production-candidate integration review (current GitHub archive is not deployed).
2. Two real signed Firebase sessions routed through actual HTTPS app and restricted per-user PG logins: **PENDING**.
3. Approved final schema migration, backup/restore/rollback, RLS grants and real post-release integrity acceptance: **PENDING**.

**Persistent restrictions:** `FINANCIAL_APPLY=LOCKED`; `PRODUCTION_RELEASE=BLOCKED`; `REPORT_GRANTS=BLOCKED`. The PASS results above do not override these locks.
