# R31 — Mandatory Secure Database Status Connection / Permanent In-Place Release Approval

Date: 2026-11-29 IST. STATUS: **SECURITY IMPLEMENTATION PREPARED — DEPLOYMENT NOT APPROVED OR EXECUTED**.

## Owner-approved scope (not runtime change authorization)

- Existing AWS Lightsail host; existing Firebase session, existing Caddy and exact canonical origin `https://sbi-preview.13-232-241-221.sslip.io`.
- Permanent feature, **no temporary application deployment**; no purchased domain or new external platform.
- Feature only: admin's visual Database Status page at `/control-tower/database-status` and restricted API `/control-tower/api/database-status`.
- No invoice/payment rows, allocations, reconciliation execution, GST report, credit-note update, financial Apply, or direct employee financial report exposure.
- Reuse earlier Firebase, RLS catalogue, source tests, Caddy fingerprint, PostgreSQL16 main and rollback-image evidence; no unnecessary historical QA reruns.

## Security finding and mandatory correction

The prior admin-status source proposed mounting credentials for `sbi_pr129_report_login` into the externally reachable login process. That role has SELECT access to two **shared security-definer finance summary views** with no verified Firebase employee tenant isolation. **It is not the least-privilege identity for a status-only page. Do not mount it for this purpose.**

The revised default-OFF source uses a dedicated intended metadata-only login `sbi_r31_dbstatus_login`. At runtime the status route checks via `pg_catalog` that this login is not superuser/BYPASSRLS/CREATEDB/CREATEROLE/REPLICATION, has NO membership in other roles, has no effective SELECT on any non-system table/view/foreign table, no INSERT/UPDATE/DELETE/TRUNCATE grants, no CREATE on business schemas or database, and exactly two named finance summary objects remain visible in `pg_catalog`. All checks are inside `BEGIN TRANSACTION READ ONLY` with statement/lock timeouts; failure gives a generic 503 rather than fake CONNECTED.

The page is accessible only after verified Firebase session with active `dil_dashboard=true` and `dil_admin=true`. The feature flag is default OFF, non-GET methods and client-supplied identity fields are denied. A hash-pinned CSP replaces unsafe-inline scripts/styles. It stays behind Caddy's unchanged `/control-tower/*` authenticated routing. The source image contains no DB password, socket mount or finance engine writer.

**No dedicated login has been created by this branch.** The role name is an intended new authorization boundary. A DBA must check the role preflight and independently authorize any role/password creation. If the role is already present with different grants, stop; do not reuse it without reconciliation. No passwords or full PostgreSQL DSNs may be shared in ChatGPT or GitHub.

## Reuse evidence already reported PASS — do not rerun

- Admin visual source originally 11/11 offline tests PASS; **this is scoped to the older broad-report-login code**. The new metadata-only role and CSP change require only targeted tests on the changed module.
- Existing PostgreSQL16 main on host socket, `sbi_reconciliation_main`, 2 summary views of 7/6 columns, shared reader's 2/2 SELECT and zero DML grants: PASS operator-reported.
- Running original login container image `sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5` remains rollback candidate per earlier metadata check; not an executed rollback.
- R31 Firebase two approved users, owner-scoped isolated QA role catalog checks, source isolation mocked tests and existing Caddy fingerprint PASSED in original scopes. These do NOT prove live admin status feature.

## Exact remaining approval gates (no optional broker requirement)

**G1 — Database status role privilege proof:** Run read-only `r31_dbstatus_metadata_only_role_preflight.sql` against the existing host PG16 main via stdin. If `role_exists=false`, the DBA/security owner must approve a dedicated status-only PostgreSQL LOGIN with NOINHERIT and no business data/read/write/DDL privileges, and an independently generated private authentication secret. Privilege proof must be repeated **only after that approved role/security change**, not as a broad QA replay. The old `sbi_pr129_report_login` must NOT be the login image secret.

**G2 — Controlled socket and credential boundary:** Independent security owner must approve exactly how the permanent login process reaches only the local PG socket using the dedicated role. Existing public ports remain unchanged; do not grant a public PostgreSQL port. File must be operator-mounted read-only as one direct `/run/secrets/` entry, privately readable by process UID10001, never in Docker image/compose file/GitHub/log output. Review the host PostgreSQL socket authentication and pg_hba settings without printing credentials. Confirm rootless/nonprivileged read-only image and no QA database credentials/networks.

