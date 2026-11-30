# B12.6 + R31 — Reconciliation Engine remaining work from Stage 1

**Scope:** add the previously deferred reconciliation-engine integration tasks to the existing AWS SSLIP in-place release plan. **Planning/source-only and readonly inspection are authorized; R31.12 financial integration stays quarantined.** No production Apply, financial DB writes, schema migrations, new permanent containers or traffic replacement are authorized by this document.

**Original combined evidence (2026-11-28):**
- `R31_COMBINED_STAGE1_SCHEMA=PENDING_AWS_READONLY_SCHEMA_CHECK`.
- `R31_COMBINED_STAGE2_SOURCE_AUTHORIZATION=BLOCKED_EMPLOYEE_MAPPING_AND_SOURCE_APPROVAL`.
- `R31_COMBINED_STAGE3_PERMANENT_BACKEND=BLOCKED_PERMANENT_CENTRAL_PG_ADAPTER_NOT_IMPLEMENTED`.
- `R31_COMBINED_STAGE4_SECURITY_ROLLBACK=BLOCKED_SECURITY_CHANGE_AND_ROLLBACK_NOT_APPROVED`.
- Eight historical QA evidence packages were designated reusable; no historical QA rerun by that source-only check. This is **not live AWS acceptance**.

## Prerequisite: B12.6 Identify the Replacement Target

1. Resolve the 2026-11-30 AWS Docker mismatch: exact expected `sbi-reports-main-6d320a1d0368`, `aws_lightsail-caddy-1` and B11.5 QA base were **NOT FOUND** in the selected Docker daemon.
2. Identify real host, Docker context/daemon, container image digest, source revision, networks and mounts. The historical target and `sbi_reconciliation_main` database must be independently verified; do not infer they are on the same host.
3. Preserve the modified local Caddyfile, `.env`, current login, Bulk Report, Pipeline upstream, rollback image and DB backup schedule.
4. Use B12.6.1A and `b12_6_identify_replacement_and_db_readonly.sh`; stop if identity fails. No automatic deployment.

## Stage 1 — Complete AWS schema verification (read-only; FIRST REMAINING ENGINE GATE)

**Current:** source-only PASS; AWS target schema check **PENDING**, not complete.

- Confirm verified central PostgreSQL 16 host/cluster and main vs staging DB identities (`sbi_reconciliation_main`, `sbi_reconciliation_staging`), separate from QA Docker PostgreSQL.
- Read **catalog metadata only**, no invoice/payment values: required relations, columns, primary/foreign/unique keys, tenant/owner columns, source SHA dedup scope and existing financial summary surfaces.
- Focus explicitly on historical mismatches: absent owner-scoping columns on `import_batches`, `payment_source_rows` and `payments` and global file-SHA uniqueness that may prevent same source hash across independent owners. **Do not silently fix or relax constraints.**
- Verify report-reader role `sbi_pr129_report_login` (LOGIN, not SUPERUSER/BYPASSRLS/CREATEDB/CREATEROLE; read-only privileges). Authenticated credential test is separate; do not print or retrieve the password.
- Compare current schema with approved schema/ownership contract. Missing or contradictory objects are **REVIEW/BLOCKED**, not PASS. Record catalog-only evidence and exact host/source identity.
- **Prepared inspection:** `b12_6_r31_stage1_aws_schema_readonly.sh` runs only a fixed `BEGIN TRANSACTION READ ONLY` metadata probe under approved local peer access; it is **not an exhaustive schema certification**.
- **Exit criteria:** named DBA/engineering reviewer certifies catalog-to-approved-contract parity or records gaps; no SQL migration, DML or role update.

## Stage 2 — Approve source data and employee-to-record mapping

**Current:** `BLOCKED_EMPLOYEE_MAPPING_AND_SOURCE_APPROVAL`.

- Confirm authoritative invoice, payment and SBI SOL/branch master sources with independent row provenance; immutable original invoice and bank evidence, including payment `PAYMNENT` Column I and preserved bank Columns A:L; exclude Invoice Details Column S non-blank as previously approved.
- Use verified proper Client Name/SOL, SBISA SOL `1` exceptions and quarantined ambiguous/missing/conflicting SOL mappings; do not infer owner access from merely matching a branch name.
- Approve owner/employee-to-financial-record mapping (Firebase UID -> allowed tenant/branch/role), including multi-location employee policy. Current B12.5 is **single master owner**, not approved multi-employee access.
- Confirm new-transactions-only cutoff **23 Nov 2026 IST** and prohibit applying historical staging allocations as live settlements.
- Document who approved each source, mapping and correction. Missing original financial evidence or unapproved employee scope means **no financial calculation release**.
- **Exit criteria:** signed source and mapping approvals, least-privilege access specification and independent conflicting/blank-SOL quarantine.

## Stage 3 — Implement and verify permanent central PostgreSQL backend adapter

