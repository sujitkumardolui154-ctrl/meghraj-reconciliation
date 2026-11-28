# R31 — Dedicated Metadata-Only Role Discovery: Operator Evidence

Date: 2026-11-29 IST. Operator-provided AWS terminal output.
Tested and inspected source SHA: `97a2af28025b74dcd9474b9384ab095799627c37`.

```text
OK
R31_DBSTATUS_REVISED_OFFLINE_SECURITY_QA=PASS
{"scope" : "DBSTATUS_ROLE_METADATA_ONLY", "role_exists" : false, "restricted_login" : false, "member_of_other_roles" : 0, "business_readable_relations" : 0, "business_writable_relations" : 0, "schema_create_privileges" : 0, "database_create_privilege" : false, "business_sequence_access" : 0, "executable_security_definer_functions" : 0, "application_socket_or_secret_configured" : false, "deployment_authorized" : false, "financial_apply_locked" : true, "production_release_blocked" : true}
R31_DBSTATUS_ROLE_READONLY_INVENTORY=COMPLETED
```

## Interpretation

- Revised **offline** administrator Database Status security unit tests passed. The operator did not provide the individual test count; do not invent a count. Previous 11/11 suite was on older source; it is not the proof of the revised privilege design.
- The **dedicated** PostgreSQL login `sbi_r31_dbstatus_login` does not exist in `sbi_reconciliation_main` at the time of this read-only check.
- The SQL catalog's zero permissions/role-membership counts are **vacuous when role_exists=false**. They are NOT evidence that an existing role is correctly restricted; there is no role to evaluate.
- The SQL was a metadata-only discovery, not a database role creation or an application-to-database live connection.
- The existing `sbi_pr129_report_login` is a different, broader read-only financial reporting role and must **not** be mounted in the public-facing admin status application. Do not modify or revoke it as part of this stage.
- No data/credential/socket/Caddy/Firebase/application release changed.

## Mandatory next decision

DBA/security owner reviews and separately approves **creation of one dedicated metadata-only PostgreSQL LOGIN role**, password authentication on the existing local Unix socket (no public PG port), isolation from all business SELECT, DML, DDL, sequence and SECURITY DEFINER privileges, no membership in other roles and a rollback procedure for the role/secret. Credentials must never be pasted into ChatGPT/GitHub.

Only after explicit approved provisioning: rerun the SAME targeted `r31_dbstatus_metadata_only_role_preflight.sql` (no old QA suites) and require `role_exists=true`, `restricted_login=true`, all effective business privilege counts `0`, `member_of_other_roles=0`, `database_create_privilege=false`. Separately test a real connection as **that same restricted role**, not as PostgreSQL superuser. Verify actual metadata access, not customer rows.

Then security owner must explicitly approve adding the **permanent** status-only app release to the existing Lightsail login container with restricted socket/secret and exact rollback image. Only then perform a minimal real admin/non-admin HTTPS acceptance on the new status routes.

## Current gates

```text
R31_DBSTATUS_REVISED_OFFLINE_SECURITY_QA=PASS_OPERATOR_REPORTED
R31_DBSTATUS_METADATA_ONLY_ROLE_EXISTS=NO
R31_DBSTATUS_METADATA_ONLY_ROLE_PRIVILEGES=NOT_APPLICABLE_ROLE_ABSENT
R31_DBSTATUS_METADATA_ONLY_ROLE_CREATE=AWAITING_EXPLICIT_DBA_APPROVAL
R31_DBSTATUS_APP_SOCKET_AND_SECRET=NOT_CONFIGURED
R31_DBSTATUS_PERMANENT_RELEASE=NOT_AUTHORIZED
R31_DBSTATUS_LIVE_HTTPS_ADMIN_STATUS=NOT_TESTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
