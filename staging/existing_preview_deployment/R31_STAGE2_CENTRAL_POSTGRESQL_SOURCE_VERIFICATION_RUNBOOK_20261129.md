# R31 — Stage 2 Next Mandatory Action: Permanent Central PostgreSQL Data-Source Verification

Date: 2026-11-29 IST  
Status: **SOURCE DISCOVERY PREPARED — NO CENTRAL DATABASE QUERY OR AWS DEPLOYMENT PERFORMED**  
Existing application: https://sbi-preview.13-232-241-221.sslip.io/login

## Why this action is needed

- Operator-confirmed Stage 1 permanent employee payment-source reader: offline 14/14 test cases passed across two focused runs, but the new API remains not deployed.
- Operator-confirmed Stage 2: 8/8 offline tests passed; existing image present and nonprivileged/read-only. Running login has **no** configured `SBI_PAYMENT_EVIDENCE_DIR`; no private SQLite persistence was verified. Consequently that new API cannot yet read a working source on this host.
- Existing `payment_evidence_upload.py` and `payment_received_reports.py` use the same private SQLite setting; neither is evidence of an active central PostgreSQL connection.
- Existing `r31_11_4_runtime_rls_adapter.py` is **dedicated QA PostgreSQL only**. Do not repoint it to `sbi_reconciliation_main`, copy its two synthetic QA passwords into the public login, or claim its QA forced-RLS tests cover live banking data.
- The central PostgreSQL main/staging databases and a restricted read-only reporting role have been planned/provisioned in previous stages; **their current network location, actual summary schema, per-employee access controls and app connectivity still need independent verification**. The present work does not assume they are ready.

## The only two narrow evidence checks

### Check 1 — existing login metadata on Lightsail (safe, no DB access)

Run `verify_r31_central_pg_source_inventory_readonly.py --source-sha <PINNED_COMMIT>` from an exact clean Git worktree. It:
- Lists running local Docker images solely for a PostgreSQL **candidate count**, excluding known isolated QA PostgreSQL names.
- Checks the **names only** of PostgreSQL client settings currently present in the live login container; never prints environment values, database hostnames, passwords, private paths or Docker inspect JSON.
- Pins existing canonical URL, pending deployment and financial locks; does not change container networks, secrets, apps, databases or Caddy.
- Never says a local PG candidate means an authorized finance database. An external PostgreSQL/RDS service will not appear in a Docker inventory.

**A source-inventory PASS means only that the command succeeded and emitted metadata classifications, not that central PostgreSQL is connected.**

### Check 2 — existing approved read-only PostgreSQL session (NOT automatic)

The optional follow-on *metadata* SQL, `r31_central_postgresql_catalog_readonly.sql`, is deliberately restricted to a **pre-existing, independently authorized** PostgreSQL 16 connection where:
- `current_database() = 'sbi_reconciliation_main'`;
- `current_user = session_user = 'sbi_pr129_report_login'`;
- transaction is READ ONLY; restricted LOGIN has no superuser/BYPASSRLS/role-creation flags.

It uses only `pg_catalog` to count whether `invoice_financial_summary` / `payment_financial_summary` objects exist and are SELECT-able, whether those objects incorrectly grant writer privileges, and whether the approved `sbi_report_reader` role is a member. **It never SELECTs financial tables, bank rows, invoices, employee UIDs or payment amounts.** The entire statement is wrapped in `BEGIN TRANSACTION READ ONLY` / `ROLLBACK`.

**Do not execute the catalog script if you do not already have that exact approved read-only connection.** Do not obtain/share passwords, create new DB users, attach private networks or expose ports merely to run the probe. Ask the authorized DBA to run it within their existing read-only report-login session.

Even 2/2 summary relations selectable is **not** proof of per-employee tenant security, RLS enforcement, a usable central reporting schema or live HTTPS integration. Detailed schema mapping and an independent approved tenant-security contract remain necessary before any permanent application connection.

## Decision outcomes

- If the existing login has no PostgreSQL client metadata: classify as **central database application connection NOT CONFIGURED**, not a database outage.
- If source catalog objects are missing or the approved report login cannot SELECT them: **do not build a backend API against guessed financial tables**. The DBA reviews the actual agreed read-only views first.
- If summary objects exist and SELECT access is present: proceed to a separate **source-only** adapter proposal with an exact reviewed schema/tenant binding; no automatic runtime credential or network change.
- Do **not** create an empty SQLite ledger to clear Stage 2. Keep existing source/financial data unchanged.
- The owner requires permanent in-place implementation on existing Lightsail only, not a temporary app deployment. Any future feature rollout is subject to explicit change approval and a rollback owner.

## Reuse prior tests rather than repeat

- 14/14 Stage 1 targeted test cases across two executions.
- 8/8 Stage 2 offline tests.
- Two-person real Firebase login and protected QA identity mapping, within their prior test scope.
- QA PostgreSQL forced-RLS catalogue and earlier isolated-role acceptance.
- Existing image/Caddy read-only baseline and available rollback image.

## Status

```text
R31_STAGE2_EXISTING_RUNTIME_LOGIN_SECURITY=PASS_OPERATOR_REPORTED
R31_STAGE2_PRIVATE_SQLITE_SOURCE=NOT_CONFIGURED
R31_STAGE2_CENTRAL_PG_SOURCE_LOCATION=NOT_VERIFIED
R31_STAGE2_CENTRAL_PG_REPORT_ROLE=NOT_CHECKED_IN_EXISTING_SESSION
R31_STAGE2_CENTRAL_PG_PER_EMPLOYEE_RLS=NOT_VERIFIED
R31_STAGE2_PERMANENT_APP_DATA_ADAPTER=NOT_IMPLEMENTED
R31_STAGE3_PERMANENT_AWS_DEPLOYMENT=NOT_AUTHORIZED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
