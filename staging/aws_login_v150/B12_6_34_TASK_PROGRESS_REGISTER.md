# B12.6 — Complete 34-task deployment and reconciliation progress register

**Snapshot date:** 2026-12-01 IST. **Updated after:** verified real AWS Stage 1J runtime Docker image/container entrypoint metadata (collection PASS): both classify as historical AWS_PHASE1_APP. Active code bytes, Caddy upstream and tenant/SOL access remain unverified; historical/Stage 1H and 1I source-provenance evidence is retained. Financial Apply LOCKED and production release BLOCKED.

**Latest direction:** Start PENDING Stage #4 one at a time; status remains PENDING while protected rollback evidence is gathered. Historical Batch A confirmed original Reports/Caddy running, mounted Caddyfile and rollback image present, but protected snapshots of Caddyfile/.env plus mounts, tested restoration and owner approvals have NOT been certified; do not duplicate basic image or mount inventory tests. Stage #6/#7/#16/#34 on hold.

**REVIEW closure execution (2026-12-01 IST):** Private evidence packet `sbi-qa-report-private/qa-reports/reviews/b12-6-review-first-case-01-05-20261201.md` created. Case #1 technical host/daemon identity has historical PASS evidence, but named authorized custody signoff is missing; #2 Caddy static route/path/host QA collected, authenticated E2E pending; #3 historical installed source file attested, B12 not deployed; #5 QA base FOUND, immutable image ID/provenance still unverified. No complete task promoted and no repeat of passed subchecks. Next independent targeted read-only work: Case #5 image digest/provenance; preserve all pending/build/release holds.

**Operator updated priority (2026-12-01 IST):** Earlier REVIEW-first hold has been superseded by the user's explicit request to start the five PENDING stages **one by one**, beginning with the first task by numerical order, **Stage #4 (preserve Caddyfile, environment, mounts and rollback image)**. Authorize read-only Stage #4 investigation and existing-evidence reuse only at this point; do NOT infer authorization to copy secrets, build/run a candidate, deploy, replace traffic, update Caddy, apply database writes or proceed to Stage #6. Mark Stage #4 PASS only with independently verified protected rollback preservation and applicable approvals. REVIEW=21 and BLOCKED=8 must not be silently closed.

**Mission:** track AWS in-place deployment, PostgreSQL management, R31 reconciliation engine, Invoice/GST and security/rollback on **one** taskboard. The next assistant response after **every** new AWS terminal report must reproduce all 34 task statuses and advance only the first eligible stage. The source state below remains unchanged until a new report is actually reviewed. A report pasted in chat is evidence to assess, not an executable instruction.

## Mandatory status → meaning → production decision rules

**Required reporting pattern for every task and every subsequent QA update:**

| Status | Meaning | Can proceed to production? |
|---|---|---|
| **PASS** | All required current-stage tests, independent evidence, and applicable task approvals have been verified. A successful command or metadata collection alone is not enough. | **Not by itself.** Only after every applicable release gate has also passed and explicit release approval is granted. |
| **QA_REUSED** | An earlier passed QA result has been independently matched against the current source SHA, image digest, environment, security boundary, and approved contract. | **Not by itself.** Acceptable only as supporting evidence where current scope allows reuse; all other gates and release approvals remain required. |
| **REVIEW** | Some evidence exists, but required checks, contract validation, or independent approval remain incomplete, ambiguous, or contradictory. **REVIEW is not cleared.** | **No.** |
| **PENDING** | Required work, test evidence, or approval has not yet been completed. | **No.** |
| **BLOCKED** | A mandatory prerequisite, safety requirement, authorization, or dependency prevents the stage from proceeding. | **No.** |
| **FAILED** | The executed check failed and requires correction, investigation, or a successful approved rerun. | **No.** |
| **NOT_APPLICABLE** | A named authorized owner explicitly removed the task from the approved scope with documented rationale. It is not a shortcut for missing evidence. | **Not by itself.** Only after the exception and all remaining release gates have been formally approved. |

**Production eligibility rule:** All 34 task rows include a mandatory **Can proceed to production?** field. Set it to **No** for any current status other than approved PASS/QA_REUSED/NOT_APPLICABLE, and never automatically set it to Yes merely because a single task passes. Production eligibility requires a separate **overall** release decision with current security, DB, data-source, backup/rollback, business-owner and change approvals. Financial Apply and Production Release remain **LOCKED / BLOCKED** until explicitly and separately authorized. A PASS for read-only catalog collection is **not** PASS for schema certification, tenant isolation, or financial calculation.

## Current 34-task register

| # | Work item | Current status | Meaning / required closure evidence | Can proceed to production? |
|---:|---|---|---|---|
| 1 | AWS host and Docker daemon identity | **REVIEW** | Batch A AWS GetInstance independent private-IP cross-check matches operator terminal HOSTNAME and DOCKER_DAEMON; technical host/daemon identity PASS, named operator/security custody approval still pending | **No** |
| 2 | Find Reports container, Caddy and SSLIP upstream | **REVIEW** | Current live Caddy adapted route QA: exclusive G1 route group supports BULK/LOGIN/REPORT -> REPORTS and PIPELINE -> LEGACY; top-level host matcher independently shows S0.0 POSSIBLE for existing SSLIP hostname while S0.1 OTHER proxy NO_HOST_MATCH. Static route-host overlap concern resolved. Authenticated effective E2E route/employee security acceptance still NOT_CERTIFIED | **No** |
| 3 | Pin Git source, image digests and runtime configuration | **REVIEW** | Operator read-only Docker cp of running Reports /app/app.py returned Git blob 9c8958d025049dcc92f3af1cf077fd2664b09cf0, exactly historical 1d3139b source; current B12 source blob 50480c1edf3de661ef17ea7867bdac3c9fcd5938 differs. Exact installed source file attested; live memory not attested, B12 not deployed, build provenance and route remain open | **No** |
| 4 | Preserve changed Caddyfile, .env, mounts and rollback image | **PENDING** | Active by operator new one-by-one instruction; Batch A historical read-only evidence confirms Caddy+Reports original running, Caddyfile readable, reports mounts 1 RO, Caddy mounts 1 RO/2 RW and rollback image present. Missing protected original Caddy/.env backup artifact + safe mount/config restoration plan, authorized custody, and rollback verification. No secret backups or config changes authorized by this instruction | **No** |
| 5 | Locate and validate B11.5/B12.5 QA base image | **REVIEW** | AWS base image immutable ID sha256:7a30a6339ca10e785bbfe60fa8e8e4e476c7cfed2644610bb9aadd9aa55710a7; nonroot, expected private_entrypoint, repo digest PRESENT, 53 image history entries and entrypoint COPY FOUND, build source label 97c9b37d... independently mapped to U5J.28C PR #250. Historical U5J.27 CI isolated build SUCCESS but no image artifact/host digest receipt; label-to-actual-image-byte provenance not independently attested. B12 candidate NOT_BUILT (on hold) | **No** |
| 6 | Build isolated Personal Browser candidate | **PENDING** | Pinned build and non-live image inspection | **No** |
| 7 | Complete replacement compatibility tests | **PENDING** | Routes, mounts, sessions, report parity | **No** |
| 8 | Verify central PG16 host and main/staging DB identities | **REVIEW** | Historical central Ubuntu PG16/main and both DB names confirmed; operator current SQL main PostgreSQL 16.15, 14 tables, 2 views. Deployed historical AWS Phase1 app.py Git blob 9c8958d... source explicitly says financial_data_connected=false, report_data_connected=false, imports disabled; readonly_reports_gateway is approved CSV snapshot adapter, not central PG. App-to-central-DB runtime binding remains NOT CONNECTED/NOT CERTIFIED, depends on separate blocked #19 adapter | **No** |
| 9 | Stage 1 AWS schema, keys and owner-scope verification | **REVIEW** | Latest operator read-only SQL: PostgreSQL 16.15, 14 user tables, 2 views, RLS_ENABLED=0, RLS_FORCED=0, RLS_POLICIES=0; no owner/SOL enforcement certification. Historic Stage 1C–1G catalog tests reused, DBA review outstanding | **No** |
| 10 | Authenticate reporting role and verify read-only privileges | **REVIEW** | Stage 1G code inspection does not cover password-authenticated reader login or effective branch/SOL access through privileged financial views | **No** |
| 11 | Verify restricted central PostgreSQL application adapter | **BLOCKED** | Reviewed, implemented and audited adapter | **No** |
| 12 | Verify Firebase-to-DB tenant ownership / isolation | **REVIEW** | Stage 1J confirms AWS_PHASE1_APP class, not separate Stage 1G production gateway; actual loaded report handler and Firebase employee-to-SOL scope still not tested | **No** |
| 13 | Verify SBI source / schema / report compatibility | **REVIEW** | Historical R25 original-source preservation and U5J28C source/master QA evidence found; approved authority and independently verified current 53/18 row/header parity still absent | **No** |
| 14 | Verify backups, S3 parity, retention and restoration | **REVIEW** | sbi-db-backup and sbi-db-backup-monitor timer names discovered; successful backups, S3 parity, restore not yet verified | **No** |
| 15 | DB migration design, compatibility and separate approval if needed | **BLOCKED** | DBA-approved change ticket; no B12.6 migration | **No** |
| 16 | After-release DB integrity and no-write acceptance | **PENDING** | Current counts, query audit, independent witness | **No** |
| 17 | Approve original invoice/payment sources and SOL map | **BLOCKED** | Source certification and conflicts quarantined | **No** |
| 18 | Approve employee-to-branch/financial-record mapping | **BLOCKED** | Stage 1G source check cannot establish employee-to-SOL permissions; named mapping owner and IAM/security approval still absent | **No** |
| 19 | Complete permanent central PG backend integration | **BLOCKED** | Reviewed source, authentication and runtime connection | **No** |
| 20 | Independently certify v2.51/v2.39 calculation rules | **REVIEW** | R26.9 synthetic finance oracle/method tests passed in verified CI; exact selected source/test SHA matched current branch; real approved v2.51/v2.39 and independent finance parity outstanding | **No** |
| 21 | Verify waterfall, TDS, SBISA, DNM-01, duplicate/credit note controls | **REVIEW** | R26.9 synthetic TDS, waterfall, SBISA, partial/GST/credit-note checks passed; real-source DNM-01, duplicate/CN accounting and end-to-end allocation parity outstanding | **No** |
| 22 | Verify 23 Nov 2026 new-only cutoff, replay and idempotency | **REVIEW** | R26.8 new-only/UTR/IST synthetic fence passed inside R26.9 CI; actual approved 23-Nov cutoff replay, concurrency and idempotency outstanding | **No** |
| 23 | R31 security and rollback authorization | **BLOCKED** | Independent security/release/DB approvals | **No** |
| 24 | Verify live Firebase login, owner access and expiry | **REVIEW** | R7 Firebase emulator and historical R31 session evidence reused for source-level review; current deployed HTTPS two-owner session/access/expiry acceptance outstanding | **No** |
| 25 | Dashboard, Control Tower and Bulk Report preservation | **REVIEW** | B12 policy source regression reported PASS 7/7 plus changed app.py and invoice UI syntax PASS, but running Reports /app/app.py is historically pinned 9c8958d... not new B12. Current B12 live dashboard/routes/source parity NOT_TESTED; preserve original runtime | **No** |
| 26 | Invoice/GST master data, annexure and PDF previews | **REVIEW** | Operator changed invoice_gst_ui.js syntax PASS and Personal Browser invoice preview policy PASS (source-only); historical invoice/GST core/PDF tests reused. Actual UI preview, source-approved master, GST/annexure and logo/PDF remain untested | **No** |
| 27 | Credit Note lookup, preview, PDF, cancellation restrictions | **REVIEW** | Invoice/GST combined isolated Credit Note CI passed and core/feature/PDF source matched; current source, cancellation/negative-finalize and approved record-preview QA remain | **No** |
| 28 | Payment Evidence, SOL-wise reporting and data access | **REVIEW** | R4 Payment Evidence HTTP and R7 local Firebase CI passed; 11 selected payment/report/auth files SHA-identical; approved current SOL/employee evidence access untested | **No** |
| 29 | Report 53/18 column parity, GST branch search, source accuracy | **REVIEW** | Historical protected 53-column/XLSX synthetic rules and U5J28C report-source CI passed; independent actual 53/18 headers, row/value and branch/GST search parity missing | **No** |
| 30 | Reuse historical R31/U5J/B11.5/B12.5 QA, rerun deltas | **REVIEW** | Historical AWS Reports /app/app.py exact Git blob 9c8958d... attested via read-only docker cp; B12 app blob 50480c... different and NOT deployed. R26.9/R4/R7/U5J source CI reused; current B12 7/7 security-policy tests passed, live memory/image/runtime parity and B12-specific route still pending | **No** |
| 31 | Authenticated HTTPS/CSRF/tenant/denied-write security | **REVIEW** | Operator B12 source-only security policy tests PASS including financial write deny, owner routes, private evidence-upload disabled by default; no live Firebase two-owner HTTPS, effective SOL/tenant and CSRF acceptance; prior anonymous HTTPS negative tests recorded | **No** |
| 32 | Release signoffs and original image/mount rollback | **BLOCKED** | Owner + DBA + security approvals | **No** |
| 33 | Approved SSLIP in-place replacement | **BLOCKED** | Approved change, rollback operator and no permanent extra containers | **No** |
| 34 | Post-deploy browser/module/DB/security acceptance | **PENDING** | Independent pass/rollback verification | **No** |