**Current:** `BLOCKED_PERMANENT_CENTRAL_PG_ADAPTER_NOT_IMPLEMENTED`.

- Design, review and separately approve an exact read-only application adapter for existing central PostgreSQL; verify server-side Firebase session UID, secure role bindings, per-request DB context, query isolation and NO cross-owner read.
- Do not enable broad RLS runtime flags or expose private QA/financial write endpoints through public SSLIP; preserve existing Reports/Bulk Report contracts.
- Implement only after resolving Stage 1 schema incompatibilities and Stage 2 source/employee approvals. Owner-scoped schema changes require a *separate* DBA-approved migration/rollback ticket; **B12.6 does no migration**.
- Confirm external reporting: 53-column original source and 18-column report contracts, SOL-wise payment status, invoice/GST preview source integrity and fail-closed 503 on unconnected data.
- Run bounded source/adapter regression with same-source/image provenance as existing R31/U5J evidence. Reuse unchanged QA; rerun changed connection/identity boundaries, no finance writes.
- **Exit criteria:** pinned adapter code and image, restricted authenticated read-only connection evidence, employee isolation, correct report/source contracts, and negative write tests.

## Stage 4 — Security, backup and rollback approval

**Current:** `BLOCKED_SECURITY_CHANGE_AND_ROLLBACK_NOT_APPROVED`.

- Confirm exact replacement upstream, image/mount/network parity, trusted SSLIP TLS, Firebase session/cookie/CSRF negatives, rejected cross-owner access, and no PostgreSQL public ports.
- Preserve current existing-URL routing, original report container image, local Caddy modifications, credential mounts, main/staging separation, backup/S3 evidence and an independently reviewed rollback sequence.
- Real two-owner HTTPS/session and DB isolation acceptance is required **if** multi-employee access is released. Private mTLS/domain/PKI gates previously not approved remain separate, and must not be bypassed or declared passed because design tests passed.
- Collect release owner, DBA, IAM/network/security and rollback approvals for precisely scoped changes. Do not assume IAM access or domain control.
- **Exit criteria:** explicit authorization and witnessed rollback/acceptance; no automatic cutover from a PASS on synthetic/offline QA.

## Reconciliation-engine functional gate after Stages 1–4

**This is not completed merely by B12.6 Personal Browser deployment.** For the eventual financial engine, separately certify against approved v2.51/v2.39 rules:

- Exact invoice/SOL/customer identity, original transaction traceability, source month and selected invoice exclusions.
- Same-SOL full/partial waterfall allocations, duplicate invoice/multistage/credit-note conflict quarantine, SBISA, contradictory narration, 180-day eligibility, nearest-dominant DNM-01 and recency; preserve protected prior allocations.
- TDS 0/1/2/3% of taxable value using Decimal HALF_UP; no write-off and no invented settlement on unmatched amounts.
- New-only intake cutoff, independent row-by-row oracle, financial totals and counterexamples; compare source-only and certified Reports. Provisional allocations are not production writes.
- Zero unauthorized writes, idempotent replay, concurrent/double-allocation controls, audit trail, explicit human approval for exceptions, controlled backup/recovery and final financial-release authorization.
- **R31.12 reconciliation integration is still quarantined:** this document records the pending implementation/verification plan; it does not unpause development, authorize data migration or enable reconciliation Apply.

## Execution order / evidence reuse rules

| Order | Release gate | Existing QA to reuse | New production-bound proof | Status |
| --- | --- | --- | --- | --- |
| 0 | B12.6 runtime/target discovery | B12.4R/B11.5 inventory, U5J runtime metadata | Correct AWS host, daemon, image and Caddy upstream | **BLOCKED** on last output |
| 1 | R31 Stage 1 schema | U5J.19-22 central PG/role metadata; DB-R31 catalog QA | Current read-only schema comparison & DBA review | **PENDING** |
| 2 | R31 Stage 2 approvals | Original invoice/SOL mapping and source-only validation | Approved source, tenant/employee-to-branch map | **BLOCKED** |
| 3 | R31 Stage 3 adapter | R31.11 isolated RLS, Firebase and offline adapter QA | Permanent central PG adapter, authenticated runtime read-only/negative tests | **BLOCKED** |
| 4 | R31 Stage 4 security | R31.8–11 targeted unit/HTTPS/security evidence, U5J immutable runtime and backup evidence | Actual release rollback/HTTPS/tenant security/approval | **BLOCKED** |
| 5 | Financial engine release (separate) | R26–R31 synthetic v2.51/v2.39, GST, payment and duplicate QA | Full original-source oracle, financial controls and new release approval | **LOCKED** |

**Hard locks:** `FINANCIAL_APPLY=LOCKED`; `PRODUCTION_RELEASE=BLOCKED`; no schema/apply mutation, financial DML, SQL role changes, public DB ports, credential disclosure, new permanent container or automatic swap. Historical PASS cannot replace a current runtime-bound gate.
