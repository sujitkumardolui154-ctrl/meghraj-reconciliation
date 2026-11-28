# R31 — Next Minimal Stage 2 Step: Central Summary Schema Contract

Date: 2026-11-29 IST. **NO DEPLOYMENT, NO QA FIXTURES, NO DATABASE WRITES.**

## Existing operator results now accepted and reusable

- Host-installed PostgreSQL 16 `main` cluster is online on 5432 and `sbi_reconciliation_main` is available via local PostgreSQL socket.
- Existing restricted read-only report login `sbi_pr129_report_login` and membership in `sbi_report_reader` verified.
- Exactly two summary objects named `invoice_financial_summary` and `payment_financial_summary` are SELECT-able by the reporting login, with zero direct INSERT/UPDATE/DELETE/TRUNCATE grants on them.
- Neither object has FORCE RLS flagged, and neither had any recognized owner/tenant key column names (`owner_uid`,`tenant_id`,`organization_id`,`organisation_id`). This does not prove no tenant model exists elsewhere; it means **per-employee isolation has NOT been proved on the selected objects**.
- Existing application login has no central PostgreSQL connection config, no approved permanent deployment, and no configured SQLite source evidence directory. Previous R31 Firebase and QA PostgreSQL A/B tests remain separate and are not replayed.

## ONE necessary metadata step

Run only `r31_central_summary_schema_metadata_only.sql` against the **same host** using the previously verified local socket and host postgres account. It is a pinned SQL source file with `BEGIN TRANSACTION READ ONLY`, an exact central database/role/PG16 guard and `ROLLBACK`.

It returns **only metadata**: schema name, whether each object is a table/view/materialized view, enabled/forced RLS flags, `security_invoker` metadata for views, whether the existing report login has SELECT, column count, column names and data types. It never SELECTs a financial source table or reads bank payment/invoice rows. No role grants, row modifications, Docker network attachments, application deployment or changes to the login's environment.

Do not run if any file commit mismatch or target database guard fails; stop on `STOP_R31_...` errors. The source query's output may contain schema details but **never passwords, tokens, employee UID values, customer rows or financial amounts**.

## Decision after schema metadata is known

1. Determine which column(s) can establish an *approved* employee-to-record authorization relationship, if any. Branch/SOL alone cannot be treated as a user identity without an approved mapping.
2. If neither object supports employee-scoped access and no protected, verified join/mapping exists, **do not publish them to employees through the shared reporting login**. Plan a separate authorized read-only tenant view/API after verifying the correct source schema, or restrict these summaries to specifically authorized admins while employee-facing data remains disabled.
3. Design a permanent same-Lightsail read-only adapter only after the exact authorized source contract is proven. The previous SQLite API does not magically connect central PostgreSQL, and the isolated QA adapter must not be repointed to financial main.
4. Then independently approve the necessary login-to-database trust boundary and rollback before any permanent deployment. Verify actual HTTPS A/B own-only access in the approved final release. No temporary app deployment.

## Already-passed tests retained

- Stage 1 source API 14/14 targeted cases passed across two runs (13 earlier + corrected import assertion).
- Stage 2 read-only security/rollback offline 8/8 PASS; missing existing private SQLite ledger setting is a known blocker.
- Central PostgreSQL discovery offline 6/6 PASS; running login had no central PG configuration.
- Host PG16 main central reporting/catalog check PASS as reported by operator; do not rerun it.
- Earlier Firebase two-owner sign-in, isolated QA PG RLS catalogue and AWS login/Caddy fingerprint remain reusable within their tested scope.

## Explicit status

`R31_HOST_CENTRAL_PG_CATALOG=PASS_OPERATOR_REPORTED`
`R31_CENTRAL_SUMMARY_SCHEMA_COLUMNS=NOT_YET_CHECKED`
`R31_EMPLOYEE_TO_FINANCIAL_RECORD_MAPPING=NOT_APPROVED`
`R31_CENTRAL_SUMMARY_PER_EMPLOYEE_RLS=NOT_VERIFIED`
`R31_APP_TO_CENTRAL_POSTGRES_CONNECTION=NOT_CONFIGURED`
`R31_PERMANENT_APPLICATION_DEPLOYMENT=NOT_AUTHORIZED`
`FINANCIAL_APPLY=LOCKED`
`PRODUCTION_RELEASE=BLOCKED`