## Evidence update — B12.6.1A operator report (2026-11-30 IST)

**Stage run:** `B12.6.1A`. **Actual exit:** `B12_6_TASK1_EXIT=0`.
**Reported:** `CADDY_RUNNING=true`; `CADDY_IMAGE=caddy:2`; QA base image `sha256:7a30a6339ca10e785bbfe60fa8e8e4e476c7cfed2644610bb9aadd9aa55710a7`; `LOGIN_HTTP=200`; `RUNTIME_INVENTORY=FOUND`; no deployment command in preflight. 
**Not shown:** current host, Docker context/daemon name, full Reports inspect, application source SHA, actual Caddy routing, Postgres linkage or verified write audit.
**Delta:** #1 `BLOCKED -> REVIEW`; #2 `BLOCKED -> REVIEW`; #5 `BLOCKED -> REVIEW`. These are positive discoveries, but **not full task PASS** because exact host/route/image provenance is still missing.
**Counts:** PASS 0; QA_REUSED 0; PENDING 23; BLOCKED 8; REVIEW 3; FAILED 0; NOT_APPLICABLE 0; TOTAL 34.
**Next eligible stage:** `B12.6.2 Identify Replacement Target & Database Metadata`. Execute reviewed read-only `b12_6_identify_replacement_and_db_readonly.sh` at pinned commit; stop on any missing expected target, mismatched host, or PostgreSQL inconsistency. No release.

## Evidence update — B12.6.2 operator report (2026-11-30 IST)

**Stage:** `B12.6.2`, **operator-reported exit:** `B12_6_TASK2_SCRIPT_EXIT=0`.
**Observed:** `PG_CLUSTER_VERSION=16 NAME=main PORT=5432 STATUS=online`; `MAIN_DB_PRESENT=true`; `STAGING_DB_PRESENT=true`; `REPORT_ROLE_PRESENT=true`; `REPORT_ROLE_LOGIN=true`; `REPORT_ROLE_SUPERUSER=false`; `DB_METADATA_CHECK=READONLY_METADATA_SUCCESS`; `REPLACEMENT_TARGET=IDENTIFIED_FOR_FURTHER_REVIEW`; reported SBI backup timer candidates `sbi-db-backup.timer` and `sbi-db-backup-monitor.timer`.
**Not demonstrated:** actual backup success/restore/S3 parity, authenticated restricted reader, app-to-PG binding, full schema, target image hash, host/source revision or financial write audit. `dpkg-db-backup.timer` is not proof of SBI database backups.
**Delta:** #8 `PENDING -> REVIEW`; #10 `PENDING -> REVIEW`; #14 `PENDING -> REVIEW`. #1, #2 and #5 remain `REVIEW` pending host/runtime, upstream and QA provenance.
**Counts:** PASS 0; QA_REUSED 0; PENDING 20; BLOCKED 8; REVIEW 6; FAILED 0; NOT_APPLICABLE 0; TOTAL 34.
**Next eligible stage:** `R31 Stage 1 — AWS central PostgreSQL schema metadata verification` with host/daemon reference check and reviewed `b12_6_r31_stage1_aws_schema_readonly.sh`. It gathers catalog metadata, **not** complete schema contract certification. No SQL migration, role modification or financial Apply.

## Evidence update — Combined B12.6 + R31 operator report (2026-11-30 IST)

**Stage:** B12.6/R31 combined read-only gate. **Reported exits:** `COMBINED_SCRIPT_EXIT=0`, `B12_6_COMBINED_EXIT=0`.
**Decision:** `COMBINED_READONLY_DISCOVERY=PASS`; `R31_STAGE1_FULL_SCHEMA_CERTIFICATION=REVIEW_REQUIRED`; `HISTORICAL_QA_REUSED_IN_THIS_RUN=0`; `QA_REUSE_PROVENANCE=NOT_VERIFIED`; Stage 2 blocked; Stage 3 adapter not implemented; Stage 4 security/rollback not approved.
**Delta:** #9 `PENDING -> REVIEW` — catalog collection check passed within combined orchestration but *actual schema values and approved contract parity were not shown*. All other statuses unchanged.
**Counts:** PASS 0; QA_REUSED 0; PENDING 19; BLOCKED 8; REVIEW 7; FAILED 0; NOT_APPLICABLE 0; TOTAL 34.
**Next eligible action:** Collect fixed-table PostgreSQL catalog *structure only* with safe application DB binding *metadata*; compare to approved schema contract manually. Keep missing or conflicting schema under REVIEW, no schema change, no financial DML and no release.
**Not yet proven:** explicit container image/source provenance, authenticated reader login, Caddy upstream mapping, RLS tenant isolation, actual backup/restore, contract signoff or production readiness.

