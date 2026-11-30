# B12.6 — In-place replacement target and database management gate

**Status:** PRE-DEPLOYMENT; no AWS rollout performed. **Source branch:** `feature/b12-6-inplace-readonly-gate-20261130`.

## Start here — Identify the replacement target (B12.6.2)

The historical existing-URL Reports upstream is `sbi-reports-main-6d320a1d0368:8080` behind `aws_lightsail-caddy-1`, with prior image `sbi-reporting-main:6d320a1d0368` (source `1d3139b32949a9bb83ee2191858a12275220ca3b`). These values are **historical references, not verified live targets**. The earlier user's AWS command reported all three of the Reports container, Caddy and B11.5 QA base image absent from its selected Docker daemon. Therefore **STOP until the correct AWS host/daemon is established**.

The existing Caddy configuration has multiple routes/upstreams; preserve the legacy Pipeline route. Never replace it with the old compose file, never run the old blue-green script, and never overwrite a locally modified Caddyfile or `.env`.

Run `b12_6_identify_replacement_and_db_readonly.sh` after the B12.6.1A discovery. It reports runtime and database *metadata* only and does not read passwords or execute any write. If the image cannot be located, the target stays UNCONFIRMED.

## Database management tasks included in the same release gate

| Gate | Database task | Reuse / new proof | Blocking decision |
| --- | --- | --- | --- |
| DB-1 identity | Distinguish Ubuntu host PostgreSQL 16/main from Docker QA/test databases, identify actual DB host of replacement process | Reuse U5J.19/20 central PG inventory only with host match | No DB host guesswork |
| DB-2 database separation | Confirm `sbi_reconciliation_main` and `sbi_reconciliation_staging`; no QA data pointed at main | Reuse central PG identity, verify current host metadata | Any conflict blocks |
| DB-3 access | Confirm `sbi_pr129_report_login` can only read approved schemas; no CREATE, UPDATE, INSERT, DELETE, DDL, replication or escalation | Reuse U5J.21 role audit; requires runtime recheck and authenticated reader test | Reader credentials and host must be approved; never publish or print secrets |
| DB-4 application wiring | Identify application-side DB environment variable **names only**, runtime mount count, network and exact read-only adapter; compare before/after release | New mapping evidence (B12.6) | Do not connect on unverified assumptions |
| DB-5 tenant isolation | Map Firebase owner identity to DB tenant scope with least privilege; verify two-owner isolation if employee access is in scope | Reuse R31 QA; redo changed runtime boundary tests | Do not enable broad RLS feature flags or expose QA routes |
| DB-6 data-source contract | Verify approved SBI SOL master and certified invoice/payment source; compare report schema and values against certified snapshot | Reuse approved 53/18 column QA, repeat runtime-bound contracts | Missing source returns 503; no fabricated data |
| DB-7 backup / restore | Check existing backup schedules, S3 parity, retention and restoration evidence; preserve pre-deployment DB restore point and original image | Reuse U5J/central PG backup evidence only if timestamp/current target validated | No restore, deletion or backup configuration changes in B12.6 |
| DB-8 migration / rollback | Schema migration plan must have backup, compatibility, rollback and explicit independent approval; current B12.6 **does no migration** | New written rollout evidence required | No migration and no financial write by default |
| DB-9 post-swap audit | Prove all application DB reads use approved read-only adapter, session isolation, report parity, unchanged DB counts and no unexpected writes | Run when actual release is approved | In-place traffic switch not authorized until all release gates pass |

**Read-only metadata are not sufficient** to certify the report-role password, mount security, backup recoverability, production readiness or financial engine. No SQL read test is silently performed with production credentials.

## Reconciliation Engine — outstanding R31 stages (integrated)

The full engine **does not become live** merely because the B12.6 Personal Browser UI is replaced. The original R31 combined stage statuses must be preserved:

