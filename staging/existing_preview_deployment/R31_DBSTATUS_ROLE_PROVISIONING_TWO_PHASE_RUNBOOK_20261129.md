# R31 — Dedicated Database Status Role: DBA Provisioning Procedure

Date: 2026-11-29 (IST). **PREPARED, NOT EXECUTED. DATABASE-ROLE DDL REQUIRES EXPLICIT DBA/OWNER APPROVAL.**

## Existing evidence (reuse, no old tests)

- Operator's revised security tests `R31_DBSTATUS_REVISED_OFFLINE_SECURITY_QA=PASS`.
- Existing host PostgreSQL 16 main `sbi_reconciliation_main` has two financial summary views and the restricted report reader; neither view has verified employee row isolation.
- New role discovery returned `role_exists=false`; zero privilege counts were therefore vacuous.
- No runtime login-to-central-PG socket/secret, no deployment; financial Apply LOCKED, production release BLOCKED.

## Strictly two-phase security provisioning

**Phase A — review HBA and reserve a disabled role.**

1. Run `r31_dbstatus_host_hba_readonly.sql` over the existing `postgres` local Unix socket as the host postgres operating-system account. The output is a small sanitized JSON object: effective local-rule candidates, parse errors, first candidate authentication method, and role-exists status. The inspection does not change PostgreSQL. The DBA MUST review actual rule ordering, include files and any `+role`/`sameuser` rules before deciding password authentication; this metadata alone cannot prove the exact matching HBA rule.
2. **After explicit owner/DBA approval of role catalog creation**, and only if the dedicated role is absent, run `r31_dbstatus_create_disabled_role_approved_only.sql` from a SHA-pinned clean Git worktree through `sudo -n -u postgres psql ... -f - < FILE`. This creates **one NOLOGIN, PASSWORD NULL, NOINHERIT** role, NOT an active credential, with no grant to financial objects. It sets narrow default session parameters to be used only if later enabled.
3. The role-creation SQL checks exact PostgreSQL 16, main database and postgres admin identity, expected two summary objects, role absence, then aborts transaction if the new role would obtain effective business-column SELECT/UPDATE, table DML, schema/database CREATE, sequences, SECURITY DEFINER routine permissions, inherited role membership, or a password. Role catalog changes roll back on any error. No changes to existing schema, transactions, data, financial grants or PostgreSQL HBA.
4. After the role reserve finishes, rerun **only** `r31_dbstatus_metadata_only_role_preflight.sql` (already available) to confirm `role_exists=true`, `restricted_login=false` (because NOLOGIN is intentionally still active), and all effective privilege counts 0. Do not mark the web feature as connected.

**Phase B — password/LOGIN activation remains a SEPARATE security change.**

1. Confirm local HBA first-match selects a reviewed `scram-sha-256` method for `sbi_r31_dbstatus_login` on `sbi_reconciliation_main`. Never assume a generic `peer`, `trust`, or `all` rule is safe. No HBA edit/reload without its own approved rollback.
2. Only after approved auth policy, set a unique secret using an approved operator workflow. PostgreSQL `psql \password sbi_r31_dbstatus_login` prompts without putting a cleartext password in history, but should be used only within an independently approved interactive DBA session; do not paste the resulting password here. Password settings/role LOGIN activation are **NOT** implemented or authorized in this Phase A source branch.
3. Verify via **actual role session** and only the dedicated restricted login that catalog reads succeed, invoice/payment SELECT fails, DML/DDL denied, and data records never exposed; use existing owner-scoped HTTPS authorization evidence for login/Caddy unrelated pieces.
4. Separately approve a permanent in-place image update, limited socket and one approved status secret, preserved Firebase and Caddy, concrete rollback image/digest, no added PG public port. Then real admin/non-admin HTTPS tests of database status; employee financial reports stay blocked.

## Role rollback — prepared, not executed

`r31_dbstatus_disabled_role_rollback_approved_only.sql` is a standalone, independently approved rollback plan for the unused disabled role. It fails if login has been activated, password exists, sessions exist, or role memberships were added. `DROP ROLE` has no CASCADE and must not be run against a used/approved live role.

## Security boundaries

- NO broad finance role `sbi_pr129_report_login` secrets in existing login Docker image.
- NO socket mount/network changes, no local auth reload, no new PostgreSQL server/database, no temporary app.
- NO financial rows, invoice source data, payment allocations, or FINANCIAL APPLY.
- SQL scripts are reviewed text artifacts and not DBA approval by themselves.

## Current status

`R31_DBSTATUS_HBA_FIRST_MATCH=NOT_REVIEWED`
`R31_DBSTATUS_ROLE_CREATION_SOURCE=PREPARED_NOT_EXECUTED`
`R31_DBSTATUS_ROLE=ABSENT_FROM_LAST_OPERATOR_CHECK`
`R31_DBSTATUS_LOGIN=NOT_ACTIVATED`
`R31_DBSTATUS_SECRET=NOT_ISSUED`
`R31_DBSTATUS_APP_TO_PG=NOT_CONNECTED`
`R31_DBSTATUS_PERMANENT_RELEASE=NOT_APPROVED`
`FINANCIAL_APPLY=LOCKED`
`PRODUCTION_RELEASE=BLOCKED`