## Evidence update — R31 Stage 1B failed SQL catalog inspection (2026-11-30 IST)

**Reported:** `HOST=ip-172-26-4-45`; `SOURCE_HEAD=b10420c13ca31042ab5ebacb70d9235f31a67d49`; `SOURCE_CHANGED_PATHS=11`; `TARGET_RUNNING=true`; `TARGET_IMAGE_ID=sha256:baec5c4ef73e3fa38b78e610e1c8dff0550483799f909f0da0ffb0245d0ef02f`; `TARGET_MOUNTS=1`; `TARGET_NETWORK_MODE=sbi_pr129_preview_net`; `CADDY_RUNNING=true`; `APP_DB_ENV_KEY_NAMES=NONE`; `CURRENT_DATABASE=sbi_reconciliation_main`; `PG_VERSION_MAJOR=16`; `R31_STAGE1B_EXIT=3`.
**Failure:** `operator is not unique: text || "char"` at `pg_class.relkind`. A SQL-catalog inspection script defect, **not** proof of financial schema or record failure. It was executed within an explicit `BEGIN TRANSACTION READ ONLY`; SQL stopped before emitting the schema contract review lines.
**Correction:** `b12_6_r31_schema_binding_readonly.sh` now casts `c.relkind::text` and `i.indisunique::text` to avoid ambiguous type resolution. GitHub source fix committed; not tested against live AWS yet.
**Delta:** #3 `PENDING -> REVIEW` (source and image identities observed, provenance unverified); #9 `REVIEW -> FAILED` (read-only Stage 1B query failed, correction awaits retry).
**Counts:** PASS 0; QA_REUSED 0; PENDING 18; BLOCKED 8; REVIEW 7; FAILED 1; NOT_APPLICABLE 0; TOTAL 34.
**Next eligible action:** Re-run only the fixed Stage 1B script from its immutable GitHub commit after `bash -n` validation. If successful, mark #9 `REVIEW` (not PASS) until approved schema-contract comparison; if it fails again, keep #9 `FAILED` and inspect that same error. No financial Apply, traffic switch or migration.
**Preservation:** local source has 11 modified/untracked paths and must not be cleaned/reset; Caddy and environment configuration unchanged.

## Evidence update — corrected Stage 1B retest PASS, schema still REVIEW (2026-11-30 IST)

**Operator screenshot:** AWS Lightsail terminal for `sbi-reconciliation-stage` reports `R31_STAGE1B_CATALOG_STRUCTURE=COLLECTED`, `R31_STAGE1B_RETEST_EXIT=0`, `R31_STAGE1B_SCHEMA_CERTIFICATION=REQUIRES_APPROVED_CONTRACT_REVIEW`, `APP_DB_BINDING=UNVERIFIED_UNTIL_APPROVED_ADAPTER_TEST`, `HISTORICAL_QA_REUSED=0`.
**Catalog evidence:** `sbi.invoice_financial_summary` and `sbi.payment_financial_summary` are views; `sbi.payment_source_rows`, `sbi.payments` are tables. `sbi.payments.sol_id:text` appears. Among columns specifically queried for `import_batches`, `payment_source_rows`, `payments`, there are no displayed `owner_uid`, `tenant_id` or `owner_id` fields. `import_batches_source_system_source_kind_source_sha256_key` is unique but its exact key/predicate and intended owner scope require verification. `sbi_pr129_report_login` catalog flags: exists=true, login=true, bypassrls=false, createdb=false. These flags do not certify authenticated read-only access or RLS isolation.
**Prior SQL error:** resolved on corrected AWS retest; the error was in a read-only metadata query, not a financial data fault.
**Delta:** #9 `FAILED -> REVIEW`. Other 33 tasks unchanged.
**Counts:** PASS 0; QA_REUSED 0; PENDING 18; BLOCKED 8; REVIEW 8; FAILED 0; NOT_APPLICABLE 0; TOTAL 34.
**Next eligible action:** targeted read-only Stage 1C for source-hash index key/predicate, exact owner-column booleans, RLS metadata and approved schema-contract comparison intake. Do not alter indexes, add owner fields or allow financial writes without separate DBA/security approval.

## B12.7 auxiliary workflow — private QA report bridge

**New source-only support milestone:** `b12_7_qa_report_bridge.py` and its offline tests/runbook are being prepared on a separate B12.7 branch. No AWS QA report has been uploaded, no private destination connected, and no new terminal report has been evaluated as a result of this work. **All 34 task statuses above remain unchanged.**

**Critical privacy finding:** the GitHub source repository is public. Real AWS QA evidence must **not** be committed there; B12.7 outputs only a narrowly allowlisted local JSON report by default, and the optional GitHub upload fails closed unless the separate destination is verified **private**. Read-only stage commands are allowlisted and SHA-pinned.

**After future private report becomes accessible:** use the connected GitHub app to fetch `qa-reports/latest.json` from the approved private report repository, verify its stage, timestamps/source commit, script exit, approved signals and QA provenance, then refresh the **same 34-row register**. A bridge status `DISCOVERY_PASS` is not independent production or database schema certification. Financial Apply remains LOCKED and release BLOCKED.

## B12.8 — Auxiliary SSM remote command setup (AWS control-plane preflight)

**Source:** live read-only AWS API checks on 2026-11-30 IST (Lightsail `GetInstance`, Systems Manager `DescribeInstanceInformation` and `DescribeActivations`, IAM `ListRoles`, STS `GetCallerIdentity`). **No AWS resources changed.**

- `LIGHTSAIL=sbi-reconciliation-stage`, `REGION=ap-south-1`, `BLUEPRINT=ubuntu_24_04`, `STATE=running`.
- `SSM_MANAGED_NODES=0`; `HYBRID_ACTIVATIONS=0`.
- `SSM_HYBRID_AGENT_ROLE=NOT_FOUND` in relevant IAM role inventory.
- AWS plugin caller reports **account root identity**; avoid remote command privileges through root. Separate restricted principal/security approval required.
- Local agent/SSM status still `NOT_TESTED`; no activation codes generated or handled.
- Read-only local preflight `b12_8_ssm_agent_readonly_preflight.sh` and setup runbook committed to a B12.8 source branch; they are **not** proof of server-side execution or approval.
- B12.8 hybrid SSM remote commands can run as root on Linux; grant SendCommand only to approved operator, custom restricted document and exact managed-node identity. Unattended financial Apply, schema migration and release remain blocked.
- **All existing 34 task statuses are unchanged** by B12.8 documentation/read-only AWS inventory. The R31 schema and private QA bridge remain separate outstanding work.

## B12.8.2 — SSM Agent preflight report (2026-11-30 IST)

**Operator output:** `B12_8_PREFLIGHT_EXIT=0`, Ubuntu 24.04 x86_64, Snap SSM Agent installed and active, DEB package absent, default registration file locations not found, `AWS_SSM_DNS=PASS`, `AWS_SSMMESSAGES_DNS=PASS`, noninteractive sudo available. The stage's local discovery test PASSED; it did not perform any IAM, activation, registration, agent or remote-command changes.

**Independent AWS plugin read-only verification:** `SSM_MANAGED_NODES=0`, `HYBRID_ACTIVATIONS=0`, no SSM-trusted hybrid agent role; plugin caller is root. SSM remote execution still BLOCKED; do not reinstall Snap or enable generic remote commands through root.

**B12.8 next gate:** independent security/administrator approval for dedicated hybrid service role `SBI-B128-SSM-HybridAgent` and `AmazonSSMManagedInstanceCore` (candidate trust JSON added), then separately activation/registration and restricted operator IAM. No role was created here.

**Impact on core B12.6/R31 taskboard:** no task numbers change. Current 34-task counts remain PASS 0, QA_REUSED 0, PENDING 18, BLOCKED 8, REVIEW 8, FAILED 0, NOT_APPLICABLE 0.

## B12.7 initial synthetic self-test — operator report (2026-11-30 IST)

**Reported:** `B12_7_SELF_TEST=PASS`; `B12_7_RAW_OUTPUT_EXCLUSION=PASS`; `B12_7_PUBLISH_DEFAULT=DISABLED`; `B12_7_FINANCIAL_APPLY=LOCKED`; `B12_7_PRODUCTION_RELEASE=BLOCKED`; `B12_7_INITIAL_TEST_EXIT=0`.
**Assessment:** B12.7 Step A (synthetic bridge safety test) PASS as operator evidence. Bridge persistent installation, actual R31 read-only report generation, private GitHub destination and report publication remain unverified/not performed. No source/bank transactions were inspected. Repository is PUBLIC: never upload operational QA JSON to it.
**Impact on the existing 34-task financial/deployment register:** no status change; the synthetic bridge check alone does not certify any of those 34 tasks.
**Counts:** PASS 0, QA_REUSED 0, PENDING 18, BLOCKED 8, REVIEW 8, FAILED 0, NOT_APPLICABLE 0 (TOTAL 34).
**Next eligible B12.7 action:** protected local installation of the pinned bridge and one allowed read-only `r31-stage1c` collection with publishing disabled. Separate private destination approval is needed before ChatGPT can fetch reports directly from GitHub.