| R31 stage | Included task | Last supported state |
| --- | --- | --- |
| **1. Complete AWS schema verification** | Compare actual central PostgreSQL main/staging identities, catalog columns/constraints, owner-scoping and global SHA uniqueness with approved contracts; verify reader privileges | `PENDING_AWS_READONLY_SCHEMA_CHECK` |
| **2. Source and employee authorization** | Independently approve invoice/payment/SOL source, cutoff and Firebase employee-to-branch/tenant record mappings | `BLOCKED_EMPLOYEE_MAPPING_AND_SOURCE_APPROVAL` |
| **3. Permanent central PostgreSQL adapter** | Implement and verify the production-bound least-privilege, Firebase-verified read-only engine/database adapter and report parity | `BLOCKED_PERMANENT_CENTRAL_PG_ADAPTER_NOT_IMPLEMENTED` |
| **4. Security and rollback approval** | Complete exact runtime owner isolation, HTTPS/session, backup/recovery and independently approved in-place replacement/rollback | `BLOCKED_SECURITY_CHANGE_AND_ROLLBACK_NOT_APPROVED` |

**Full detailed task register:** `B12_6_R31_RECONCILIATION_ENGINE_REMAINING_STAGES.md`.
**Stage 1 metadata-only probe:** `b12_6_r31_stage1_aws_schema_readonly.sh`. It is read-only, requires authorized host PostgreSQL peer access, is NOT a complete schema certification, and must be run only on the independently identified correct AWS host. Its output cannot override the four pending stage statuses without independent review.

**Deferred financial-engine release:** independently certify v2.51/v2.39 allocation rules, same-SOL waterfall, TDS HALF_UP, SBISA/SOL exceptions, source and invoice exclusions, duplicate/credit-note conflict controls, audit/idempotency, and the **23 Nov 2026 IST** new-transactions-only cutoff before any financial Apply. The R31.12 financial integration quarantine is **not lifted** by adding this checklist.

**Sequence:** first B12.6.1–2 target discovery, then R31 Stage 1 read-only schema evidence, then Stage 2 approval, Stage 3 adapter implementation/QA (only when separately authorized), Stage 4 security/rollback signoff, and only then any approved release. Reuse past R31/U5J QA with exact provenance; rerun only changed boundary tests.

## Mandatory rule — populate all tasks after every terminal report

**Track all 34 checkpoints** in [B12_6_34_TASK_PROGRESS_REGISTER.md](B12_6_34_TASK_PROGRESS_REGISTER.md).

After **every** AWS terminal output supplied in this conversation: (1) identify stage/host/exit status and evaluate real evidence; (2) update the **complete 34-row taskboard**, preserving prior verified results; (3) show changed task statuses and counts totaling 34; (4) identify blockers and give the **next eligible stage and safe executable command** without asking the operator to reselect; (5) advance only after the prior gate is independently verified as PASS or properly matched historical QA. A failure or partial report triggers a read-only diagnostic for that same stage, **not** a skip or release.

GitHub taskboard updates require reviewed evidence; no terminal output is automatically executed on AWS. Database migrations, live traffic swaps, financial writes and role/security changes still require their own approvals. Do not interpret printed `echo` safety labels as evidence that the database was unchanged.

## B12.6 + R31 combined test mode (read-only)

**Combined entrypoint:** `b12_6_r31_combined_readonly_gate.sh`.

One operator invocation runs these already prepared source checks in strict order using a fixed source commit (`cc07c8ad78e684458133aacc0a16a07cb3fcf57b`):

1. `B12.6.1A` current AWS Docker runtime, original Reports/Caddy, QA base image and anonymous HTTPS login.
2. `B12.6.2` exact Reports image/mount metadata, PostgreSQL main/staging and report role *catalog* metadata, backup timer **names only**.
3. `R31 Stage 1` PostgreSQL schema catalog metadata in `BEGIN TRANSACTION READ ONLY`; owner-column and source-hash index candidates are reported for manual approval.

The script downloads every child script from one pinned SHA to a temporary protected directory, validates `bash -n`, runs sequentially and **fails closed** on a missing/mismatched runtime, role or untrusted prerequisite. A child script's green exit is verified against required output lines. The temporary scripts/logs are removed on completion.

**Combined PASS means preflight discovery only**, not full schema certification, authenticated report-role connection, actual backup restore, tenant isolation, QA regression or live deployment. Historical QA is **not rerun** and is still `QA_REUSE_PROVENANCE=NOT_VERIFIED` until SHA/image/source/contract parity is established.

