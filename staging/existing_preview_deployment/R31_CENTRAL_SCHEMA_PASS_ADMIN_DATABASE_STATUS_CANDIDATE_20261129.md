# R31 — Verified Summary Schema and Permanent Admin Database Status Candidate

Date: 2026-11-29 IST. Operator-provided AWS screenshot recorded. **No AWS deployment or database mutation occurred from this source branch.**

## Real host PostgreSQL schema evidence — passed

The operator reran the exact SHA-pinned READ ONLY PostgreSQL 16 main database catalog query using standard input. The SQL printed:

```text
R31_CENTRAL_SUMMARY_SCHEMA_IDENTITY=PASS_READONLY_POSTGRES16
R31_CENTRAL_SUMMARY_EMPLOYEE_ISOLATION=NOT_ESTABLISHED
R31_CENTRAL_SUMMARY_APP_CONNECTION=NOT_CONFIGURED
R31_CENTRAL_SUMMARY_FINANCIAL_APPLY=LOCKED
R31_CENTRAL_SUMMARY_PRODUCTION_RELEASE=BLOCKED
R31_CENTRAL_SCHEMA_READONLY_QUERY=PASS
```

Two objects were reported by the SQL catalog query, both schema `sbi`, both VIEW (`relkind='v'`), both SELECT-able by restricted `sbi_pr129_report_login`, both `rls_enabled=false`, `rls_forced=false`, `view_security_invoker=false`:

- `sbi.invoice_financial_summary`: `id` uuid, `invoice_number` text, `sol_id` text, `client_name` text, `gross_paise` bigint, `allocated_paise` bigint, `outstanding_paise` bigint (7 columns).
- `sbi.payment_financial_summary`: `id` uuid, `sol_id` text, `bank_date` date, `credit_paise` bigint, `allocated_paise` bigint, `unallocated_paise` bigint (6 columns).

**Security:** Neither view has a recognized per-Firebase-employee owner/tenant column or demonstrated RLS. The restricted report-reader ROLE and SELECT grant DO NOT establish which employee may see which record. Both views are security-definer by default (`security_invoker=false`), and must not be exposed as raw employee-facing financial views without independently reviewed authorization. No SQL view rows, invoice amounts or payment data have been accessed to date through this acceptance.

## New source-only admin Database Status view

`staging/aws_login_v150/r31_admin_database_status_readonly.py` defines two permanent same-app routes only when `SBI_R31_DB_STATUS_ENABLED=admin-readonly-metadata-v1` (default OFF):

- `GET /control-tower/database-status`: visual admin-only page, same existing Firebase protected origin and Caddy `/control-tower/*` login routing.
- `GET /control-tower/api/database-status`: actual backend live connection result; if no DB connection or credential fails, HTTP 503 and `connected:false`, never fake PASS.
- Only verified Firebase `dil_admin=true`, `dil_dashboard=true`, active users; HEAD/OPTIONS/write methods and client-submitted owner/PG-role denied.
- Runtime, if separately approved, must mount a private non-root file at `/run/secrets/` and a restricted **local Unix socket** `/var/run/postgresql` to connect as `sbi_pr129_report_login` to exact database `sbi_reconciliation_main`. **Current AWS login has neither an approved socket/secret mount nor this new code or flag.**
- The probe starts `BEGIN TRANSACTION READ ONLY`, checks only `pg_catalog` metadata for summary object count, SELECT privileges and zero write grants; it SELECTs no finance rows and never writes financial data.
- Page reports the operator truth: `CONNECTED` only after an actual successful backend query. It independently displays `Employee record isolation: NOT VERIFIED`, `Financial Apply: LOCKED`, `Production release: BLOCKED`.
- Candidate Dockerfile `Dockerfile.r31_permanent_admin_db_status_candidate` contains code, not credentials or socket mounts; no temporary application deployment or Caddy edit.

## Mandatory narrow acceptance after authorization

1. Offline targeted source tests verify route registration, admin-only access, fail-closed status, forged owner/role denial, no finance-table SELECT, strict connection-file validation and unchanged locks.
2. Independent security owner reviews the risk of attaching the host PostgreSQL Unix socket and mounting restricted report credentials to the existing externally reachable authenticated login process. Do not enable without approval. If direct socket is rejected, the integration must use an independently approved safer reporting boundary. Broker is a design choice, not an automatic mandatory stage.
3. Deploy a **permanent in-place** update only with explicit operator approval; preserve login URL, secure Firebase sessions, rollback image and existing Caddy proxy.
4. From an authorized administrator's real HTTPS browser, the status must show live backend metadata. Verify non-admin and anonymous sessions cannot access it. No finance records exposed. Employee-level financial summaries remain disabled until their separate access rules are approved.

## Exact current status

`R31_CENTRAL_SCHEMA_READONLY_QUERY=PASS_OPERATOR_REPORTED`
`R31_PERMANENT_ADMIN_DB_STATUS_SOURCE=IMPLEMENTED_NOT_DEPLOYED`
`R31_ADMIN_STATUS_REAL_PG_PROBE=NOT_TESTED`
`R31_EMPLOYEE_FINANCIAL_REPORTS=BLOCKED_NO_TENANT_ISOLATION`
`R31_APPLICATION_PG_SOCKET_SECRET_MOUNT=NOT_APPROVED`
`R31_PERMANENT_AWS_DEPLOYMENT=NOT_AUTHORIZED`
`FINANCIAL_APPLY=LOCKED`
`PRODUCTION_RELEASE=BLOCKED`