## B12.7 protected local R31 Stage 1C collection — operator report (2026-11-30 IST)

**Output:** `B12_7_STAGE=r31-stage1c`; `B12_7_PROCESS_EXIT=0`; `B12_7_EXECUTION_STATUS=DISCOVERY_PASS`; `B12_7_LOCAL_REPORT_SAVED=YES`; `B12_7_PRIVATE_REPORT_PUBLISHED=NO`; `B12_7_LOCAL_COLLECTION_EXIT=0`. The local bridge installation and read-only stage invocation passed; the JSON report is only on AWS and was not independently inspected via the connected apps.

**R31 evidence limitation:** The result labels do not include actual owner columns, RLS flags, SHA-index columns or signed contract. Hence task #9 remains REVIEW, and no further reconciliation task is promoted.

**Private publishing:** No private GitHub repo connected. AWS private-backup S3 bucket metadata was reviewed through read-only AWS APIs; backup bucket must not be repurposed without owner approval, dedicated prefix restrictions and a separate reviewed publisher. No QA report was uploaded.

**Delta on 34-task register:** NONE. **Counts:** PASS 0; QA_REUSED 0; PENDING 18; BLOCKED 8; REVIEW 8; FAILED 0; NOT_APPLICABLE 0. **TOTAL 34.**

**Next B12.7 action:** obtain approval for a private QA reporting destination and verify ChatGPT connector access, then enable reviewed sanitized publishing. Do not upload to the public repository.

## B12.7-D — Private GitHub connector synthetic test accepted (2026-11-30 IST)

**Source:** GitHub connector `get_repo` confirms `sujitkumardolui154-ctrl/sbi-qa-report-private` visibility PRIVATE. Created and fetched `qa-reports/synthetic-connectivity-check.json` on private `main` (commit `c621ecf046d8d014a3ff2a49e3fe8016fb46b753`). The file is explicitly `synthetic=true`, `real_aws_qa_report=false` and is **not** the operational `qa-reports/latest.json`.
**Next gate:** AWS bridge publisher requires explicit short-lived fine-grained token for that one private repository, stored mode 0600 on AWS; no token has been generated/stored or real report published by this action.
**Core 34 task delta:** NONE. Source/DB schema #9 remains REVIEW, pending actual catalog metadata and approved contract. **Counts:** PASS 0; QA_REUSED 0; REVIEW 8; PENDING 18; BLOCKED 8; FAILED 0; NOT_APPLICABLE 0; TOTAL 34.

## B12.7-D — verified private AWS QA report (2026-11-30 IST)

**Verified through GitHub connector:** `qa-reports/latest.json` in the private B12.7 reporting repository; `stage=r31-stage1c`; `process_exit_code=0`; `execution_status=DISCOVERY_PASS`; `complete_stage_certification=NOT_GRANTED`; `historical_qa_reuse_certified=false`. This is a real, operator-generated structured report from the pinned read-only source script, not a synthetic GitHub connection test. Source script was fetched and read-only transaction verified. Reported source digest was not independently recomputed against AWS-fetched bytes.
**Privacy:** actual catalog metadata, detailed fields and security interpretation are stored in a **private** review document `qa-reports/reviews/r31-stage1c-contract-review-20261130.md`. The public taskboard records only the high-level decision and status; no raw AWS logs, financial values or credentials.
**Interpretation:** structural owner-scope compatibility issues were independently visible in the sanitized private evidence. Firebase-to-DB tenant enforcement remains untested; a separate approved tenant/access design and DBA/security review are prerequisites. Stage 1 `#9` remains REVIEW, central PG adapter `#11` BLOCKED, migration `#15` BLOCKED and financial Apply LOCKED.
**Delta:** `#12 PENDING -> REVIEW` due to new direct schema metadata relevant to owner isolation. Every other task status unchanged. `#12` is **not PASS**; other possible external/app-level tenant controls have not been ruled out or verified.
**Counts:** PASS 0; QA_REUSED 0; PENDING 17; BLOCKED 8; REVIEW 9; FAILED 0; NOT_APPLICABLE 0. TOTAL 34.
**Next eligible stage:** `R31 Stage 1D` — independent schema/owner isolation contract review, source-only proposed adapter and rollback design, then evidence-based QA; no financial record writes or migration.

## R31 Stage 1D — verified private QA report and next Stage 1E (2026-12-01 IST)

**Verified private report:** stage `r31-stage1d`, operator-supplied structured QA saved through the private B12.7 bridge; `process_exit_code=0`, `execution_status=DISCOVERY_PASS`, `complete_stage_certification=NOT_GRANTED`, `historical_qa_reuse_certified=false`. The source script was independently fetched through the GitHub connector and confirmed to use a read-only SQL transaction. Private archived report path: `qa-reports/archive/2026-12-01-r31-stage1d-0bd53fa436be657b0e2fb45b.json`. Full metadata and review are in **private** `qa-reports/reviews/r31-stage1d-view-security-review-20261201.md`, not copied here.
**High-level finding:** report-reader base-table grants are restricted, while financial summary view access and source/owner isolation require further review. Neither true multi-owner security nor password-authenticated read-only login is established. No financial record leakage is concluded from catalog metadata alone.
**Delta:** no status promotions/demotions; #9, #10 and #12 remain REVIEW with stronger evidence. Other 31 tasks unchanged.
**Counts:** PASS 0; QA_REUSED 0; PENDING 17; BLOCKED 8; REVIEW 9; FAILED 0; NOT_APPLICABLE 0. TOTAL 34.
**Next eligible stage:** `R31 Stage 1E`, metadata-only view dependencies/owner-privilege review. Reviewed source `b12_7_r31_stage1e_view_dependency_readonly.sh` and allowlisted private bridge parser with test additions are source-prepared, not yet executed on AWS. Followed by named DBA/security design review. No migrations, DDL, RLS enablement, financial Apply or production release authorized.

## R31 Stage 1E — manually verified private catalog QA (2026-12-01 IST)

**Private report:** `qa-reports/archive/2026-12-01-r31-stage1e-c3e4983f0dac27486f975b58.json` in private GitHub repository `sbi-qa-report-private`; run ID `c3e4983f0dac27486f975b58`; report at 2026-12-01 00:07:25 IST; `process_exit_code=0`, `execution_status=DISCOVERY_PASS`, `complete_stage_certification=NOT_GRANTED`. Detailed security metadata and private interpretation at `qa-reports/reviews/r31-stage1e-view-ownership-review-20261201.md`. The pinned source script was reopened and confirmed read-only SQL only; no financial data rows read by this catalog query.
**Decision:** The financial summary views' privilege context requires an independent security/DBA review to establish actual user and branch ownership enforcement. Do not infer a demonstrated data leak or certify tenant segregation from these catalog flags. Source report confirms read-only discovery only, not a successful real authenticated multi-owner test.
**Delta:** no status changes. #9/#10/#12 remain REVIEW with newly verified high-priority security blockers; #11/#15/#18/#23 and release gates remain BLOCKED. **Counts:** PASS 0; QA_REUSED 0; REVIEW 9; PENDING 17; BLOCKED 8; FAILED 0; NOT_APPLICABLE 0; TOTAL 34.
**Next eligible gate:** R31 Stage 1F *manual private security design review*: named DBA/security reviewer inspects exact view definitions and nested dependencies privately, approves ownership mapping and actual two-user negative access tests; no DB DDL, permission grants, IAM, production release or financial writes authorized by this report.
**QA automation:** automatic monitor remains stopped; QA checked only on explicit user request.

## R31 Stage 1F — source prepared, awaiting AWS read-only preflight (2026-12-01 IST)

**User instruction:** continue next eligible step. Prepared a read-only Stage 1F lexical view-scope preflight, pinned source `dce7ba0fe683c0a8738652cefe69589654242ad9`; updated B12.7 bridge allowlist and new synthetic tests. Private manual acceptance checklist available at `qa-reports/reviews/r31-stage1f-manual-security-acceptance-checklist.md` in the private reporting repository.
**Execution evidence:** no R31 Stage 1F AWS report yet. Source-only candidate, so it confers no database schema/security certification. Automated unit test and shell syntax validation pending on AWS via user-executed command; isolated assistant runtime could not resolve GitHub raw URL for local validation.
**Scope:** the view definitions are evaluated inside PostgreSQL read-only transaction, emitting only lexical boolean hints and never raw SQL text or record data. Whether tokens appear does not determine actual access controls. DBA/security view SQL review and two real authorized employee negative access tests remain mandatory.
**34-task delta:** NONE. Current counts `REVIEW=9`, `PENDING=17`, `BLOCKED=8`, `PASS=0`, `QA_REUSED=0`, `FAILED=0`, `TOTAL=34`. #9, #10 and #12 remain REVIEW, #11, #15, #18, #23 and release gates BLOCKED.
**Next authorized step:** run Stage 1F source syntax, offline privacy parser tests and one opted-in catalog-only collection using private B12.7 report publishing; preserve all financial/production locks. Automatic monitor remains paused.

