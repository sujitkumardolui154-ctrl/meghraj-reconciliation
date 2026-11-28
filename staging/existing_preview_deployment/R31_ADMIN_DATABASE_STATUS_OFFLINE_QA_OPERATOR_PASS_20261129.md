# R31 — Admin Database Status Source: Operator-Reported Offline QA PASS

Date: 2026-11-29 IST  
GitHub tested source commit: `13388a7c32a45e3a6ab8aa1cb79a86ace1738632`

## AWS operator result

```text
Ran 11 tests in 0.058s

OK
R31_ADMIN_DATABASE_STATUS_OFFLINE_QA=PASS
```

All 11 focused source tests passed as reported by the AWS operator. These use fake authenticated admin/employee objects and a mocked PostgreSQL catalog response; they do **not** connect to the actual PostgreSQL service.

## Verified source scope

- Default-OFF admin-only GET routes: `/control-tower/database-status` and `/control-tower/api/database-status`.
- Status reflects a real restricted read-only pg_catalog query when independently deployed and configured; unavailable connection fails closed and never returns a false online success.
- No invoice or payment rows are selected; no financial engine or invoice/payment allocations are invoked.
- Existing Caddy `/control-tower/*` route can be reused; no proxy configuration change is included in this branch.
- Admin identity depends on verified Firebase middleware; real browser/HTTPS acceptance is **NOT TESTED**.
- Stage 1 SQLite payment evidence feature is separate and remains default OFF; its private ledger was unconfigured at last operator inspection.

## Reused evidence, do not repeat unchanged tests

- Stage 1 owner-scoped source offline test cases (14 passed across two executions).
- Stage 2 metadata/rollback offline tests (8/8).
- Central PG discovery offline tests (6/6).
- Existing Lightsail host PostgreSQL 16 `main`, correct `sbi_reconciliation_main` identity, restrictive report role, two selectable summary views with zero direct financial write grants: operator PASS.
- Host PostgreSQL `sbi` summary schema/column catalog inspection: operator PASS.
- Firebase two-user authentication and Caddy/read-only runtime baseline within their previously verified scopes.

## Remaining mandatory gates for *Database Status feature only*

1. Independent security owner/deployment operator reviews and approves connection design: mounting a private local PostgreSQL socket and report-login secret into the existing, externally reachable login container. The socket mount is a sensitive security boundary even for read-only access. Verify allowed peer/password auth and that the report role cannot write or bypass finance restrictions. Reuse existing IAM/Caddy/security evidence rather than rerun unrelated QA. A network broker is not mandatory unless specifically selected by the approved design.
2. Approve an exact rollback-capable **permanent in-place** image update, same AWS Lightsail host, original Firebase login and Caddy hostname; no temporary application deployment. No automatic build/run, socket mount, credential change or environment flag activation by this evidence record.
3. After approved integration, perform ONLY the live admin/non-admin HTTPS status acceptance needed for this new trust boundary: actual admin gets a real catalog result, non-admin/anonymous denied, database failure clearly reported, no financial rows disclosed, financial locks remain. Employee financial reporting A/B RLS authorization remains a distinct unresolved product gate.

## Do not misrepresent status

The 11/11 PASS proves **offline implementation behavior**, not PostgreSQL connectivity inside the running Flask application. The operator's earlier host-level PostgreSQL query passed, but the login container has no approved central PostgreSQL connection. Both summary views have no established per-employee row isolation, so they must **not** be exposed as employee financial reports.

```text
R31_ADMIN_DB_STATUS_OFFLINE_QA=11_OF_11_PASS_OPERATOR_REPORTED
R31_ADMIN_DB_STATUS_SOURCE=PREPARED_DEFAULT_OFF
R31_ADMIN_DB_STATUS_LIVE_CONNECTION=NOT_TESTED
R31_ADMIN_DB_STATUS_RUNTIME_SECRETS_SOCKET=NOT_APPROVED
R31_ADMIN_DB_STATUS_PERMANENT_DEPLOYMENT=NOT_AUTHORIZED
R31_EMPLOYEE_FINANCIAL_VIEWS=BLOCKED_OWNER_ISOLATION_UNVERIFIED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
