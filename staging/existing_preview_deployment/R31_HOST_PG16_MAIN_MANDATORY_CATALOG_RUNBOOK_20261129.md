# R31 — Existing Host PostgreSQL 16 Main: One Mandatory Catalog Check

Date: 2026-11-29 IST
Scope: central finance **read-only data-source location and metadata only**.
No new database, domain, temporary deployment, secret, permission grant, route or financial row access.

## Recovered authoritative earlier setup (not reconfirmed today)

Earlier AWS operator records reported:
- Lightsail host: `ip-172-26-4-45`.
- PostgreSQL 16 **host-installed** cluster `main`, port `5432`, using Unix socket `/var/run/postgresql`; data directory `/var/lib/postgresql/16/main`.
- Existing central database `sbi_reconciliation_main`.
- The restricted report-login role `sbi_pr129_report_login` previously authenticated successfully through the local PostgreSQL socket in a separately isolated PostgreSQL 16 client; SELECT rights were reported and financial writes denied.
- The QA-only Docker container `sbi-synthetic-postgres-38-31` was never the main database and must not be used as one.

The 2026-11-29 user-reported Docker-only discovery:
```text
Ran 6 tests in 0.001s
OK
R31_PG_SOURCE_PINNED_AND_LOCKS=PASS
R31_PG_SOURCE_LOGIN_CLIENT_METADATA=ABSENT_IN_CURRENT_LOGIN
R31_PG_SOURCE_LOCAL_NON_QA_POSTGRES_IMAGE_COUNT=0
R31_PG_SOURCE_MAIN_DATABASE_LOCATION=NOT_VERIFIED
R31_PG_SOURCE_AUTHORIZED_REPORT_ROLE_SESSION=NOT_TESTED
R31_PG_SOURCE_MAIN_FINANCIAL_SCHEMA=NOT_TESTED
R31_PG_SOURCE_EMPLOYEE_OWNER_RLS=NOT_TESTED
R31_PG_SOURCE_DATA_MIGRATION=NONE
R31_PG_SOURCE_AWS_DEPLOYMENT=NOT_PERFORMED
R31_PG_SOURCE_FINANCIAL_APPLY=LOCKED
R31_PG_SOURCE_PRODUCTION_RELEASE=BLOCKED
```
does not contradict a host-installed local PostgreSQL service. A Docker-only scan cannot detect it.

## This targeted source (and no historical reruns)

`verify_r31_host_postgres_main_catalog_readonly.py` is a single short necessary host-level check. It:
1. Requires the exact, clean SHA-pinned Git worktree and the existing canonical URL and finance-lock policy.
2. Reads `pg_lsclusters -h` (metadata only) to confirm that *existing* PostgreSQL 16 `main` is online on port 5432.
3. Connects **only** to local Unix socket `/var/run/postgresql` as existing host `postgres` user to exact `sbi_reconciliation_main`, using `BEGIN READ ONLY; ... ROLLBACK;`. No password or new connection string.
4. Reads **only pg_catalog metadata** to count the existence/SELECT privileges for summary objects `invoice_financial_summary` and `payment_financial_summary`, restricted login status, membership in `sbi_report_reader`, lack of WRITE privileges, and presence of any owner-key column names. It reads no table data or UID values.
5. Reports fixed redacted statuses and counts only. No Docker inspect environment, banking data, passwords, schema columns beyond aggregate counts or original PostgreSQL error text.
6. Reports employee-specific RLS as **NOT VERIFIED** even if metadata shows owner columns or RLS flags. Does not treat a reporting role as automatically safe for multiple employees; tenant isolation is still a separate prerequisite.

If main database/table names do not match, it **fails closed** without changing anything. An absent summary table is not evidence the database is empty or missing; it is an unresolved source contract. The main database should NOT be populated with synthetic payment rows just to make this query pass.

## Before any future permanent app access

- Require an actual, reviewed tenant ownership/authorization contract on the **central finance database**. The existing `sbi_report_reader` might read shared summaries; exposing it directly to two employees would be unsafe without proven filtering.
- The current login container has neither the new permanent feature deployed nor `SBI_PAYMENT_EVIDENCE_DIR` nor central PostgreSQL config. An isolated metadata check does NOT change that.
- Read-only catalog source checks are preparation only; any permanent integration must be designed and explicitly authorized, then tested with two real authenticated users before live access.
- Keep the original AWS image/Caddy baseline and rollback ownership. No production Apply, write permissions or deployment.

## Current status

```text
R31_EARLIER_CENTRAL_POSTGRES_LOCATION=HOST_PG16_MAIN_LOCAL_SOCKET
R31_CURRENT_HOST_CENTRAL_MAIN=NOT_YET_RECHECKED
R31_CENTRAL_PG_FINANCE_SUMMARY_CATALOG=NOT_YET_RECHECKED
R31_CENTRAL_FINANCE_REPORT_READER_TENANT_RLS=NOT_VERIFIED
R31_CURRENT_LOGIN_TO_CENTRAL_PG=NOT_CONFIGURED
R31_PERMANENT_DEPLOYMENT=NOT_AUTHORIZED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