## Task rule format update (2026-12-01 IST)

At the user's request, the 34-task register and future-response rule now use an explicit **Status | Meaning | Can proceed to production?** classification, plus a per-task production eligibility column. This is a formatting/policy clarification only: **no QA stage was run and no task status changed.** The 34 current rows remain 9 REVIEW, 17 PENDING, 8 BLOCKED, 0 PASS, 0 QA_REUSED, 0 FAILED and 0 NOT_APPLICABLE. Every current row has **Can proceed to production? = No**. The overall production release remains **BLOCKED** and Financial Apply **LOCKED**.

## R31 Stage 1F — verified private catalog QA and next Stage 1G (2026-12-01 IST)

**Verified private report:** `r31-stage1f`, `run_id=22333961c80e303a55ec437e`, operator-run `2026-12-01 00:12:38 IST`; `process_exit_code=0`, `execution_status=DISCOVERY_PASS`, `complete_stage_certification=NOT_GRANTED`. Archived only in private GitHub: `qa-reports/archive/2026-12-01-r31-stage1f-22333961c80e303a55ec437e.json`. Detailed private interpretation at `qa-reports/reviews/r31-stage1f-lexical-hints-review-20261201.md`. Pinned source script's read-only SQL was independently inspected via GitHub.
**Findings:** lexical presence checks do not prove view row filtering, effective owner/tenant or session-scope enforcement. Source SQL and private financial data were not exported in report.
**Delta:** NONE — #9, #10 and #12 remain REVIEW; #11, #15, #18, #23 and production approval remain BLOCKED. Counts: PASS 0, QA_REUSED 0, REVIEW 9, PENDING 17, BLOCKED 8, FAILED 0, NOT_APPLICABLE 0; TOTAL 34. Each task's `Can proceed to production?` field remains **No**.
**Next single eligible gate:** `R31 Stage 1G` manual private effective-access security contract and two-user positive/negative acceptance design, requiring named DBA/security reviewers. No view alterations, role/privilege changes, financial writes, migration or release. Source-only QA is not a signoff.
**Monitoring:** disabled by user's explicit instruction; this was a one-time manual report check.

## R31 Stage 1G — source-boundary audit prepared (2026-12-01 IST)

**Preparation only:** Pinned **source-only** Stage 1G audit `b12_7_r31_stage1g_report_boundary_source_audit.sh` (immutable script commit `5ea0b3e2c3b3af63c027bb916fd196c3c17171a9`) and private QA bridge stage allowlist; source audit tests added. Source was reviewed in GitHub, but AWS execution and isolated unit-test execution are NOT YET CONFIRMED. The assistant's isolated runtime could not resolve GitHub raw-file hostname, so no actual shell runtime PASS is claimed.
**Scope:** two reviewed public source files are inspected through AST, reporting only viewer claim/UID forwarding/SOL argument indicators; it does not connect to PostgreSQL, Firebase or the deployed application and cannot establish effective financial row security. Actual deployed source parity, owner/SOL mapping, and two approved synthetic test users remain mandatory before Stage 1G security acceptance.
**Private acceptance:** `qa-reports/reviews/r31-stage1g-effective-access-contract-20261201.md` (private GitHub). No raw view SQL, credentials, bank records, or employee identities published to the public register.
**Task delta:** NONE. 34 tasks remain 9 REVIEW, 17 PENDING, 8 BLOCKED; PASS 0, QA_REUSED 0, FAILED 0, NOT_APPLICABLE 0. All tasks' **Can proceed to production? = No**.
**Next single eligible action:** execute source-only Stage 1G after offline syntax/parser checks, publish only its sanitized private report, then perform authorized DBA/security effective access review. **Financial Apply LOCKED; production release BLOCKED; automatic monitor remains DISABLED.**

## R31 Stage 1G — private source-boundary QA report reviewed (2026-12-01 IST)

**Verified actual private report:** `r31-stage1g`, run `4a45d160c3ab5d49b8ae05b6`, timestamp `2026-12-01 00:20:48 IST`, pinned source commit `5ea0b3e2c3b3af63c027bb916fd196c3c17171a9`, process exit 0, `execution_status=DISCOVERY_PASS`, `complete_stage_certification=NOT_GRANTED`. Report archived PRIVATELY under `qa-reports/archive/2026-12-01-r31-stage1g-4a45d160c3ab5d49b8ae05b6.json`; interpretation in private `qa-reports/reviews/r31-stage1g-report-boundary-review-20261201.md`.

**Source-only finding:** reviewed static source checks enforce Firebase report-viewer claims but do not themselves identify a branch/SOL argument or explicit employee-UID forwarding to the backend. This cannot verify effective authorization or expose a live flaw; the deployed runtime source and downstream backend are NOT_TESTED. Actual employee-to-branch/SOL source mapping, authenticated reader login and two-owner negative tests remain open.

**Task delta:** no status changes; #9, #10, #12 REVIEW, #18 BLOCKED updated with current rationale. Overall totals REVIEW=9, PENDING=17, BLOCKED=8, PASS=0, QA_REUSED=0, FAILED=0, NOT_APPLICABLE=0, total 34. All individual production eligibility cells remain `No`.

**Next single eligible gate:** R31 Stage 1H, read-only deployment image/source provenance and end-user identity propagation review. No production gateway changes, Firebase claims/roles update, database grants or SQL changes; runtime source must be linked to actual running image. Named DBA/security approval and synthetic two-owner testing required before acceptance.

**Locks:** FINANCIAL_APPLY=LOCKED, PRODUCTION_RELEASE=BLOCKED; automatic QA monitor remains DISABLED by user request.

## B12.6 — historical QA evidence reuse adjudication (2026-12-01 IST)

**User directive:** reuse historical QA where current evidence is qualified, reduce unsubstantiated PENDING stages and keep full production gates locked.