**G3 — Permanent rollback and release authority:** Operator reviews pinned source SHA, Docker image digest, original login image and exact Caddy config fingerprint, immutable Firebase session middleware, no enabled QA broad flags, and a concrete in-place rollback owner/command. Only explicitly approved permanent in-place image replacement may set `SBI_R31_DB_STATUS_ENABLED=admin-readonly-metadata-v1`. Existing hostname must remain unchanged. This document alone does NOT authorize deployment.

**G4 — Narrow real HTTPS acceptance after deployment:** Authorized real Firebase administrator sees `connected=true` only from an actual PostgreSQL `pg_catalog` query and metadata-only privileges. Real non-admin/anonymous employee cannot read the page/API; methods other than GET fail; socket/role loss reports `connected=false`. Verify financial lock flags, no financial data, unchanged Caddy baseline. The separate employee A/B finance-row isolation remains a BLOCKER for employee finance reporting but **is not part of admin-only metadata status acceptance**.

## Separate and still blocked

- `sbi.invoice_financial_summary` and `sbi.payment_financial_summary` are `security_invoker=false` views without confirmed per-employee row-level isolation. **Do not expose their data to general staff**.
- Current login does NOT have central PostgreSQL socket or credentials configured, and has not received the revised image.
- Do not create a new SQLite database or add payment fixtures to make a status page show success.

## Status

```text
R31_DB_STATUS_SECURITY_SOURCE=HARDENED_CANDIDATE_ONLY
R31_DB_STATUS_DEDICATED_PG_ROLE=NOT_YET_VERIFIED_OR_PROVISIONED
R31_DB_STATUS_RUNTIME_SOCKET_SECRET=NOT_AUTHORIZED
R31_DB_STATUS_PINNED_SECURITY_TESTS=NOT_YET_RUN_ON_REVISED_SOURCE
R31_DB_STATUS_RELEASE_APPROVAL=PENDING_INDEPENDENT_REVIEW
R31_DB_STATUS_PERMANENT_DEPLOYMENT=NOT_PERFORMED
R31_EMPLOYEE_FINANCE_DATA_ACCESS=BLOCKED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

## Hardening extension — necessary metadata-only boundary

The role verification also explicitly checks for any column-level SELECT/UPDATE grants, business-sequence USAGE/SELECT grants, and executable SECURITY DEFINER functions in non-system schemas. A status-only connection is refused if any of these are effective, or if the role inherits memberships. If existing PUBLIC/schema privileges make this fail, the DBA must review them; do not silently waive the check or change legacy financial grants.

The permanent release-candidate Dockerfile was reduced to omit old `r31_db_r31_owner_source_adapter.py` (including its QA write method), `r31_db_r31_owner_report_adapter.py`, and its QA-only SQL report contract. The app now refuses to boot with the new admin-status feature enabled alongside any broad R31 staging/QA or unconfigured SQLite source flag.

These are security-sensitive source changes after the earlier 11/11 offline operator PASS. The earlier PASS is retained, but acceptance of the **revised** source requires only the focused revised security test file. No real Firebase/PG credentials are required to run offline tests.

## Next one-time read-only role discovery

Use `r31_dbstatus_metadata_only_role_preflight.sql` under an already approved host `postgres` local-socket session, inside `BEGIN TRANSACTION READ ONLY`. This query reports only fixed booleans/counts about `sbi_r31_dbstatus_login` and cannot create/alter roles or view financial data. If it returns `role_exists=false`, retain `R31_DBSTATUS_ROLE_PROVISIONING=PENDING_DBA_APPROVAL`. Do not fabricate an existing role or assign the overbroad `sbi_pr129_report_login` to the application.

`R31_DBSTATUS_ROLE_SECURITY_SCOPE=NO_BUSINESS_TABLE_COLUMN_SEQUENCE_OR_DEFINER_ACCESS`
`R31_DBSTATUS_METADATA_ONLY_ROLE=NOT_YET_VERIFIED`
`R31_DBSTATUS_STAGING_AND_UNCONFIGURED_SQLITE_FLAGS=BLOCKED_AT_APP_STARTUP`
`R31_DBSTATUS_DEPLOYMENT=NOT_PERFORMED`