After the operator shares the combined output, refresh **all 34 task statuses** and choose the next eligible stage (typically compare observed schema with approved contract). Missing or contradictory evidence blocks advancement. Do not build an image, migrate the database, enable financial Apply or switch the SSLIP route on the basis of this combined test.

## After the combined pass — R31 Stage 1B

Operator terminal decision reported `COMBINED_READONLY_DISCOVERY=PASS`, `R31_STAGE1_FULL_SCHEMA_CERTIFICATION=REVIEW_REQUIRED`, historical QA reused `0`, and `B12_6_COMBINED_EXIT=0`. This is not full schema certification or financial production release.

**Next safe evidence script:** `b12_6_r31_schema_binding_readonly.sh` inventories source HEAD, changed-path count, exact Reports image ID/mount count, only app database environment variable **names**, and read-only PostgreSQL **catalog structure** for key financial/evidence relations. It runs no credential login, transactions on financial rows, migration, AWS/Caddy modifications, or deploy.

The catalog evidence must be reviewed against the **approved** schema contract; never auto-infer missing owner columns or alter source-hash constraints. If the approved contract is not available, keep Stage 1 `REVIEW` and continue only with approval/intake steps. Additional read-only source/QA/hash matching is required before candidate build or traffic switch.

## Stage 1B retest accepted; Stage 1C schema-scope inspection pending

Operator screenshot dated 2026-11-30 shows `R31_STAGE1B_RETEST_EXIT=0` and `R31_STAGE1B_CATALOG_STRUCTURE=COLLECTED`. Report-reader catalog flags indicate LOGIN true, BYPASSRLS false and CREATEDB false, but **not** authenticated read-only login. PostgreSQL 16 source views/tables were found, including `sbi.invoice_financial_summary`, `sbi.payment_financial_summary`, `sbi.payment_source_rows` and `sbi.payments`.

The selected owner-column inspection did not emit `owner_uid`, `owner_id` or `tenant_id` for `import_batches`, `payment_source_rows`, `payments`. The named unique source-hash key needs its actual columns verified before claiming owner-scoped or global deduplication. The latest status is **R31 Stage 1 REVIEW**, not schema certification PASS; permanent adapter remains blocked.

**Next read-only script:** `b12_6_r31_stage1c_schema_scope_readonly.sh`. It emits explicit YES/NO for selected owner columns, table RLS flags and actual index key columns within an explicit read-only transaction; no financial data values, SQL mutation or migration. Send the output to DBA/engineering review against the approved contract. Do not enable multi-employee access or automatic financial writes on the strength of a metadata check.

## Deployment separation

1. **B12.6.1A:** current Docker daemon and Git checkout identity. Read-only.
2. **B12.6.2:** Identify replacement target **and database management dependencies**. Read-only, script included.
3. **B12.6.3:** verify pinned QA base image and compile build candidate on correct host, with no traffic switch.
4. **B12.6.4–6:** reuse historical QA by matching source revision, image digest, interface and environment; retest changed auth, DB-adapter, reports and restricted methods.
5. **B12.6.7:** independent approval, original container/image and mounts preserved, explicit rollback owner/steps, controlled in-place service replacement.
6. **B12.6.8:** browser/auth/API/DB isolation smoke checks, negative writes, independent rollback acceptance.

## Immutable rules

- Financial Apply LOCKED; production release BLOCKED until specifically approved.
- No client financial writes, reconciliation Apply, invoice/credit-note finalization, SQL migrations, permission changes, new databases, new public DB ports or log dumps.
- No new permanent container or domain; preserve SSLIP hostname and current Caddy upstream mapping.
- `staging/aws_lightsail/.env`, passwords, tokens, cookies and DB records never committed to GitHub or pasted into chat.
- Historical PASS evidence is reusable **only when** provenance, source/image and environment/contract parity are verified; the current runtime mismatch makes unconditional reuse invalid.

## Completion criteria for this stage

`TARGET_FOUND=YES` is not enough. Record verified target container ID/image digest, source commit, proxy upstream and networks (without secrets), DB host identity and main/staging separation, read-only role test, backup/restore evidence, candidate binding configuration and rollback. Until then, **B12.6 deployment is blocked**.