**Evidence verified:** GitHub Actions **successful workflow runs and individual successful job steps**, not merely the presence of workflow source. Exact Git blob SHA comparisons were performed for selected finance (R26.9), payment evidence (R4/R7), Invoice/GST and Credit Note (U5J.28C), and UI (U5J.27) modules against current B12 source.
- [R26.9 finance method & synthetic ledger](https://github.com/sujitkumardolui154-ctrl/meghraj-reconciliation/actions/runs/45406942504): source-level finance/TDS/partial-waterfall/new-only tests passed, selected finance scripts/tests current SHA matched. This does **not** verify Master v2.51/Matrix v2.39 actual settlement.
- [R4 Payment Evidence](https://github.com/sujitkumardolui154-ctrl/meghraj-reconciliation/actions/runs/45466517205) and [R7 Firebase emulator](https://github.com/sujitkumardolui154-ctrl/meghraj-reconciliation/actions/runs/45466517377): source-only and isolated CI passed, selected current payment/auth sources hash-identical. Actual employee-level financial record access remains unverified.
- [U5J.28C report/master](https://github.com/sujitkumardolui154-ctrl/meghraj-reconciliation/actions/runs/46249297519), [U5J.27 UI](https://github.com/sujitkumardolui154-ctrl/meghraj-reconciliation/actions/runs/46248806714) and [Invoice/GST combined isolated QA](https://github.com/sujitkumardolui154-ctrl/meghraj-reconciliation/actions/runs/46189051349): verified CI passed and unchanged backend/PDF/credit-note modules can reuse source-only evidence. **Current `invoice_gst_ui.js` and `staging/aws_login_v150/app.py` differ** from U5J.28C; therefore B12 routes/UI need targeted current QA.
- Historical R25 source/master audit identified preserved source values but the approved master/source exceptions remain unresolved. Source-only QA evidence does not replace current bank-input certification.

**Private exact-provenance/evidence matrix:** `sbi-qa-report-private/qa-reports/reviews/b12-6-historical-qa-reuse-audit-20261201.md`. No private customer/bank rows, secrets, Firebase tokens or SQL view definitions were put in this PUBLIC register.

**Reclassification: PENDING → REVIEW** for tasks **13, 20, 21, 22, 24, 25, 26, 27, 28, 29, 30, 31** (12 tasks). This means **partial QA evidence accepted for further review, NOT task cleared to PASS or QA_REUSED.** Tasks **4, 6, 7, 16, 34** stay PENDING because current rollback/image/compatibility or post-release acceptance cannot be inferred from historical QA. All eight BLOCKED tasks remain BLOCKED.
**New counts:** REVIEW=21; PENDING=5; BLOCKED=8; PASS=0; QA_REUSED=0; FAILED=0; NOT_APPLICABLE=0; TOTAL=34. `Can proceed to production?` remains **No for each of 34 tasks**.

**Next single eligible technical gate:** R31 Stage 1H, read-only current AWS Reports image/source provenance and security identity-propagation review. Follow with targeted changed B12 `app.py` and Invoice UI retests and authorized source/employee access approval. Never turn old CI pass into financial release approval without owner/DBA/security acceptance.

**Controls:** FINANCIAL_APPLY=LOCKED; PRODUCTION_RELEASE=BLOCKED; SCHEMA_MIGRATION=NOT_AUTHORIZED; AUTO_MONITOR=DISABLED.

## R31 Stage 1H — Docker image/source provenance QA prepared (2026-12-01 IST)

**Next single eligible action:** R31 Stage 1H current AWS read-only Docker provenance inspection. The script `staging/aws_login_v150/b12_7_r31_stage1h_runtime_provenance_readonly.sh` was pinned at source commit `360b6c66754422924a68f77c409490c81004e61b`; B12.7 private report bridge allowlist and synthetic tests added. GitHub Actions [bridge offline safety run 46491695187](https://github.com/sujitkumardolui154-ctrl/meghraj-reconciliation/actions/runs/46491695187) on commit `d971595b487fade328996e2d9f8341d6e92f6355` **SUCCEEDED**, including strict sanitized report tests and synthetic fake-Docker inspection. This is **not** a current AWS runtime execution receipt.

The stage reads fixed Docker `info`/`container inspect`/`image inspect` metadata into process memory on the authorized current daemon and emits only selected enums; historical Reports image ID and source-label revision are compared locally without disclosing Docker configuration or values. Any missing or changed image/label evidence remains REVIEW and cannot certify actual deployed B12 source. Effective employee UID propagation and branch/SOL report access remain NOT_TESTED. The actual running Reports/Caddy service must be independently identified. No live container exec/cp, Docker replacement, DB reads, financial transactions, Caddy config or IAM changes are authorized.

**Private acceptance checklist:** `sbi-qa-report-private/qa-reports/reviews/r31-stage1h-runtime-provenance-review-20261201.md`. User's automatic QA monitor remains DISABLED. No Stage 1H AWS report was available when this source was prepared.

**Task delta:** NONE. REVIEW=21, PENDING=5, BLOCKED=8, PASS=0, QA_REUSED=0, FAILED=0, NOT_APPLICABLE=0; all 34 tasks have `Can proceed to production? = No`. Main task PASS needs complete current closure criteria; source-only CI never unlocks release.

**Locks:** `FINANCIAL_APPLY=LOCKED`; `PRODUCTION_RELEASE=BLOCKED`; `SCHEMA_MIGRATION=NOT_AUTHORIZED`.

## R31 Stage 1H actual AWS report + Stage 1I historical source comparison (2026-12-01 IST)

**Actual private evidence:** `r31-stage1h`, run `e95005f467cd85ff58cb4220`, executed `2026-12-01 00:41:09 IST`, pinned script source `360b6c66754422924a68f77c409490c81004e61b`, exit 0, `DISCOVERY_PASS`, `complete_stage_certification=NOT_GRANTED`. Archived in private `qa-reports/archive/2026-12-01-r31-stage1h-e95005f467cd85ff58cb4220.json`. Both original Reports/Caddy RUNNING; historical Reports image ID and source revision label MATCH; B11.5 QA base image FOUND; shared Docker network YES; Reports published Docker port NO; privileged NO; historical nonroot user MATCH; **ReadonlyRootfs NO**. These are reported metadata, not a full runtime security certification.

**Stage 1I completed as GitHub-only source SHA comparison, no new AWS transaction:** exact historical revision `1d3139b32949a9bb83ee2191858a12275220ca3b` vs current B12 source. Identical: `dashboard_source/production_gateway.py`, `dashboard_source/sbi_report_access.py`, `backend_source/report_api.py`, `dashboard_source/dashboard_sessions.py`, `staging/aws_login_v150/bulk_reports.py`, `staging/aws_login_v150/readonly_reports_gateway.py`. **Different**: `staging/aws_login_v150/app.py`. The historical AWS `app.py` source registers source-only `readonly_reports_gateway` and `bulk_reports`; Stage 1G analyzed a separate `production_gateway.py` with backend service-token forwarding. **Do not equate this other module with the running AWS route.** Even a matching image source label does not prove installed code-byte equality or loaded runtime entrypoint.

**Private source/metadata adjudication:** `qa-reports/reviews/r31-stage1h-actual-runtime-and-stage1i-source-comparison-20261201.md` in private QA repo. **Next gate:** R31 Stage 1J read-only deployed Docker entrypoint / actual report route provenance, before any employee/SOL access certification. No Docker replacement, Caddy edits, source/data exports, financial transactions, IAM edits, SQL changes or live customer data tests.

**Task delta:** descriptions updated only; #1, #2, #3, #5, #12 remain REVIEW. **REVIEW=21, PENDING=5, BLOCKED=8; PASS=0, QA_REUSED=0, FAILED=0, NOT_APPLICABLE=0; TOTAL=34.** All `Can proceed to production?=No`. Financial Apply LOCKED, production release BLOCKED, automatic monitor DISABLED.

## R31 Stage 1J — entrypoint metadata candidate and offline tests (2026-12-01 IST)

**Source prepared:** `staging/aws_login_v150/b12_7_r31_stage1j_entrypoint_readonly.sh` pinned `6e4bb4035ec916206114cdfa52c2ac61d2d42f96`. It classifies only the original Reports container's Docker runtime/image entrypoint, not actual module bytes. Never print raw Cmd/Entrypoint or Docker secrets/mounts. **No AWS Stage 1J report collected yet.**
**Verified CI:** [run 46492908724](https://github.com/sujitkumardolui154-ctrl/meghraj-reconciliation/actions/runs/46492908724) on `e81bbc3a14b3d0f9dc1b3366dd4113423b4706e5` completed SUCCESS for synthetic fixed-label Docker and private bridge sanitization tests. This is *not* live security certification.
**Private reviewer acceptance checklist:** `qa-reports/reviews/r31-stage1j-docker-entrypoint-acceptance-20261201.md`. Next check must distinguish original `app:app` from B12 `b12_personal_browser_entrypoint:app` and separate `production_gateway:app`, while noting that Docker entrypoint name alone cannot attest loaded module bytes or active Caddy route.
**Delta:** NONE — statuses remain REVIEW=21, PENDING=5, BLOCKED=8; PASS=0, QA_REUSED=0, FAILED=0, NOT_APPLICABLE=0; 34 total; all production No. Financial Apply LOCKED; production release BLOCKED; automatic monitor DISABLED.

## R31 Stage 1J — operator diagnostic rerun PASS 18/18 (2026-12-01 IST)

New operator terminal evidence: `=== QA FAILURE DIAGNOSIS ===`, `Ran 18 tests in 0.327s`, `OK`, `R31_STAGE1J_TEST_EXIT=0`. The source was re-downloaded at pinned bridge bundle commit `fa5cb90faf99a1400514bdf9a9e01c300c39d197`; this verifies the **offline synthetic preflight** of the Stage 1J code on the user's terminal. Earlier operator summary `Ran 18 tests in 0.140s; FAILED (failures=1)` remains recorded; traceback/root cause not provided, not assumed fixed. GitHub CI [run 46492908724](https://github.com/sujitkumardolui154-ctrl/meghraj-reconciliation/actions/runs/46492908724) also passed.

**Latest private Stage 1J report:** NOT_FOUND when last checked; private QA latest still `r31-stage1h` run `e95005f467cd85ff58cb4220`. No live Docker entrypoint inspection has been accepted. **Next single eligible action:** run `r31-stage1j` through pinned B12.7 private-report bridge, checking exact Reports Docker runtime/image Entrypoint class without printing raw process arguments or secrets; then review newly published private report. The script/bridge never certifies live loaded module bytes, financial access, SOL isolation, Caddy routing or security signoff.

**Task delta:** NONE. REVIEW=21, PENDING=5, BLOCKED=8, PASS=0, QA_REUSED=0, FAILED=0, NOT_APPLICABLE=0; every one of 34 tasks `Can proceed to production?=No`. `FINANCIAL_APPLY=LOCKED`; `PRODUCTION_RELEASE=BLOCKED`; `AUTOMATIC_QA_MONITOR=DISABLED`.

## R31 Stage 1J — actual AWS Docker entrypoint metadata review (2026-12-01 IST)

**New private report:** `r31-stage1j` run `65200b18cccfbefe95a29ae8` at `2026-12-01 00:51:24 IST`, pinned script source commit `6e4bb4035ec916206114cdfa52c2ac61d2d42f96`, process exit 0, `execution_status=DISCOVERY_PASS`, `complete_stage_certification=NOT_GRANTED`. Private archive: `qa-reports/archive/2026-12-01-r31-stage1j-65200b18cccfbefe95a29ae8.json`; security interpretation: `qa-reports/reviews/r31-stage1j-docker-entrypoint-acceptance-20261201.md` in `sbi-qa-report-private`.

**Signals independently read:** original Reports `RUNNING=YES`; running container `RUNTIME_ENTRYPOINT_CLASS=AWS_PHASE1_APP`; image `IMAGE_ENTRYPOINT_CLASS=AWS_PHASE1_APP`; `ENTRYPOINT_CLASS_MATCH=YES`; `ACTIVE_MODULE_BYTES=NOT_ATTESTED`; `CADDY_UPSTREAM_ROUTE=NOT_TESTED`; `EMPLOYEE_UID_SOL_SCOPE=NOT_TESTED`; `SECURITY_CONTRACT=MANUAL_REVIEW_REQUIRED`. The container's configured startup does not identify B12 Personal Browser entrypoint. This **does not prove deployed code bytes**, actual route or authorization, and must not be conflated with the distinct Stage 1G gateway-source check.

**Status delta:** updated rationale only for #3, #12, #25, #30, #31; **21 REVIEW, 5 PENDING, 8 BLOCKED; 0 PASS/QA_REUSED**, 34 total; every production eligibility remains No. **Next eligible safety prerequisite:** Task #4 protected rollback/Caddy route and mounts manifest, inspect read-only without secrets/paths; then candidate build and targeted compatibility tests when independently permitted.

**Locks:** `FINANCIAL_APPLY=LOCKED`; `PRODUCTION_RELEASE=BLOCKED`; `SCHEMA_MIGRATION=NOT_AUTHORIZED`; `AUTOMATIC_MONITOR=DISABLED`.

## B12.6 consolidated 21-REVIEW closure intake (2026-12-01 IST)

**User priority:** resolve all existing 21 REVIEW cases before proceeding with the five PENDING tasks (other than safe prerequisite inventory). Separate verified historical-source partial evidence from full task acceptance. **Private task-by-task acceptance matrix**: `sbi-qa-report-private/qa-reports/reviews/b12-6-21-review-closure-matrix-20261201.md`; no private data or secrets copied to this public register.

**New independent AWS read-only discovery:** `GetCallerIdentity`, Lightsail `GetInstances`, `GetInstance`, `GetInstanceSnapshots` and EC2 `DescribeInstances` all returned successfully in the available AWS connection. Lightsail `sbi-reconciliation-stage` is RUNNING in Mumbai region `ap-south-1a`; its static public address matches the existing SSLIP endpoint. One pre-Tailscale Lightsail instance snapshot dated 2026-11-29 IST is AVAILABLE. **This does not establish PostgreSQL main/staging backup restoration, S3 parity, or an independently validated Docker host/image-to-application link.**

**Current closure sequence:** **Batch A** (#1,#2,#3,#5,#14,#30) AWS image/Caddy/host/backup provenance; **Batch B** (#8,#9,#10,#14) central PostgreSQL read-only schema/reader + DBA review; **Batch C** (#12,#24,#28,#31) approved real Firebase/SOL isolation and denial tests; **Batch D** (#13,#20,#21,#22,#28,#29) independent SBI master/payment/finance accuracy; **Batch E** (#25,#26,#27,#29,#30) changed B12 invoice/credit/UI/report compatibility. Each batch must preserve each task's separate acceptance contract and **fail closed** on missing evidence; passing a component is not full-task PASS. If named approval is required, do not initiate protected live tests until approval. Tasks #4/#6/#7/#16/#34 and all BLOCKED tasks remain unchanged.

**Evidence delta only:** #1 and #14 received additional read-only AWS discovery; **no whole task status changed**. 21 REVIEW, 5 PENDING, 8 BLOCKED, 0 PASS, 0 QA_REUSED, 34 total; every task remains Production No. Financial Apply LOCKED; production release BLOCKED; schema migration NOT_AUTHORIZED; automatic QA monitoring DISABLED.

## B12.6 Batch A — current Lightsail/host/Docker proof (2026-12-01 IST)

**Actual evidence:** Operator supplied screenshot of an AWS Lightsail browser terminal executing the Batch A read-only host/Docker inventory, without secrets. Independently, the available AWS connection successfully executed `lightsail:GetInstance` for `sbi-reconciliation-stage` in `ap-south-1`; API returned state RUNNING, private IP `172.26.4.45` and public IP matching the existing SSLIP service. Operator terminal showed `HOSTNAME=ip-172-26-4-45`, `DOCKER_DAEMON=ip-172-26-4-45`, `HOST_USER=ubuntu`; original Reports/Caddy RUNNING, Reports mount count 1, Caddy mount count 3, Reports image ID identical to historical Stage 1H. No sensitive config or mount source paths were collected.

**Technical result:** #1 host/daemon discovery checks PASS; main task remains REVIEW until separately required security/operator custody approval. #2 and #3 obtain incremental evidence but remain REVIEW pending current Caddy hostname/path/upstream configuration and active app bytes. #5/#14 unchanged; PG backup/restore and S3 parity not inferred from an available Lightsail instance snapshot. A printed `FINANCIAL_APPLY=LOCKED` is a script declaration, **not** independent proof of write denial. Full sanitized private audit: `sbi-qa-report-private/qa-reports/reviews/b12-6-batch-a-host-docker-evidence-20261201.md`.

**Next consolidated Batch A action:** On the independently identified existing host only, run pinned `b12_6_batch_a_route_rollback_readonly.sh` source at `d3397dc7aa1793336bd6793944eabe3d9cb19ff4` to collect fixed Caddy route tokens, RO/RW mount counts and rollback image presence without printing sensitive paths or contents. [Synthetic QA run 46495552502](https://github.com/sujitkumardolui154-ctrl/meghraj-reconciliation/actions/runs/46495552502) SUCCESS; actual AWS command **NOT YET RUN**. Lexical matches alone do not certify effective Caddy routing; require named review/route test. No Docker exec or startup mutation.

**Status delta:** rationale #1/#2/#3 updated, 0 whole-task promotions; REVIEW 21, PENDING 5, BLOCKED 8, PASS 0, QA_REUSED 0, 34 total, all production eligibility No. Financial Apply LOCKED; production release BLOCKED; automatic monitor DISABLED.


## Consolidated current terminal evidence and anti-repetition register (2026-12-01 IST)

- **Case 5 build history result:** `IMAGE_ENTRYPOINT=EXPECTED_PRIVATE_QA`, `REPOSITORY_DIGEST_PRESENT=YES`, `NONROOT_USER=YES`, `BUILD_HISTORY_ENTRIES=53`, `ENTRYPOINT_COPY_EVIDENCE=FOUND`, `BUILD_CONTENT_ATTESTATION=NOT_CERTIFIED`. Historical U5J.27 CI run `46248806714` SUCCESS on isolated build step but GitHub artifact list is EMPTY (same for U5J.28C run `46249297519`). No host image digest attested against CI artifact. Case5 remains REVIEW; no retest of history or Docker image metadata unless source/image changes.

- **Case 8 direct source inspection (new historical GitHub audit):** AWS deployed historical `app.py` exact Git blob `9c8958d...` has hardcoded `financial_data_connected=False` and `report_data_connected=False` in `/healthz`. Its report gateway `readonly_reports_gateway.py` explicitly identifies as certified CSV snapshot adapter, NOT a financial DB connection, fail-closed without approved manifest; actual installed source file attested previously. Central PG database existence is verified but the AWS current Reports application has NO certified central DB adapter; Stage 19 remains BLOCKED. This avoids repeating PostgreSQL version/table/role checks for Case8 and prevents misleading runtime-binding PASS.


- **Case 5 immutable base metadata:** Operator confirmed `BASE_IMAGE=FOUND`, exact immutable Docker image ID `sha256:7a30a6339ca10e785bbfe60fa8e8e4e476c7cfed2644610bb9aadd9aa55710a7`, `BASE_USER=NONROOT`, image source revision label `97c9b37d19e65989552a9d87e0c9c5e471efc919`, `B12_CANDIDATE=NOT_BUILT`. Independently fetched GitHub commit shows merge PR #250 U5J.28C Reports 403/SBI master QA, and associated Dockerfile has non-root user and source-revision label ARG; neither proves cryptographic build provenance. Current base ID and revision metadata do not require repeating. Stage 6 remains PENDING on hold; no build authorized.


- **Operator Caddy top-level host-scope result:** S0.0 matcher types=`host`, expected SSLIP=`POSSIBLE`; S0.1 matcher types=`host`, expected SSLIP=`NO_HOST_MATCH`; both terminal. Together with ordered G1 topology, the extra OTHER proxy's top-level host matcher **excludes** the existing SSLIP hostname. This resolves this specific static cross-host routing concern and eliminates need to repeat Caddy host-scope checks unless routing changes. Actual authenticated route E2E still NOT_CERTIFIED. `ROUTING_CHANGES=NONE`, financial Apply LOCKED and production release BLOCKED.


- **Operator ordered Caddy adapted route QA:** S0.0.0.0.2.0 exact candidate BULK in exclusive G1 group -> REPORTS; .2.1 PIPELINE -> LEGACY; .2.2 BULK,LOGIN,REPORT -> REPORTS; .2.3 fallback -> REPORTS; extra terminal S0.1 proxy classified OTHER, not yet evaluated against host/method match context. Static route order supports preservation of Pipeline's legacy path; actual effective authenticated traffic and other proxy match scope not certified. `ORDERED_TOPOLOGY=COLLECTED`, `EFFECTIVE_ROUTE_CERTIFICATION=NOT_GRANTED`, Caddy changes NONE. **Do not rerun simple Caddy token or adaptation checks.**



- **Operator live Caddy adapter output:** `CADDY_ADAPTED_CONFIG=PASS`; simplistic walk returned `LOGIN/REPORT_API/BULK_REPORT=OTHER,REPORTS`, `PIPELINE=LEGACY,OTHER,REPORTS`. This walker unions multiple alternative nested route branches and does not account for ordering/exclusive `handle` matcher groups; **no inference of actual misrouting or authorization exposure** is justified. New targeted check must identify ordered route group/matcher topology without displaying raw Caddyfile, environment values or secrets. Route acceptance remains NOT CERTIFIED.


- **Actual AWS installed source check:** Operator executed read-only `docker cp` of `sbi-reports-main-6d320a1d0368:/app/app.py`, locally computed Git blob `9c8958d025049dcc92f3af1cf077fd2664b09cf0`, identical to historical original Reports commit `1d3139b32949a9bb83ee2191858a12275220ca3b`. Current pinned B12 feature source app blob is `50480c1edf3de661ef17ea7867bdac3c9fcd5938` and differs; **B12 is NOT deployed**. `LIVE_MODULE_MEMORY=NOT_ATTESTED`. Preserve original Reports/Caddy and do not rerun this source-provenance check without a release/change.


- Operator AWS Lightsail terminal screenshot (2026-12-01 IST): `test_b12_personal_browser_policy` executed, **7 tests OK**; `B12_INTEGRATION_REGRESSION=PASS` printed by shell script after both requested unittest discover invocations; screenshot does not display earlier private invoice module test lines/count, so count independently confirmed for B12 policy only. `LIVE_RUNTIME=NOT_TESTED`, `FINANCIAL_APPLY=LOCKED`, `PRODUCTION_RELEASE=BLOCKED` were printed. Retain as source-level QA evidence only. Do not repeat unchanged B12 policy syntax or these source tests. **Current live AWS Reports image still historic; no B12 runtime parity cert.**



- Operator changed-source syntax check, using pinned feature revision `7f024b79a27e03f6715dc96f35c0e262c99dc648`: `B12_APP_PYTHON_SYNTAX=PASS`, `INVOICE_GST_JS_SYNTAX=PASS`, `CHANGED_SOURCE_SYNTAX=PASS`, `RUNTIME_COMPATIBILITY=NOT_TESTED`. Source syntax recheck not necessary without a new file change. Current B12 integration tests remain open.


The operator already supplied these additional **read-only** results in the conversation. They are now accepted as *supporting evidence*, not blindly promoted to whole-task PASS:

- Batch A: Reports RUNNING and 1/1 read-only mount; Caddy RUNNING with 1 RO/2 RW mounts; historical rollback image and QA base image FOUND, Reports image historical MATCH. Caddy mounted Caddyfile read-only discovered. Literal SSLIP token absent but `{\$SITE_DOMAIN}` placeholder PRESENT, `SITE_DOMAIN` environment value (compared in memory, not printed) matches known SSLIP address; Reports upstream and preserved legacy Pipeline upstream tokens FOUND.
- Anonymous HTTPS: `/login` 200, `/dashboard`, `/api/reporting/v2`, `/api/bulk-report/status`, `/pipeline` 401; TLS curl `ssl_verify_result=0` for all tested paths. This confirms certificate verification and denied anonymous requests, not exact matcher semantics or authenticated employee tenant access.
- Main PostgreSQL `psql` read-only inspection: version `16.15`, `USER_TABLES=14`, `DATABASE_VIEWS=2`, `RLS_ENABLED_TABLES=0`, `RLS_FORCED_TABLES=0`, `RLS_POLICY_COUNT=0`. No RLS policy should be assumed. Owner/SOL restriction via non-RLS mechanisms requires separate current deployed-source and security review; 0 policies alone does not establish an exposure.
- Historical U5J.21 report-role read-only audit, U5J.19/20 PostgreSQL identity, R31 Stage1C–1G catalogs, R26.9 finance, R4/R7 Payment Evidence, U5J28C invoice, Stage1H/J Docker provenance are reusable **within their original scope**. Do not repeat the same catalog/count/role-flag/anonymous-route checks unless source/image/data contract changes or a specific discrepancy is identified.

**Target only unresolved changes:** current installed handler/actual Caddy route; the central PG app adapter and approved employee/SOL boundary (blocking #11/#18/#19); approved SBI authoritative sources for real finance parity (#17); independent backup restore; changed `app.py` and `invoice_gst_ui.js` compatibility; release owner/DBA/security approvals. 21 REVIEW/5 PENDING/8 BLOCKED unchanged, all production No. The printed terminal lock strings alone are not a security enforcement test. Financial Apply LOCKED; production release BLOCKED; automatic QA monitor DISABLED.

## Status vocabulary

The mandatory three-column **Status | Meaning | Can proceed to production?** rules above are the authoritative vocabulary. Do not substitute abbreviated status labels for production approval.


## After each terminal report: mandatory 34-task response

1. **Identify** report stage and exact execution host, source commit, Docker daemon/context, timestamp (if available), invoked command and actual exit status. If missing, show `UNVERIFIED`; do not guess.
2. **Sanitize** any output before repeating it: never print passwords, Firebase tokens/cookies, PG connection strings, private files or real customer/invoice/payment records. Print safe PASS/FAIL labels and metadata only.
3. **Reassess all 34 tasks** in the same numeric order. For each, preserve prior proven PASS unless target/source/security scope changed; when changed, mark `REVIEW` and require refreshed proof. Do **not** turn an untested task into PASS because a neighboring task passed.
4. **Provide the complete updated register** with columns **Task # | Work item | Current status | Meaning / required closure evidence | Can proceed to production?** for every task, not just a changed-stage summary. Also display the mandatory three-column **Status | Meaning | Can proceed to production?** key. Show a short **Delta** section stating which task IDs changed, old status -> new status, and the direct evidence.
5. **Show counts** of PASS, QA_REUSED, PENDING, BLOCKED, REVIEW, FAILED, NOT_APPLICABLE; totals must equal 34. Maintain a separate overall **Production Release = BLOCKED** gate while any mandatory closure/approval remains outstanding. Do not call a QA_REUSED or PASS item production-ready by itself.
6. **Choose exactly one next eligible action** in dependency order: recover target/daemon -> validate DB Stage 1 -> approve source/tenant map Stage 2 -> implement/test permanent read-only adapter Stage 3 -> security/backup/rollback Stage 4 -> scoped candidate tests -> controlled release -> live acceptance. When an earlier blocker remains, the next action must resolve it, not skip ahead.
7. **Provide the next stage's safe runnable command** where supported, with expected output and STOP conditions. For stages requiring owner/DBA/security approvals, produce only a review/intake command or checklist; no automatic production write, release, migration or privilege escalation. Do not ask the user to manually select a next stage after a successful check.
8. **If failure occurs**, keep the exact failed stage open, provide a minimal read-only diagnosis and rerun instruction, and do not advance. Missing or contradictory terminal evidence => REVIEW or BLOCKED, never PASS.
9. **Synchronize** the reviewed statuses to this GitHub register only when GitHub tools are available and changes are explicitly grounded; do not fabricate timestamps, AWS tests, command execution or PASS. When editing the register, preserve full 34 rows and record a compact change history without secrets.
10. **No background execution**. Stages proceed in the current chat based on new terminal output; there is no unattended AWS process or auto-release unless an independently approved automation is explicitly configured.

## Special safety and evidence rules

- Shell `echo FINANCIAL_APPLY=LOCKED`, `DATABASE_WRITES=NONE` or `QA=PASS` is a script declaration, not independent proof of the underlying platform or absence of writes.
- A Docker `NOT_FOUND` may be wrong host/context/permission; distinguish before treating a service as absent.
- Separate R31 **financial release** from B12.6 **personal-browser release**; B12.5 remains single-master, not automatically multi-location employee approved.
- Stage 1 schema requires current AWS catalog evidence plus reviewed schema contract; metadata presence alone does not certify tenant enforcement or schemas.
- Historical QA can be reused only with exact pinned source/image/environment/contract parity and named scope; changed auth or DB boundaries require new tests.
- Preserve original Caddy routing, Pipeline route, secrets mounts, source checkout changes, database backups, and rollback image. No `docker prune`, `git reset --hard`, `git clean -fd`, blanket compose up/down, or schema `ALTER` in these gates.
- **Financial Apply LOCKED. Production release BLOCKED.** No financial database writes, tenant-wide RLS flag, credential change, new public DB ports, new permanent containers or in-place traffic switch without approvals.

## Stage dependencies

- #1–5 unlock #6 and scoped QA; #8–10 must precede #11–13; #17–18 must precede #19–22; #14, #23, #30–31 must precede any release decision.
- #32 requires positive, **current** release-specific security/DB/rollback evidence. #33 needs formal approval and verified replacement target. #34 only becomes executable after #33.
- No write or financial Apply is unlocked by any 34-task checklist status alone.

## Updating this board

On every incoming terminal report, fill all task rows with the current status, its required closure meaning, and the explicitly evaluated production eligibility; add a dated evidence delta. Do not rewrite historical PASS to unverified statuses without noting source/target drift, and never fill a report with guessed measurements.
