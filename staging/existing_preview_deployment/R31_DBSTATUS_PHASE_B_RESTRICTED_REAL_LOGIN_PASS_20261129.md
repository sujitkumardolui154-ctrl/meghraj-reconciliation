# R31 — Phase B: Actual Restricted PostgreSQL Authentication PASS

Date: 2026-11-29 IST. Evidence provided by AWS operator in terminal output.

```text
R31_DBSTATUS_REAL_RESTRICTED_LOGIN=PASS_METADATA_ONLY
R31_DBSTATUS_PHASE_B_ACCEPTANCE=PASS
```

## Verified acceptance scope

The operator ran the SHA-pinned SQL acceptance as `sbi_r31_dbstatus_login`, authenticating via the PostgreSQL local Unix socket to the host PostgreSQL 16 main `sbi_reconciliation_main` database. Its read-only pg_catalog query returned PASS for exact database and session identity, default transaction read-only, restricted role attributes, existence of two summary objects, and absence of effective business table/column read/write, role memberships, business-schema/database CREATE, sequence privileges and callable SECURITY DEFINER privileges.

The PASS proves the restricted role can authenticate and access required catalog metadata; it does NOT prove the running Flask Docker login can access this socket, that the role password is mounted to that container, or that the Database Status page is live. It also does not prove tenant isolation for finance report views, which remain disabled.

Prior evidence reused without retest: exact HBA SCRAM insertion/reload-request, guarded LOGIN activation, 11/11 earlier Database Status source tests, revised security offline QA PASS, host main database summary schema verification, Firebase login and original Caddy/rollback baseline. No historical test reruns.

## Remaining mandatory deployment path — admin-only Database Status

**Stage 3: secure application-to-PostgreSQL connection — pending explicit operator/security approval.** Configure ONLY the dedicated `sbi_r31_dbstatus_login` identity in the permanent app, never `sbi_pr129_report_login`; mount only an approved scoped local PostgreSQL Unix socket and a secret under `/run/secrets/` readable solely by container UID 10001. Verify secret origin, ownership/mode, least-privilege scope and operational rotation. Do not echo, upload or send DSN/password in ChatGPT/GitHub. Do not enable unrelated R31 staging QA or the unconfigured SQLite report route. Existing Caddy/Firebase and no-public-PG-port remain unchanged.

**Stage 4: authorized permanent in-place deployment** on the existing Lightsail host and existing sslip.io URL, with exact source/image digest, saved original image digest for rollback and explicit rollback ownership. No temporary application deployment. The code must continue to fail closed on missing socket, secret or metadata-only privileges; finance Apply remains locked.

**Stage 5: one mandatory live HTTPS acceptance** for the new admin-only route: real administrator sees actual PostgreSQL catalog connection, non-admin/anonymous denied, no financial row data exposed. Reuse previous tests unaffected by this new trust boundary rather than repeating them.

## Status

```text
R31_PHASE_A_DISABLED_ROLE=CREATED
R31_PHASE_B_EXACT_LOCAL_SCRAM=INSTALLED_OPERATOR_REPORTED
R31_PHASE_B_ROLE_LOGIN=ACTIVATED_OPERATOR_REPORTED
R31_PHASE_B_ACTUAL_RESTRICTED_LOGIN=PASS_OPERATOR_REPORTED
R31_PHASE_B=COMPLETE
R31_STAGE3_APP_PG_SOCKET_SECRET=NOT_CONFIGURED_OR_APPROVED
R31_STAGE4_PERMANENT_DEPLOYMENT=NOT_AUTHORIZED
R31_STAGE5_ADMIN_HTTPS_E2E=NOT_TESTED
R31_EMPLOYEE_FINANCE_VIEWS=BLOCKED_TENANT_ISOLATION_UNVERIFIED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
